import 'package:ag_quota_monitor/screens/meter_gallery_screen.dart';
import 'package:ag_quota_monitor/theme/ag_themes.dart';
import 'package:ag_quota_monitor/widgets/quota_charts.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';

Finder _tile(String style) => find.byKey(ValueKey('tile:$style'));
Finder _metadata(String style) => find.byKey(ValueKey('dock-meta:$style'));

Future<void> _openGallery(
  WidgetTester tester, {
  required ValueChanged<String?> onResult,
  bool mobile = false,
}) async {
  tester.view.physicalSize = Size(mobile ? 390 : 1280, 820);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);

  final navigator = GlobalKey<NavigatorState>();
  await tester.pumpWidget(
    LiquidGlassWidgets.wrap(
      theme: const GlassThemeData.minimal(),
      child: MaterialApp(
        navigatorKey: navigator,
        theme: ThemeData.dark(useMaterial3: true),
        home: const SizedBox.shrink(),
      ),
    ),
  );
  navigator.currentState!
      .push<String>(
        MaterialPageRoute(
          builder: (_) => MeterGalleryScreen(
            selectedStyle: 'horizontal',
            favoriteStyles: const [],
            recentStyles: const [],
            themeId: 'apple',
            palette: resolveAgPalette('apple', Brightness.dark),
            glassMode: 'auto',
            reduceTransparency: false,
            onFavoritesChanged: (_) {},
          ),
        ),
      )
      .then(onResult);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('Changing selection preserves unrelated charts and search',
      (tester) async {
    await _openGallery(tester, onResult: (_) => fail('Unexpected pop'));
    QuotaGroupCharts chart(String id) => tester.widget<QuotaGroupCharts>(find
        .descendant(of: _tile(id), matching: find.byType(QuotaGroupCharts)));
    final untouched = chart('arc_270');
    await tester.tap(_tile('gauge'));
    await tester.pump();
    expect(chart('arc_270'), same(untouched));
    expect(chart('gauge').animateReadings, isTrue);
    expect(chart('horizontal').animateReadings, isFalse);
    await tester.enterText(find.byType(EditableText).first, 'círcular');
    await tester.pumpAndSettle();
    expect(_tile('circular'), findsOneWidget);
    expect(_tile('gauge'), findsNothing);
    expect(_metadata('gauge'), findsOneWidget);
  });

  testWidgets(
      'First tap updates the dock immediately without stacking previews',
      (tester) async {
    await _openGallery(tester, onResult: (_) => fail('Unexpected pop'));
    final origin = tester.getTopLeft(_metadata('horizontal'));
    String previous = 'horizontal';
    for (final id in ['circular', 'horizontal', 'gauge']) {
      await tester.tap(_tile(id));
      await tester.pump();
      expect(_metadata(previous), findsNothing);
      expect(tester.getTopLeft(_metadata(id)), origin);
      final animating = tester
          .widgetList<QuotaGroupCharts>(find.byType(QuotaGroupCharts))
          .where((chart) => chart.animateOnEntry)
          .map((chart) => chart.style);
      expect(animating, [id, id], reason: 'Only dock and active tile');
      previous = id;
      await tester.pump(const Duration(milliseconds: 65));
    }
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });

  testWidgets('Two confirmed taps on the same tile apply that style',
      (tester) async {
    String? applied;
    await _openGallery(tester, onResult: (value) => applied = value);
    await tester.tap(_tile('gauge'));
    await tester.pump();
    expect(_metadata('gauge'), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(_tile('gauge'));
    await tester.pumpAndSettle();
    expect(applied, 'gauge');
  });

  testWidgets('Dragging a tile on mobile scrolls without selecting or applying',
      (tester) async {
    await _openGallery(
      tester,
      mobile: true,
      onResult: (_) => fail('Unexpected pop'),
    );
    await tester.drag(_tile('arc_270'), const Offset(0, -140));
    await tester.pumpAndSettle();
    expect(_metadata('horizontal'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
