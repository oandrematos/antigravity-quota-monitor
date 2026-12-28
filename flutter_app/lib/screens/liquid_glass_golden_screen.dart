import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:liquid_glass_widgets/liquid_glass_widgets.dart';

import '../theme/ag_themes.dart';
import '../theme/liquid_glass_tokens.dart';

/// Builder opcional mantido por compatibilidade com chamadores externos.
typedef LiquidGlassPreviewBuilder = Widget Function(
  BuildContext context,
  LiquidGlassSurfaceSpec spec,
  double borderRadius,
  LiquidGlassTier tier,
  Widget child,
);

enum _GoldenBackdrop {
  grid('Grade'),
  bright('Claro'),
  darkNeon('Escuro'),
  scroll('Scroll');

  final String label;
  const _GoldenBackdrop(this.label);
}

/// Tela isolada de diagnostico visual (**Golden Scene**) rodando 100% sobre
/// `liquid_glass_widgets v1.35.0` (Apple iOS 26/27 calibrado, sem hover glow ou wobble).
class LiquidGlassGoldenScreen extends StatefulWidget {
  final String themeId;
  final String initialGlassMode;
  final bool initialReduceTransparency;
  final LiquidGlassPreviewBuilder? surfaceBuilder;

  const LiquidGlassGoldenScreen({
    super.key,
    required this.themeId,
    this.initialGlassMode = 'auto',
    this.initialReduceTransparency = false,
    this.surfaceBuilder,
  });

  @override
  State<LiquidGlassGoldenScreen> createState() => _LiquidGlassGoldenScreenState();
}

class _LiquidGlassGoldenScreenState extends State<LiquidGlassGoldenScreen> {
  _GoldenBackdrop _backdrop = _GoldenBackdrop.grid;
  late String _mode = widget.initialGlassMode;
  late bool _reduceTransparency = widget.initialReduceTransparency;
  int _demoSegment = 0;
  bool _demoToggle = true;
  double _demoSlider = 0.65;
  final LiquidGlassAdaptiveLuminance _lumTracker =
      LiquidGlassAdaptiveLuminance(initialLuminance: 0.90);

  Color _representativeBackdropColor(_GoldenBackdrop bg) {
    switch (bg) {
      case _GoldenBackdrop.grid:
        return const Color(0xFFF3F6FA);
      case _GoldenBackdrop.bright:
        return const Color(0xFFD9ECFF);
      case _GoldenBackdrop.darkNeon:
        return const Color(0xFF0A0F1D);
      case _GoldenBackdrop.scroll:
        final b = Theme.of(context).brightness;
        return resolveAgPalette(widget.themeId, b).bgCard;
    }
  }

  GlassQuality _qualityForTier(LiquidGlassTier tier) {
    switch (tier) {
      case LiquidGlassTier.tier2Shader:
        return GlassQuality.premium;
      case LiquidGlassTier.tier1Blur:
        return GlassQuality.standard;
      case LiquidGlassTier.tier0Solid:
        return GlassQuality.minimal;
    }
  }

  LiquidGlassSettings _settingsForVariant(LiquidGlassSurfaceSpec spec) {
    switch (spec.variant) {
      case LiquidGlassVariant.clear:
        return LiquidGlassSettings(
          glassColor: spec.effectiveTint,
          thickness: 26,
          blur: 1.5,
          frost: 0.0,
          refractiveIndex: 1.52,
          chromaticAberration: 0.018,
          saturation: 1.55,
          lightIntensity: 0.65,
          glowIntensity: 0.0,
        );
      case LiquidGlassVariant.regular:
        return LiquidGlassSettings(
          glassColor: spec.effectiveTint,
          thickness: 20,
          blur: 6.0,
          frost: 8.0,
          refractiveIndex: 1.45,
          chromaticAberration: 0.010,
          saturation: 1.5,
          lightIntensity: 0.55,
          glowIntensity: 0.0,
        );
      case LiquidGlassVariant.frosted:
        return LiquidGlassSettings(
          glassColor: spec.effectiveTint,
          thickness: 10,
          blur: 18.0,
          frost: 14.0,
          refractiveIndex: 1.0,
          chromaticAberration: 0.0,
          saturation: 1.35,
          lightIntensity: 0.40,
          glowIntensity: 0.0,
        );
    }
  }

  Widget _buildBackdrop(_GoldenBackdrop bg, AgPalette palette) {
    switch (bg) {
      case _GoldenBackdrop.grid:
        return CustomPaint(
          painter: _HighContrastGridPainter(),
          child: const SizedBox.expand(),
        );
      case _GoldenBackdrop.bright:
        return DecoratedBox(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                Color(0xFFF8FBFF),
                Color(0xFFBAE6FD),
                Color(0xFFFDE68A),
                Color(0xFFFBCFE8),
              ],
            ),
          ),
          child: CustomPaint(
            painter: _ColorOrbsPainter(dark: false),
            child: const SizedBox.expand(),
          ),
        );
      case _GoldenBackdrop.darkNeon:
        return DecoratedBox(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [
                Color(0xFF04070F),
                Color(0xFF0F172A),
                Color(0xFF1E1B4B),
              ],
            ),
          ),
          child: CustomPaint(
            painter: _ColorOrbsPainter(dark: true),
            child: const SizedBox.expand(),
          ),
        );
      case _GoldenBackdrop.scroll:
        return ListView.builder(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 260),
          itemCount: 24,
          itemBuilder: (_, i) {
            final pct = ((i * 17 + 15) % 95) + 5;
            final col = palette.quotaColor(pct.toDouble());
            return Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: i.isEven ? palette.bgCard : palette.bgBest,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: palette.border),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Conta Demo #${i + 1} · Pro',
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w700,
                            color: palette.fg,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Gemini 5h $pct% · Claude Sem ${100 - pct}% · reset 2h14m',
                          style: TextStyle(
                            fontSize: 11.5,
                            color: palette.fgSec,
                            fontFeatures: const [FontFeature.tabularFigures()],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: col.withValues(alpha: 0.16),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      '$pct%',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        color: col,
                        fontFeatures: const [FontFeature.tabularFigures()],
                      ),
                    ),
                  ),
                ],
              ),
            );
          },
        );
    }
  }

  Widget _buildGlassSurface({
    required BuildContext context,
    required LiquidGlassSurfaceSpec spec,
    required double radius,
    required LiquidGlassTier tier,
    required Widget child,
  }) {
    if (widget.surfaceBuilder != null) {
      return widget.surfaceBuilder!(context, spec, radius, tier, child);
    }
    if (tier == LiquidGlassTier.tier0Solid) {
      final pal = resolveAgPalette(widget.themeId, Theme.of(context).brightness);
      return Container(
        decoration: BoxDecoration(
          color: pal.bgCard,
          borderRadius: BorderRadius.circular(radius),
          border: Border.all(color: pal.fg.withValues(alpha: 0.24)),
        ),
        child: child,
      );
    }
    return GlassContainer.card(
      useOwnLayer: true,
      quality: _qualityForTier(tier),
      padding: EdgeInsets.zero,
      shape: LiquidRoundedSuperellipse(borderRadius: radius),
      settings: _settingsForVariant(spec),
      child: child,
    );
  }

  Widget _buildVariantCard({
    required BuildContext context,
    required String title,
    required String subtitle,
    required LiquidGlassSurfaceSpec spec,
    required Color bgSample,
    required LiquidGlassTier tier,
    required double radius,
  }) {
    final comp = compositeOver(spec.effectiveTint, bgSample);
    final ratio = wcagContrastRatio(spec.ink, comp);
    final passAa = ratio >= LiquidGlassPhysics.wcagAaText;

    return _buildGlassSurface(
      context: context,
      spec: spec,
      radius: radius,
      tier: tier,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: spec.ink,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    style: TextStyle(
                      fontSize: 11.5,
                      color: spec.inkSecondary,
                      fontFeatures: const [FontFeature.tabularFigures()],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: (passAa ? const Color(0xFF10B981) : const Color(0xFFF43F5E))
                    .withValues(alpha: 0.20),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(
                  color: passAa
                      ? const Color(0xFF10B981).withValues(alpha: 0.55)
                      : const Color(0xFFF43F5E).withValues(alpha: 0.55),
                ),
              ),
              child: Text(
                '${ratio.toStringAsFixed(1)}:1 ${passAa ? "AA" : "BAIXO"}',
                style: TextStyle(
                  fontSize: 10.5,
                  fontWeight: FontWeight.w700,
                  color: spec.ink,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final brightness = Theme.of(context).brightness;
    final palette = resolveAgPalette(widget.themeId, brightness);
    final highContrast = MediaQuery.highContrastOf(context);
    final tier = resolveLiquidGlassTier(
      mode: _mode,
      reduceTransparency: _reduceTransparency,
      highContrast: highContrast,
    );
    final quality = _qualityForTier(tier);

    final bgSample = _representativeBackdropColor(_backdrop);
    final sampledY = relativeLuminanceRec709(bgSample);
    _lumTracker.reset(sampledY);

    final clearSpec = LiquidGlassTokens.resolve(
      variant: LiquidGlassVariant.clear,
      themeId: widget.themeId,
      brightness: brightness,
      minDimensionPx: 44,
      backdropLuminance: _lumTracker.value,
      backdropSample: bgSample,
    );
    final regularSpec = LiquidGlassTokens.resolve(
      variant: LiquidGlassVariant.regular,
      themeId: widget.themeId,
      brightness: brightness,
      minDimensionPx: 56,
      backdropLuminance: _lumTracker.value,
      backdropSample: bgSample,
    );
    final frostedSpec = LiquidGlassTokens.resolve(
      variant: LiquidGlassVariant.frosted,
      themeId: widget.themeId,
      brightness: brightness,
      minDimensionPx: 96,
      backdropLuminance: _lumTracker.value,
      backdropSample: bgSample,
    );

    return Scaffold(
      backgroundColor: palette.bgRoot,
      appBar: AppBar(
        title: const Text(
          'Golden Scene · Apple Liquid Glass',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        ),
        backgroundColor: palette.bgCard,
        foregroundColor: palette.fg,
        elevation: 0,
      ),
      body: Column(
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            decoration: BoxDecoration(
              color: palette.bgCard,
              border: Border(bottom: BorderSide(color: palette.border)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${formatLiquidGlassTierStatus(tier, mode: _mode, reduceTransparency: _reduceTransparency, highContrast: highContrast)} · Y=${_lumTracker.value.toStringAsFixed(2)} · iOS 27',
                  style: TextStyle(
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                    color: palette.fgSec,
                    fontFeatures: const [FontFeature.tabularFigures()],
                  ),
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final bg in _GoldenBackdrop.values)
                      ChoiceChip(
                        label: Text(bg.label, style: const TextStyle(fontSize: 11.5)),
                        selected: _backdrop == bg,
                        onSelected: (_) => setState(() => _backdrop = bg),
                        visualDensity: VisualDensity.compact,
                      ),
                  ],
                ),
                const SizedBox(height: 6),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      for (final m in LiquidGlassMode.values)
                        Padding(
                          padding: const EdgeInsets.only(right: 6),
                          child: ChoiceChip(
                            label: Text(m.label, style: const TextStyle(fontSize: 11)),
                            selected: LiquidGlassMode.parse(_mode) == m,
                            onSelected: (_) => setState(() => _mode = m.key),
                            visualDensity: VisualDensity.compact,
                          ),
                        ),
                      FilterChip(
                        label: const Text('T0 forcado', style: TextStyle(fontSize: 11)),
                        selected: _reduceTransparency,
                        onSelected: (v) => setState(() => _reduceTransparency = v),
                        visualDensity: VisualDensity.compact,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          Expanded(
            child: GlassBackdropGroup.hoisted(
              enabled: tier != LiquidGlassTier.tier0Solid,
              backdrop: _buildBackdrop(_backdrop, palette),
              overlay: Positioned.fill(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      IgnorePointer(
                        ignoring: _backdrop == _GoldenBackdrop.scroll,
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            _buildVariantCard(
                              context: context,
                              title: 'Clear (lente nitida · IOR 1.52)',
                              subtitle:
                                  'blur 1.5 · thickness 26 · disp ±0.018 · zero hover glow',
                              spec: clearSpec,
                              bgSample: bgSample,
                              tier: tier,
                              radius: 22,
                            ),
                            const SizedBox(height: 12),
                            _buildVariantCard(
                              context: context,
                              title: 'Regular (header, busca, banners)',
                              subtitle:
                                  'blur 6.0 · frost 8 · IOR 1.45 · veil ${(regularSpec.veilAlpha * 100).round()}%',
                              spec: regularSpec,
                              bgSample: bgSample,
                              tier: tier,
                              radius: 20,
                            ),
                            const SizedBox(height: 12),
                            _buildVariantCard(
                              context: context,
                              title: 'Frosted (sheet · 0123456789)',
                              subtitle:
                                  'blur 18 · frost 14 · refracao OFF · veil ${(frostedSpec.veilAlpha * 100).round()}%',
                              spec: frostedSpec,
                              bgSample: bgSample,
                              tier: tier,
                              radius: 22,
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 18),
                      // Controles interativos reais da Apple iOS 27 (sem wrapper GlassCard):
                      // arraste o SegmentedControl ou o Slider para testar a lente de aumento real.
                      if (tier != LiquidGlassTier.tier0Solid) ...[
                        GlassSegmentedControl(
                          useOwnLayer: true,
                          quality: quality,
                          segments: const [
                            GlassSegment(label: 'Todas'),
                            GlassSegment(label: 'OK'),
                            GlassSegment(label: 'Codex'),
                            GlassSegment(label: 'Relogar'),
                          ],
                          selectedIndex: _demoSegment,
                          onSegmentSelected: (i) =>
                              setState(() => _demoSegment = i),
                        ),
                        const SizedBox(height: 14),
                        Row(
                          children: [
                            Expanded(
                              child: GlassSlider(
                                value: _demoSlider,
                                quality: quality,
                                onChanged: (v) =>
                                    setState(() => _demoSlider = v),
                              ),
                            ),
                            const SizedBox(width: 14),
                            GlassSwitch(
                              value: _demoToggle,
                              quality: quality,
                              useOwnLayer: true,
                              onChanged: (v) =>
                                  setState(() => _demoToggle = v),
                            ),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _HighContrastGridPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final bg = Paint()..color = const Color(0xFFF3F6FA);
    canvas.drawRect(Offset.zero & size, bg);

    final fine = Paint()
      ..color = const Color(0xFF0F172A).withValues(alpha: 0.22)
      ..strokeWidth = 1.0;
    final major = Paint()
      ..color = const Color(0xFF0369A1).withValues(alpha: 0.55)
      ..strokeWidth = 1.8;

    const step = 20.0;
    for (double x = 0; x <= size.width; x += step) {
      final isMajor = ((x / step).round() % 4 == 0);
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), isMajor ? major : fine);
    }
    for (double y = 0; y <= size.height; y += step) {
      final isMajor = ((y / step).round() % 4 == 0);
      canvas.drawLine(Offset(0, y), Offset(size.width, y), isMajor ? major : fine);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _ColorOrbsPainter extends CustomPainter {
  final bool dark;
  _ColorOrbsPainter({required this.dark});

  @override
  void paint(Canvas canvas, Size size) {
    final orbs = dark
        ? const [
            (0.20, 0.28, 0.34, Color(0xFF0EA5E9)),
            (0.80, 0.35, 0.30, Color(0xFFA855F7)),
            (0.45, 0.72, 0.32, Color(0xFF10B981)),
          ]
        : const [
            (0.22, 0.28, 0.30, Color(0xFF38BDF8)),
            (0.78, 0.42, 0.28, Color(0xFFFB7185)),
            (0.42, 0.74, 0.32, Color(0xFFF59E0B)),
          ];
    for (final (fx, fy, fr, c) in orbs) {
      final center = Offset(size.width * fx, size.height * fy);
      final radius = math.min(size.width, size.height) * fr;
      final paint = Paint()
        ..shader = RadialGradient(
          colors: [
            c.withValues(alpha: dark ? 0.58 : 0.45),
            c.withValues(alpha: 0.0),
          ],
        ).createShader(Rect.fromCircle(center: center, radius: radius));
      canvas.drawCircle(center, radius, paint);
    }
  }

  @override
  bool shouldRepaint(covariant _ColorOrbsPainter oldDelegate) =>
      oldDelegate.dark != dark;
}
