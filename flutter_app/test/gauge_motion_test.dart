import 'dart:typed_data';

import 'package:ag_quota_monitor/models/quota_models.dart';
import 'package:flutter/rendering.dart';
import 'package:ag_quota_monitor/theme/ag_themes.dart';
import 'package:ag_quota_monitor/widgets/quota_charts.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final palette = kAgThemes.first.dark;

  Widget sample(
    double? pct, {
    bool entry = false,
    bool reduced = false,
    String style = 'horizontal',
  }) =>
      MaterialApp(
        home: MediaQuery(
          data: MediaQueryData(disableAnimations: reduced),
          child: Center(
            child: SizedBox(
              width: 240,
              child: QuotaGroupCharts(
                style: style,
                palette: palette,
                animateOnEntry: entry,
                metrics: [MetricSpec(label: '5h', pct: pct)],
              ),
            ),
          ),
        ),
      );

  LinearProgressIndicator bar(WidgetTester tester) =>
      tester.widget(find.byType(LinearProgressIndicator));

  testWidgets('A leitura real, a cor e a semântica precedem a geometria',
      (tester) async {
    await tester.pumpWidget(sample(80, entry: true));
    expect(bar(tester).value, 0);
    expect(bar(tester).valueColor!.value, palette.quotaColor(80));
    expect(bar(tester).semanticsValue, '80%');
    expect(find.text('80%'), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 50));
    final partial = bar(tester).value!;
    expect(partial, inExclusiveRange(0.0, 0.8));
    await tester.pumpWidget(sample(80));
    expect(bar(tester).value, partial);
    await tester.pump(const Duration(milliseconds: 230));
    expect(bar(tester).value, 0.8);
    await tester.pump(const Duration(milliseconds: 16));
    expect(tester.binding.transientCallbackCount, 0);
  });

  testWidgets('Atualização interrompida continua da fração visível',
      (tester) async {
    await tester.pumpWidget(sample(20));
    expect(bar(tester).value, 0.2);
    await tester.pumpWidget(sample(90));
    await tester.pump(const Duration(milliseconds: 60));
    final current = bar(tester).value!;
    expect(current, inExclusiveRange(0.2, 0.9));
    await tester.pumpWidget(sample(10));
    expect(bar(tester).value, current);
    expect(bar(tester).valueColor!.value, palette.quotaColor(10));
    expect(find.text('10%'), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 60));
    expect(bar(tester).value, inExclusiveRange(0.1, current));
    await tester.pumpAndSettle();
    expect(bar(tester).value, 0.1);
  });

  testWidgets('Sem dados ou com movimento reduzido a mudança é imediata',
      (tester) async {
    await tester.pumpWidget(sample(40, entry: true));
    await tester.pump(const Duration(milliseconds: 40));
    await tester.pumpWidget(sample(null, entry: true));
    expect(bar(tester).value, 0);
    expect(find.text('--'), findsOneWidget);
    await tester.pumpWidget(sample(140, entry: true, reduced: true));
    expect(bar(tester).value, 1);
    await tester.pumpWidget(sample(-20, entry: true, reduced: true));
    expect(bar(tester).value, 0);
    await tester.pump(const Duration(milliseconds: 16));
    expect(tester.binding.transientCallbackCount, 0);
  });

  testWidgets('Onda 8 pinta a fração recebida em linha e medidor lateral',
      (tester) async {
    final paint = find.descendant(
      of: find.byType(QuotaGroupCharts),
      matching: find.byType(CustomPaint),
    );
    final color = palette.quotaColor(80);
    await tester.pumpWidget(sample(80, style: 'ev_scale_bar', entry: true));
    expect(paint, paints..circle(x: 0, color: color));
    await tester.pump(const Duration(milliseconds: 280));
    expect(paint,
        paints..circle(x: tester.getSize(paint).width * 0.8, color: color));
    await tester.pumpWidget(sample(80, style: 'fresnel_rings', entry: true));
    expect(paint, paints..circle(color: palette.track));
    await tester.pump(const Duration(milliseconds: 280));
    expect(paint, paints..circle(color: color));
    await tester.pumpWidget(sample(80, style: 'ev_scale_bar'));
    expect(paint,
        paints..circle(x: tester.getSize(paint).width * 0.8, color: color));
  });

  testWidgets('O catálogo pinta movimento real nos 500 estilos',
      (tester) async {
    const width = 140, height = 60, columns = 5, batch = 50;
    final key = GlobalKey();
    final stationary = <String>[];

    Future<Uint32List> pixels() async {
      final boundary =
          key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
      final result = await tester.runAsync(() async {
        final image = await boundary.toImage();
        try {
          return (await image.toByteData())!.buffer.asUint32List();
        } finally {
          image.dispose();
        }
      });
      return result!;
    }

    bool changed(int index, Uint32List start, Uint32List end) {
      final x = (index % columns) * width;
      final y = (index ~/ columns) * height;
      for (var row = y; row < y + height; row++) {
        final base = row * columns * width + x;
        for (var i = base; i < base + width; i++) {
          if (start[i] != end[i]) return true;
        }
      }
      return false;
    }

    expect(kChartStyles, hasLength(500));
    for (var i = 0; i < kChartStyles.length; i += batch) {
      final styles = kChartStyles.skip(i).take(batch).map((e) => e.$1).toList();
      await tester.pumpWidget(MaterialApp(
        home: Center(
          child: RepaintBoundary(
            key: key,
            child: SizedBox(
              width: (columns * width).toDouble(),
              child: Wrap(
                children: [
                  for (final style in styles)
                    SizedBox(
                      width: width.toDouble(),
                      height: height.toDouble(),
                      child: Center(
                          child: QuotaGroupCharts(
                        style: style,
                        palette: palette,
                        compact: true,
                        animateOnEntry: true,
                        metrics: const [
                          MetricSpec(label: '5h', pct: 78),
                          MetricSpec(label: 'Sem', pct: 12),
                        ],
                      )),
                    ),
                ],
              ),
            ),
          ),
        ),
      ));
      expect(tester.takeException(), isNull);
      final start = await pixels();
      await tester.pump(const Duration(milliseconds: 48));
      expect(tester.takeException(), isNull);
      final middle = await pixels();
      await tester.pump(const Duration(milliseconds: 232));
      expect(tester.takeException(), isNull);
      final end = await pixels();
      for (var j = 0; j < styles.length; j++) {
        if (!changed(j, start, middle) || !changed(j, middle, end)) {
          stationary.add(styles[j]);
        }
      }
    }
    expect(stationary, isEmpty);
  });
}
