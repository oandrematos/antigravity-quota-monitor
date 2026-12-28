import 'package:ag_quota_monitor/screens/liquid_glass_golden_screen.dart';
import 'package:ag_quota_monitor/theme/ag_themes.dart';
import 'package:ag_quota_monitor/theme/liquid_glass_tokens.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('All 16 palette variants x 3 glass variants x 4 backdrops meet WCAG AA >= 4.5:1', () {
    const backdrops = <String, Color>{
      'white': Color(0xFFFFFFFF),
      'light_gray': Color(0xFFD4DAE2),
      'midtone': Color(0xFF7D8590),
      'near_black': Color(0xFF0A0F1A),
    };

    for (final spec in kAgThemes) {
      for (final brightness in Brightness.values) {
        for (final variant in LiquidGlassVariant.values) {
          for (final entry in backdrops.entries) {
            final glass = LiquidGlassTokens.resolve(
              variant: variant,
              themeId: spec.id,
              brightness: brightness,
              backdropSample: entry.value,
            );
            final composited = compositeOver(glass.effectiveTint, entry.value);
            final ratio = wcagContrastRatio(glass.ink, composited);
            expect(
              ratio,
              greaterThanOrEqualTo(LiquidGlassPhysics.wcagAaText),
              reason:
                  '${spec.id} ($brightness) / $variant / ${entry.key} => ratio ${ratio.toStringAsFixed(2)}',
            );

            if (brightness == Brightness.dark) {
              expect(glass.rimOpacity, lessThanOrEqualTo(0.58));
            }
            if (relativeLuminanceRec709(entry.value) < 0.38) {
              expect(glass.rimOpacity, lessThanOrEqualTo(0.55));
            }
            if (variant == LiquidGlassVariant.frosted) {
              expect(glass.refractionEnabled, isFalse);
              expect(glass.ior, 1.0);
              expect(glass.dispersion, 0.0);
            }
            if (variant == LiquidGlassVariant.clear) {
              expect(glass.ior, inInclusiveRange(1.45, 1.52));
              expect(glass.dispersion, inInclusiveRange(0.015, 0.025));
            }
          }
        }
      }
    }
  });

  test('toShaderUniforms matches exact 13-float contract order (0..12)', () {
    final spec = LiquidGlassTokens.resolve(
      variant: LiquidGlassVariant.clear,
      themeId: kAgThemes.first.id,
      brightness: Brightness.dark,
      minDimensionPx: 48,
      backdropSample: const Color(0xFF0B1120),
    );
    final u = spec.toShaderUniforms(size: const Size(120, 48), radius: 24);
    expect(u.length, 13);
    expect(u[0], 120.0);
    expect(u[1], 48.0);
    expect(u[2], 24.0);
    expect(u[3], LiquidGlassPhysics.squircleP);
    expect(u[4], spec.bevel);
    expect(u[5], spec.ior);
    expect(u[6], spec.dispersion);
    expect(u[10], closeTo(spec.veilAlpha, 1e-6));
    expect(u[11], spec.rimOpacity);
    expect(u[12], closeTo(LiquidGlassPhysics.defaultLightAngleRad, 1e-6));

    final frosted = LiquidGlassTokens.resolve(
      variant: LiquidGlassVariant.frosted,
      themeId: kAgThemes.first.id,
      brightness: Brightness.light,
      backdropSample: const Color(0xFFFFFFFF),
    );
    final uf = frosted.toShaderUniforms(size: const Size(360, 400), radius: 20);
    expect(uf[4], 0.0); // bevel off
    expect(uf[5], 1.0); // IOR neutral
    expect(uf[6], 0.0); // dispersion off
  });

  test('Tier fallback matrix respects mode, reduceTransparency, highContrast and shader support', () {
    expect(
      resolveLiquidGlassTier(
        mode: 'auto',
        reduceTransparency: false,
        shaderFilterSupported: true,
      ),
      LiquidGlassTier.tier2Shader,
    );
    expect(
      resolveLiquidGlassTier(
        mode: 'auto',
        reduceTransparency: false,
        shaderFilterSupported: false,
      ),
      LiquidGlassTier.tier1Blur,
    );
    expect(
      resolveLiquidGlassTier(
        mode: 't2',
        reduceTransparency: false,
        shaderFilterSupported: false,
      ),
      LiquidGlassTier.tier1Blur,
    );
    expect(
      resolveLiquidGlassTier(
        mode: 't1',
        reduceTransparency: false,
        shaderFilterSupported: true,
      ),
      LiquidGlassTier.tier1Blur,
    );
    expect(
      resolveLiquidGlassTier(
        mode: 't2',
        reduceTransparency: true,
        shaderFilterSupported: true,
      ),
      LiquidGlassTier.tier0Solid,
    );
    expect(
      resolveLiquidGlassTier(
        mode: 'auto',
        reduceTransparency: false,
        highContrast: true,
        shaderFilterSupported: true,
      ),
      LiquidGlassTier.tier0Solid,
    );
  });

  test('Adaptive luminance tracker applies deadband and temporal hysteresis', () {
    final tracker = LiquidGlassAdaptiveLuminance(
      initialLuminance: 0.20,
      hysteresis: const Duration(milliseconds: 200),
      deadband: 0.03,
    );
    final t0 = DateTime.utc(2026, 12, 28, 12, 0, 0);

    // Dentro do deadband: nao muda.
    expect(tracker.update(0.22, now: t0), 0.20);
    // Grande salto, mas antes da histerese: ainda mantem 0.20.
    expect(tracker.update(0.80, now: t0.add(const Duration(milliseconds: 50))), 0.20);
    expect(tracker.update(0.80, now: t0.add(const Duration(milliseconds: 190))), 0.20);
    // Passou 200ms: consolida 0.80.
    expect(tracker.update(0.80, now: t0.add(const Duration(milliseconds: 260))), 0.80);
  });

  testWidgets('LiquidGlassGoldenScreen renders all 4 backdrops cleanly', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: LiquidGlassGoldenScreen(
          themeId: 'antigravity-slate',
          initialGlassMode: 'auto',
        ),
      ),
    );
    await tester.pump();
    expect(tester.takeException(), isNull);

    for (final label in ['Claro', 'Escuro', 'Scroll', 'Grade']) {
      await tester.tap(find.text(label));
      await tester.pump();
      expect(tester.takeException(), isNull, reason: 'Backdrop $label threw exception');
    }
  });
}
