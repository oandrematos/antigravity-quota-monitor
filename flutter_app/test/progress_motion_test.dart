import 'package:ag_quota_monitor/widgets/quota_motion.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('MotionProgress retargets, completes and respects reduced motion',
      (tester) async {
    double shown = -1;
    Future<void> show(double goal, {bool reduced = false}) =>
        tester.pumpWidget(MediaQuery(
          data: MediaQueryData(disableAnimations: reduced),
          child: MotionProgress(
            value: goal,
            builder: (_, value) {
              shown = value;
              return const SizedBox.shrink();
            },
          ),
        ));
    await show(.1);
    expect(shown, .1);
    await show(.6);
    await tester.pump(const Duration(milliseconds: 40));
    expect(shown, inExclusiveRange(.1, .6));
    final current = shown;
    await show(.8);
    expect(shown, closeTo(current, 1e-6));
    await show(1);
    expect(shown, 1);
    await show(.3, reduced: true);
    expect(shown, .3);
    await show(0);
    expect(shown, 0);
  });
}
