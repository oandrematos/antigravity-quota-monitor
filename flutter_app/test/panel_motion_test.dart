import 'package:ag_quota_monitor/models/quota_models.dart';
import 'package:ag_quota_monitor/screens/home_screen.dart';
import 'package:ag_quota_monitor/services/sync_service.dart';
import 'package:ag_quota_monitor/theme/ag_themes.dart';
import 'package:ag_quota_monitor/widgets/quota_charts.dart';
import 'package:ag_quota_monitor/widgets/quota_motion.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';

void main() {
  testWidgets('Press reacts only to contact and releases on cancel and drag',
      (tester) async {
    await tester.pumpWidget(const Center(
      child: QuotaPress(
          child: ColoredBox(
              color: Colors.blue, child: SizedBox.square(dimension: 100))),
    ));
    double scale() =>
        tester.widget<Transform>(find.byType(Transform)).transform.entry(0, 0);
    final mouse = await tester.createGesture(kind: PointerDeviceKind.mouse);
    final center = tester.getCenter(find.byType(QuotaPress));
    await mouse.addPointer(location: Offset.zero);
    await mouse.moveTo(center);
    await tester.pump(const Duration(milliseconds: 150));
    expect(scale(), 1);
    await mouse.down(center);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 110));
    expect(scale(), closeTo(0.97, 0.0001));
    await mouse.moveBy(const Offset(0, 40));
    await tester.pumpAndSettle();
    expect(scale(), 1);
    await mouse.up();
    await mouse.removePointer();
    final touch = await tester.startGesture(center);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 40));
    expect(scale(), lessThan(1));
    await touch.cancel();
    await tester.pumpAndSettle();
    expect(scale(), 1);
  });

  testWidgets('Reveal retains the exiting child and reverses without jumping',
      (tester) async {
    Widget view(bool visible, {bool reduced = false}) => MediaQuery(
          data: MediaQueryData(disableAnimations: reduced),
          child: Center(
              child: QuotaReveal(
            visible: visible,
            child: visible
                ? const SizedBox.square(key: ValueKey('banner'), dimension: 100)
                : const SizedBox.shrink(),
          )),
        );
    final banner = find.byKey(const ValueKey('banner'));
    double height() => tester.getSize(find.byType(QuotaReveal)).height;
    await tester.pumpWidget(view(false));
    expect(banner, findsNothing);
    await tester.pumpWidget(view(true));
    await tester.pump(const Duration(milliseconds: 50));
    expect(height(), inExclusiveRange(0, 100));
    await tester.pumpAndSettle();
    await tester.pumpWidget(view(false));
    await tester.pump(const Duration(milliseconds: 40));
    expect(banner, findsOneWidget);
    expect(tester.widget<IgnorePointer>(find.byType(IgnorePointer)).ignoring,
        isTrue);
    final beforeReverse = height();
    await tester.pumpWidget(view(true));
    expect(height(), beforeReverse);
    await tester.pumpAndSettle();
    expect(height(), 100);
    await tester.pumpWidget(view(false, reduced: true));
    await tester.pump(const Duration(milliseconds: 80));
    expect(find.byType(SizeTransition), findsNothing);
    expect(height(), 100);
    await tester.pumpAndSettle();
    expect(banner, findsNothing);
  });

  testWidgets('Home animates the first frame and style changes only',
      (tester) async {
    tester.view.physicalSize = const Size(1280, 820);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final snap = QuotaSnapshot.fromJson({
      'accounts': [
        for (int i = 0; i < 24; i++)
          {
            'email': 'user$i@example.org',
            'provider': 'google',
            'status': 'ok',
            'groups': {
              'gemini': {
                'window_5h': {'remaining_pct': 75},
              },
            },
          },
      ],
    });
    Widget view(String style, {bool reduced = false}) =>
        LiquidGlassWidgets.wrap(
          theme: const GlassThemeData.minimal(),
          child: MaterialApp(
            home: MediaQuery(
              data: MediaQueryData(
                  size: const Size(1280, 820), disableAnimations: reduced),
              child: Material(
                child: HomeScreen(
                  config:
                      SyncConfig(url: 'https://example.org', chartStyle: style),
                  snapshot: snap,
                  palette: kAgThemes.first.dark,
                  loading: false,
                  error: null,
                  onRefresh: () async {},
                  onSaveConfig: (_) async {},
                ),
              ),
            ),
          ),
        );
    bool entry() => tester
        .widget<QuotaGroupCharts>(find.byType(QuotaGroupCharts).first)
        .animateOnEntry;
    await tester.pumpWidget(view('circular'));
    expect(entry(), isTrue);
    await tester.pumpWidget(view('circular'));
    expect(entry(), isFalse);
    await tester.tap(find.byType(QuotaPress).first);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 90));
    double? bar() => tester
        .widget<LinearProgressIndicator>(
            find.byType(LinearProgressIndicator).first)
        .value;
    expect(bar(), inExclusiveRange(0, 0.75));
    await tester.pumpAndSettle();
    expect(bar(), 0.75);
    await tester.tap(find.text('Fechar'));
    await tester.pumpAndSettle();
    await tester.drag(find.byType(QuotaPress).first, const Offset(0, -530));
    await tester.pumpAndSettle();
    expect(entry(), isFalse);
    await tester.pumpWidget(view('gauge'));
    expect(entry(), isTrue);
    await tester.pumpWidget(view('circular', reduced: true));
    expect(entry(), isFalse);
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
