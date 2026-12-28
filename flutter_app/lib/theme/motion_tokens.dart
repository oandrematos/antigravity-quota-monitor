import 'dart:math' as math;
import 'package:flutter/widgets.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart'
    show IndicatorJellyPhysics;

/// Constantes de fisica liquid alinhadas a `apple-design` e ao contrato optico.
class LiquidGlassPhysics {
  const LiquidGlassPhysics._();

  static const easeOut = Cubic(0.23, 1, 0.32, 1);
  static const reading = Duration(milliseconds: 280);
  static const fillCurve = Cubic(0.22, 0.61, 0.36, 1);
  static const drawer = Cubic(0.32, 0.72, 0, 1);
  static const selection = Duration(milliseconds: 160);
  static const press = Duration(milliseconds: 110);
  static const jelly = IndicatorJellyPhysics(
    trailingDuration: Duration(milliseconds: 460),
    trailingBounce: 0.2,
    travelStretch: 0.21,
  );

  static const double dampingDefault = 1.0;
  static const double responseDefaultSeconds = 0.35;
  static const double dampingMomentum = 0.8;
  static const double responseMomentumMinSeconds = 0.30;
  static const double responseMomentumMaxSeconds = 0.40;
  static const double squircleP = 4.2;
  static const double defaultLightAngleRad =
      -math.pi / 4.0; // -45° topo-esquerda
  static const double smoothUnionK = 18.0; // dp (faixa 14..22)
  static const double hysteresisMinMs = 180.0;
  static const double hysteresisMaxMs = 250.0;
  static const double luminanceDeadband = 0.03;
  static const double wcagAaText = 4.5;
  static const double wcagAaLarge = 3.0;
  static const Duration reducedMotionCrossFade = Duration(milliseconds: 200);
}
