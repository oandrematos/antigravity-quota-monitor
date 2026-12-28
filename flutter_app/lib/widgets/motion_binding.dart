import 'package:flutter/widgets.dart';

bool motionReduced(String mode, bool platformReduced) => switch (mode) {
      'full' => false,
      'reduced' => true,
      _ => platformReduced,
    };

// AnimationController reads the binding directly, independently of MediaQuery.
mixin QuotaMotionBinding on WidgetsBinding {
  String motionMode = 'system';

  @override
  bool get disableAnimations => motionReduced(
        motionMode,
        super.disableAnimations || accessibilityFeatures.reduceMotion,
      );
}

class QuotaWidgetsBinding extends WidgetsFlutterBinding
    with QuotaMotionBinding {}
