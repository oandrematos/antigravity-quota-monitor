import 'package:ag_quota_monitor/main.dart' show AgQuotaApp, QuotaMotionBinding;
import 'package:ag_quota_monitor/screens/home_screen.dart';
import 'package:ag_quota_monitor/services/sync_service.dart';
import 'package:ag_quota_monitor/theme/liquid_glass_tokens.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _MotionTestBinding extends AutomatedTestWidgetsFlutterBinding
    with QuotaMotionBinding {}

void main() {
  final binding = _MotionTestBinding();
  setUp(() {
    binding.motionMode = 'system';
    SharedPreferences.setMockInitialValues({
      'sync_url': 'https://example.invalid',
      'sync_read_token': 'fixture',
      'cached_quotas_json': '{"accounts":[]}',
      'cached_quotas_at_ms': DateTime.now().millisecondsSinceEpoch,
    });
  });

  test('Motion defaults to system and survives unrelated saves', () async {
    final service = SyncService();
    final config = await service.loadConfig();
    expect(config.motionMode, 'system');
    for (final mode in SyncConfig.motionModes) {
      final next = config.copyWith(motionMode: mode).copyWith(sortBy: 'email');
      await service.saveConfig(next);
      expect((await service.loadConfig()).motionMode, mode);
    }
  });

  testWidgets(
      'Full mode preserves 280ms even when the platform requests reduction',
      (tester) async {
    final dispatcher = tester.platformDispatcher;
    addTearDown(dispatcher.clearAccessibilityFeaturesTestValue);
    dispatcher.accessibilityFeaturesTestValue =
        const FakeAccessibilityFeatures(reduceMotion: true);
    expect(binding.disableAnimations, isTrue);
    dispatcher.accessibilityFeaturesTestValue =
        const FakeAccessibilityFeatures(disableAnimations: true);
    expect(binding.disableAnimations, isTrue);
    binding.motionMode = 'full';
    expect(binding.disableAnimations, isFalse);
    final controller = AnimationController(
      vsync: tester,
      duration: const Duration(milliseconds: 280),
    );
    controller.animateTo(1, curve: LiquidGlassPhysics.easeOut);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 70));
    expect(controller.value,
        closeTo(LiquidGlassPhysics.easeOut.transform(0.25), 0.001));
    await tester.pump(const Duration(milliseconds: 210));
    expect(controller.value, 1);
    controller.dispose();
  });

  testWidgets(
      'Runtime mode changes keep Navigator and synchronize glass and Flutter',
      (tester) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue =
        const FakeAccessibilityFeatures(disableAnimations: true);
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
    binding.motionMode = 'full';
    await tester.pumpWidget(const AgQuotaApp(fullMotion: true));
    await tester.pumpAndSettle();
    final home = find.byType(HomeScreen);
    final element = tester.element(home);
    final nav = Navigator.of(element);
    expect(tester.widget<HomeScreen>(home).config.motionMode, 'system');
    expect(MediaQuery.disableAnimationsOf(element), isFalse);
    expect(GlassAccessibilityData.of(element).reduceMotion, isFalse);
    for (final mode in ['reduced', 'full', 'system']) {
      final panel = tester.widget<HomeScreen>(home);
      await panel
          .onSaveConfig(panel.config.copyWith(url: '', motionMode: mode));
      await tester.pumpAndSettle();
      expect(Navigator.of(tester.element(home)), same(nav));
      expect(binding.disableAnimations, mode != 'full');
      expect(MediaQuery.disableAnimationsOf(element), mode != 'full');
      expect(GlassAccessibilityData.of(element).reduceMotion, mode != 'full');
    }
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
