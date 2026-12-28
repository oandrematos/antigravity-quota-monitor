import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'motion_tokens.dart';

import 'ag_themes.dart';

export 'motion_tokens.dart';

/// Variantes opticas canonicas do contrato Liquid Glass Real (Frota Nexus).
enum LiquidGlassVariant {
  clear,
  regular,
  frosted,
}

/// Tier efetivo de renderizacao resolvido em runtime.
enum LiquidGlassTier {
  /// Solido opaco + borda contrastante (zero blur, zero shader).
  tier0Solid,

  /// Fallback Skia / Web / desktop sem shader de backdrop (`BackdropFilter` + specular).
  tier1Blur,

  /// Pipeline completo SDF + Snell + dispersao RGB via Impeller `ImageFilter.shader`.
  tier2Shader,
}

/// Preferencia do usuario persistida em `SyncConfig.glassMode`.
enum LiquidGlassMode {
  auto('auto', 'Auto'),
  t0('t0', 'Solido (T0)'),
  t1('t1', 'Blur (T1)'),
  t2('t2', 'Real (T2)');

  final String key;
  final String label;

  const LiquidGlassMode(this.key, this.label);

  static LiquidGlassMode parse(String? raw) {
    switch (raw?.trim().toLowerCase()) {
      case 't0':
      case 'tier0':
      case 'solid':
        return LiquidGlassMode.t0;
      case 't1':
      case 'tier1':
      case 'blur':
        return LiquidGlassMode.t1;
      case 't2':
      case 'tier2':
      case 'real':
        return LiquidGlassMode.t2;
      case 'auto':
      default:
        return LiquidGlassMode.auto;
    }
  }
}

/// Especificacao completa de uma superficie Liquid Glass pronta para shader e fallback.
class LiquidGlassSurfaceSpec {
  final LiquidGlassVariant variant;
  final double blurSigma;
  final double saturation;
  final double squircleP;
  final double bevel;
  final double ior;
  final double dispersion;
  final Color tint;
  final double veilAlpha;
  final Color rimColor;
  final double rimOpacity;
  final double lightAngle;
  final Color ink;
  final Color inkSecondary;
  final Color contactShadow;
  final Color ambientShadow;
  final bool refractionEnabled;
  final double backdropLuminance;
  final bool scrimBoosted;

  const LiquidGlassSurfaceSpec({
    required this.variant,
    required this.blurSigma,
    required this.saturation,
    required this.squircleP,
    required this.bevel,
    required this.ior,
    required this.dispersion,
    required this.tint,
    required this.veilAlpha,
    required this.rimColor,
    required this.rimOpacity,
    required this.lightAngle,
    required this.ink,
    required this.inkSecondary,
    required this.contactShadow,
    required this.ambientShadow,
    required this.refractionEnabled,
    required this.backdropLuminance,
    required this.scrimBoosted,
  });

  /// Cor efetiva de tint com `veilAlpha` aplicado.
  Color get effectiveTint => tint.withValues(alpha: veilAlpha.clamp(0.0, 1.0));

  /// Ordem exata dos 13 uniforms `float` (`0..12`) do `shaders/liquid_glass.frag`:
  /// - `0..1`: `vec2 uSize` (px)
  /// - `2`: `float uRadius` (px)
  /// - `3`: `float uSquircleP`
  /// - `4`: `float uBevel` (px)
  /// - `5`: `float uIor` (`1.0` = sem refracao)
  /// - `6`: `float uDispersion` (restrito ao bevel)
  /// - `7..10`: `vec4 uTint` (`r, g, b, a` com `veilAlpha`)
  /// - `11`: `float uRimOpacity`
  /// - `12`: `float uLightAngle` (radianos)
  List<double> toShaderUniforms({
    required Size size,
    required double radius,
  }) {
    final c = effectiveTint;
    return <double>[
      size.width,
      size.height,
      radius,
      squircleP,
      refractionEnabled ? bevel : 0.0,
      refractionEnabled ? ior : 1.0,
      refractionEnabled ? dispersion : 0.0,
      c.r,
      c.g,
      c.b,
      c.a,
      rimOpacity,
      lightAngle,
    ];
  }
}

/// Resolve o tier efetivo em runtime respeitando acessibilidade e suporte do backend.
LiquidGlassTier resolveLiquidGlassTier({
  required String mode,
  required bool reduceTransparency,
  bool highContrast = false,
  bool? shaderFilterSupported,
}) {
  if (reduceTransparency || highContrast) {
    return LiquidGlassTier.tier0Solid;
  }
  final parsed = LiquidGlassMode.parse(mode);
  final supported = shaderFilterSupported ?? ui.ImageFilter.isShaderFilterSupported;

  switch (parsed) {
    case LiquidGlassMode.t0:
      return LiquidGlassTier.tier0Solid;
    case LiquidGlassMode.t1:
      return LiquidGlassTier.tier1Blur;
    case LiquidGlassMode.t2:
      return supported ? LiquidGlassTier.tier2Shader : LiquidGlassTier.tier1Blur;
    case LiquidGlassMode.auto:
      return supported ? LiquidGlassTier.tier2Shader : LiquidGlassTier.tier1Blur;
  }
}

/// Rotulo compacto de diagnostico para exibir em `SettingsScreen` / Golden Scene.
String formatLiquidGlassTierStatus(
  LiquidGlassTier tier, {
  String mode = 'auto',
  bool reduceTransparency = false,
  bool highContrast = false,
}) {
  if (reduceTransparency) return 'Ativo: Tier 0 · Transparencia reduzida';
  if (highContrast) return 'Ativo: Tier 0 · Alto contraste';
  final parsed = LiquidGlassMode.parse(mode);
  switch (tier) {
    case LiquidGlassTier.tier0Solid:
      return 'Ativo: Tier 0 · Solido';
    case LiquidGlassTier.tier1Blur:
      if (parsed == LiquidGlassMode.t2 || parsed == LiquidGlassMode.auto) {
        return 'Ativo: Tier 1 · Fallback Blur';
      }
      return 'Ativo: Tier 1 · Blur';
    case LiquidGlassTier.tier2Shader:
      return 'Ativo: Tier 2 · Impeller';
  }
}

/// Luminancia relativa Rec.709 / sRGB linearizada (`0.0..1.0`).
double relativeLuminanceRec709(Color color) {
  double lin(double c) =>
      c <= 0.04045 ? c / 12.92 : math.pow((c + 0.055) / 1.055, 2.4).toDouble();
  return 0.2126 * lin(color.r) +
      0.7152 * lin(color.g) +
      0.0722 * lin(color.b);
}

/// Composicao Porter-Duff `fg` sobre `bg` opaco.
Color compositeOver(Color fg, Color bg) {
  final a = fg.a.clamp(0.0, 1.0);
  final r = fg.r * a + bg.r * (1.0 - a);
  final g = fg.g * a + bg.g * (1.0 - a);
  final b = fg.b * a + bg.b * (1.0 - a);
  return Color.from(alpha: 1.0, red: r, green: g, blue: b);
}

/// Razao de contraste WCAG 2.1 entre `fg` e `bg` (`1.0..21.0`).
double wcagContrastRatio(Color fg, Color bg) {
  final resolvedBg = bg.a < 1.0 ? compositeOver(bg, Colors.black) : bg;
  final resolvedFg = fg.a < 1.0 ? compositeOver(fg, resolvedBg) : fg;
  final l1 = relativeLuminanceRec709(resolvedFg);
  final l2 = relativeLuminanceRec709(resolvedBg);
  final lighter = math.max(l1, l2);
  final darker = math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

/// Controlador de histerese temporal + deadband para `Y_rec709` do backdrop.
class LiquidGlassAdaptiveLuminance {
  final Duration hysteresis;
  final double deadband;
  double _current;
  double? _pending;
  DateTime? _pendingSince;

  LiquidGlassAdaptiveLuminance({
    double initialLuminance = 0.5,
    this.hysteresis = const Duration(milliseconds: 220),
    this.deadband = LiquidGlassPhysics.luminanceDeadband,
  }) : _current = initialLuminance.clamp(0.0, 1.0);

  double get value => _current;

  /// Atualiza com nova amostra `Y_rec709` e retorna o valor estabilizado.
  double update(double sample, {required DateTime now}) {
    final clamped = sample.clamp(0.0, 1.0);
    if ((clamped - _current).abs() <= deadband) {
      _pending = null;
      _pendingSince = null;
      return _current;
    }
    if (_pending == null || (clamped - _pending!).abs() > deadband) {
      _pending = clamped;
      _pendingSince = now;
      return _current;
    }
    if (_pendingSince != null && now.difference(_pendingSince!) >= hysteresis) {
      _current = _pending!;
      _pending = null;
      _pendingSince = null;
    }
    return _current;
  }

  /// Forca redefinicao imediata (ex.: troca de cena ou tema).
  void reset(double luminance) {
    _current = luminance.clamp(0.0, 1.0);
    _pending = null;
    _pendingSince = null;
  }
}

/// Resolutor de tokens opticos harmonizado com as 16 variantes de `AgPalette`.
class LiquidGlassTokens {
  const LiquidGlassTokens._();

  /// Retorna o par `(light, dark)` da mesma familia de paleta em `kAgThemes`.
  static (AgPalette light, AgPalette dark) palettePair(String themeId) {
    final spec = kAgThemes.firstWhere(
      (t) => t.id == themeId,
      orElse: () => kAgThemes.first,
    );
    return (spec.light, spec.dark);
  }

  /// Resolve uma superficie Liquid Glass preservando o contrato optico e WCAG AA >= 4.5:1.
  static LiquidGlassSurfaceSpec resolve({
    required LiquidGlassVariant variant,
    required String themeId,
    required Brightness brightness,
    double? minDimensionPx,
    double? backdropLuminance,
    Color? backdropSample,
    Color? semanticTint,
    bool accentActive = false,
  }) {
    final (lightPal, darkPal) = palettePair(themeId);
    final activePal = brightness == Brightness.dark ? darkPal : lightPal;

    // Quando nao ha leitura ao vivo do backdrop, usa a luminancia da raiz da paleta.
    final baseSample = backdropSample ?? activePal.bgRoot;
    final y = (backdropLuminance ?? relativeLuminanceRec709(baseSample))
        .clamp(0.0, 1.0);
    final effectiveSample = backdropSample ??
        Color.from(alpha: 1.0, red: y, green: y, blue: y);

    final isLightBackdrop = y > 0.62;
    final isDarkBackdrop = y < 0.38;
    final isMidtone = !isLightBackdrop && !isDarkBackdrop;

    // Parametros base por variante (alinhados ao contrato Pixel <-> Surtur).
    final double blurSigma;
    final double saturation;
    final double bevel;
    final double ior;
    final double dispersion;
    final bool refractionEnabled;
    double veilAlpha;

    final minDim = minDimensionPx ?? 44.0;
    switch (variant) {
      case LiquidGlassVariant.clear:
        blurSigma = 4.0;
        saturation = 1.5;
        bevel = (minDim * 0.16).clamp(6.0, 18.0);
        ior = 1.48;
        dispersion = 0.020;
        refractionEnabled = true;
        veilAlpha = isLightBackdrop ? 0.10 : (isDarkBackdrop ? 0.08 : 0.14);
        break;
      case LiquidGlassVariant.regular:
        blurSigma = 13.0;
        saturation = 1.65;
        bevel = (minDim * 0.14).clamp(6.0, 12.0);
        ior = 1.42;
        dispersion = 0.010;
        refractionEnabled = true;
        veilAlpha = isLightBackdrop ? 0.24 : (isDarkBackdrop ? 0.28 : 0.32);
        break;
      case LiquidGlassVariant.frosted:
        blurSigma = 24.0;
        saturation = 1.5;
        bevel = 0.0;
        ior = 1.0;
        dispersion = 0.0;
        refractionEnabled = false;
        veilAlpha = isLightBackdrop ? 0.74 : (isDarkBackdrop ? 0.72 : 0.76);
        break;
    }

    // Cor de tint derivada do AgPalette (nunca branco/preto frio fixo).
    Color tintBase;
    if (semanticTint != null) {
      tintBase = Color.lerp(activePal.bgCard, semanticTint, 0.55) ?? semanticTint;
      if (variant == LiquidGlassVariant.regular) {
        veilAlpha = math.max(veilAlpha, 0.22);
      }
    } else if (accentActive) {
      tintBase = activePal.accent;
      veilAlpha = math.max(veilAlpha, variant == LiquidGlassVariant.clear ? 0.26 : 0.30);
    } else if (isLightBackdrop) {
      tintBase = lightPal.bgCard;
    } else if (isDarkBackdrop) {
      tintBase = darkPal.bgCard;
    } else {
      tintBase = activePal.bgCard;
    }

    // Escolha de ink harmonico por paleta e contraste WCAG.
    final inkDarkCandidate = lightPal.fg.withValues(alpha: 0.90);
    final inkLightCandidate = darkPal.fg.withValues(alpha: 0.96);

    final double baseRimCap = isLightBackdrop
        ? 0.90
        : (isDarkBackdrop ? 0.55 : 0.62);
    final double rimOpacity = brightness == Brightness.dark
        ? math.min(baseRimCap, 0.58)
        : baseRimCap;
    final rimColor =
        Color.lerp(Colors.white, activePal.ring, 0.25) ?? Colors.white;

    // Meio-tom recebe boost inicial de scrim (+0.12) para manter AA sem sopa cinza.
    bool scrimBoosted = false;
    if (isMidtone && semanticTint == null && !accentActive) {
      veilAlpha = (veilAlpha + 0.12).clamp(0.0, 0.92);
      scrimBoosted = true;
    }

    // Seleciona o melhor ink e garante WCAG AA >= 4.5:1 subindo scrim em passos de +0.06.
    Color chooseInk(Color surface) {
      final cDark = wcagContrastRatio(inkDarkCandidate, surface);
      final cLight = wcagContrastRatio(inkLightCandidate, surface);
      return cLight >= cDark ? inkLightCandidate : inkDarkCandidate;
    }

    Color surfaceAt(double alpha) =>
        compositeOver(tintBase.withValues(alpha: alpha), effectiveSample);

    Color chosenInk = chooseInk(surfaceAt(veilAlpha));
    Color effectiveSurface = surfaceAt(veilAlpha);
    double contrast = wcagContrastRatio(chosenInk, effectiveSurface);

    if (contrast < LiquidGlassPhysics.wcagAaText) {
      scrimBoosted = true;
      // Quando o fundo original ja e muito extremo ou misto, tenta tanto o tint base
      // quanto ancorar levemente o tint na direcao do oposto do ink escolhido.
      final anchorBg =
          chosenInk == inkLightCandidate ? darkPal.bgRoot : lightPal.bgCard;
      for (int i = 0; i < 16 && contrast < LiquidGlassPhysics.wcagAaText; i++) {
        veilAlpha = (veilAlpha + 0.06).clamp(0.0, 0.96);
        final blendedTint =
            Color.lerp(tintBase, anchorBg, (i >= 4 ? 0.35 + (i - 4) * 0.05 : 0.0).clamp(0.0, 0.85)) ??
                tintBase;
        tintBase = blendedTint;
        effectiveSurface = surfaceAt(veilAlpha);
        chosenInk = chooseInk(effectiveSurface);
        contrast = wcagContrastRatio(chosenInk, effectiveSurface);
      }
      // Garantia final absoluta para cenarios extremos de `clear` sobre fundo cinza medio.
      if (contrast < LiquidGlassPhysics.wcagAaText) {
        final useLightInk = relativeLuminanceRec709(effectiveSample) < 0.5;
        tintBase = useLightInk ? darkPal.bgRoot : lightPal.bgCard;
        veilAlpha = 0.92;
        chosenInk = useLightInk ? inkLightCandidate : inkDarkCandidate;
      }
    }

    final inkSecondary = chosenInk == inkLightCandidate
        ? darkPal.fgSec.withValues(alpha: 0.82)
        : lightPal.fgSec.withValues(alpha: 0.82);

    final contactShadow =
        Colors.black.withValues(alpha: isLightBackdrop ? 0.10 : 0.32);
    final ambientShadow =
        Colors.black.withValues(alpha: isLightBackdrop ? 0.08 : 0.36);

    return LiquidGlassSurfaceSpec(
      variant: variant,
      blurSigma: blurSigma,
      saturation: saturation,
      squircleP: LiquidGlassPhysics.squircleP,
      bevel: bevel,
      ior: ior,
      dispersion: dispersion,
      tint: tintBase,
      veilAlpha: veilAlpha,
      rimColor: rimColor,
      rimOpacity: rimOpacity,
      lightAngle: LiquidGlassPhysics.defaultLightAngleRad,
      ink: chosenInk,
      inkSecondary: inkSecondary,
      contactShadow: contactShadow,
      ambientShadow: ambientShadow,
      refractionEnabled: refractionEnabled,
      backdropLuminance: y,
      scrimBoosted: scrimBoosted,
    );
  }
}
