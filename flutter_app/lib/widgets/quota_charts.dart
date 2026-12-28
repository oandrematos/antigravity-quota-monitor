import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../models/gauges_catalog.dart';
import '../theme/ag_themes.dart';
import '../theme/motion_tokens.dart';
import 'charts_w1.dart';
import 'charts_w2.dart';
import 'charts_w3.dart';
import 'charts_w4.dart';
import 'charts_w5.dart';
import 'charts_w6.dart';
import 'charts_w7.dart';
import 'charts_w8.dart';

class MetricSpec {
  final String label;
  final double? pct;
  final String resetShort;

  const MetricSpec({
    required this.label,
    required this.pct,
    this.resetShort = '',
  });
}

String fmtPct(double? pct) {
  if (pct == null) return '--';
  return '${pct.round().clamp(0, 100)}%';
}

double _clampFrac(double? pct) =>
    pct == null ? 0.0 : (pct.clamp(0.0, 100.0) / 100.0);

Color _contrastFg(Color bg) {
  return bg.computeLuminance() > 0.5 ? const Color(0xFF0F172A) : Colors.white;
}

class QuotaGroupCharts extends StatelessWidget {
  final String style;
  final List<MetricSpec> metrics;
  final AgPalette palette;
  final bool compact;
  final bool animateOnEntry;
  final bool animateReadings;

  const QuotaGroupCharts({
    super.key,
    required this.style,
    required this.metrics,
    required this.palette,
    this.compact = false,
    this.animateOnEntry = false,
    this.animateReadings = true,
  });

  Widget _chart(MetricSpec metric, double fraction) {
    return switch (style) {
      'horizontal' => _HorizontalBar(metric: metric, fraction: fraction, palette: palette),
      'segmented' => _SegmentedBar(metric: metric, fraction: fraction, palette: palette, segments: 10),
      'table' => _TableCellBar(metric: metric, fraction: fraction, palette: palette),
      'vertical' => _VerticalBar(metric: metric, fraction: fraction, palette: palette, compact: compact),
      'gauge' => _SemiGauge(metric: metric, fraction: fraction, palette: palette, compact: compact),
      'circular' => _CircularRing(metric: metric, fraction: fraction, palette: palette, compact: compact),
      _ when kStackChartStyles.contains(style) =>
        _CustomRowBar(style: style, metric: metric, fraction: fraction, palette: palette, compact: compact),
      _ => _CustomSideGauge(style: style, metric: metric, fraction: fraction, palette: palette, compact: compact),
    };
  }

  Widget _reading(MetricSpec metric, bool reduced) {
    final target = _clampFrac(metric.pct);
    if (reduced || metric.pct == null) return _chart(metric, target);
    return TweenAnimationBuilder<double>(
      key: ValueKey((style, metric.label)),
      tween: Tween(begin: animateOnEntry ? 0.0 : target, end: target),
      duration: LiquidGlassPhysics.reading,
      curve: LiquidGlassPhysics.fillCurve,
      builder: (_, fraction, __) => _chart(metric, fraction),
    );
  }

  @override
  Widget build(BuildContext context) {
    final reduced = !animateReadings || MediaQuery.disableAnimationsOf(context);
    final stacked = kStackChartStyles.contains(style);
    final padding = stacked
        ? const EdgeInsets.only(bottom: 4)
        : style == 'table'
            ? const EdgeInsets.symmetric(horizontal: 3)
            : const EdgeInsets.only(right: 8);
    final children = [
      for (final metric in metrics)
        Padding(padding: padding, child: _reading(metric, reduced)),
    ];
    if (stacked) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: children,
      );
    }
    return Row(mainAxisSize: MainAxisSize.min, children: children);
  }
}

// =============================================================================
// 6 ESTILOS ORIGINAIS
// =============================================================================

class _CircularRing extends StatelessWidget {
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;
  final bool compact;

  const _CircularRing({required this.metric, required this.fraction, required this.palette, required this.compact});

  @override
  Widget build(BuildContext context) {
    final size = compact ? 40.0 : 54.0;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: size,
          height: size,
          child: CustomPaint(
            painter: _RingPainter(
              fraction: fraction,
              color: palette.quotaColor(metric.pct),
              track: palette.track,
              strokeWidth: compact ? 3.5 : 4.5,
            ),
            child: Center(
              child: Text(
                fmtPct(metric.pct),
                style: TextStyle(
                  fontSize: compact ? 9.0 : 11.2,
                  fontWeight: FontWeight.w700,
                  color: metric.pct == null ? palette.fgMuted : palette.fg,
                  fontFeatures: const [FontFeature.tabularFigures()],
                ),
              ),
            ),
          ),
        ),
        const SizedBox(height: 2),
        Text(metric.label, style: TextStyle(fontSize: 9.5, color: palette.fgSec)),
        if (!compact && metric.resetShort.isNotEmpty)
          Text(metric.resetShort, style: TextStyle(fontSize: 9, color: palette.fgMuted)),
      ],
    );
  }
}

class _RingPainter extends CustomPainter {
  final double fraction;
  final Color color;
  final Color track;
  final double strokeWidth;

  _RingPainter({required this.fraction, required this.color, required this.track, required this.strokeWidth});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (math.min(size.width, size.height) - strokeWidth) / 2;
    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..color = track
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth,
    );
    if (fraction > 0) {
      canvas.drawArc(
        Rect.fromCircle(center: center, radius: radius),
        -math.pi / 2,
        2 * math.pi * fraction,
        false,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = strokeWidth
          ..strokeCap = StrokeCap.round,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _RingPainter old) =>
      old.fraction != fraction || old.color != color || old.track != track;
}

class _SemiGauge extends StatelessWidget {
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;
  final bool compact;

  const _SemiGauge({required this.metric, required this.fraction, required this.palette, required this.compact});

  @override
  Widget build(BuildContext context) {
    final w = compact ? 44.0 : 62.0;
    final h = compact ? 30.0 : 38.0;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: w,
          height: h,
          child: CustomPaint(
            painter: _GaugePainter(
              fraction: fraction,
              color: palette.quotaColor(metric.pct),
              track: palette.track,
              strokeWidth: compact ? 3.5 : 4.5,
            ),
            child: Align(
              alignment: Alignment.bottomCenter,
              child: Text(
                fmtPct(metric.pct),
                style: TextStyle(
                  fontSize: compact ? 8.8 : 11,
                  fontWeight: FontWeight.w700,
                  color: metric.pct == null ? palette.fgMuted : palette.fg,
                ),
              ),
            ),
          ),
        ),
        const SizedBox(height: 2),
        Text(metric.label, style: TextStyle(fontSize: 9.5, color: palette.fgSec)),
      ],
    );
  }
}

class _GaugePainter extends CustomPainter {
  final double fraction;
  final Color color;
  final Color track;
  final double strokeWidth;

  _GaugePainter({required this.fraction, required this.color, required this.track, required this.strokeWidth});

  @override
  void paint(Canvas canvas, Size size) {
    final radius = math.min(size.width / 2 - strokeWidth, size.height - strokeWidth);
    final center = Offset(size.width / 2, size.height - 2);
    final rect = Rect.fromCircle(center: center, radius: radius);
    canvas.drawArc(
      rect,
      math.pi,
      math.pi,
      false,
      Paint()
        ..color = track
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth
        ..strokeCap = StrokeCap.round,
    );
    if (fraction > 0) {
      canvas.drawArc(
        rect,
        math.pi,
        math.pi * fraction,
        false,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = strokeWidth
          ..strokeCap = StrokeCap.round,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _GaugePainter old) =>
      old.fraction != fraction || old.color != color || old.track != track;
}

class _HorizontalBar extends StatelessWidget {
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;

  const _HorizontalBar({required this.metric, required this.fraction, required this.palette});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(width: 26, child: Text(metric.label, style: TextStyle(fontSize: 9.5, color: palette.fgSec))),
        Expanded(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: ExcludeSemantics(
              excluding: metric.pct == null,
              child: LinearProgressIndicator(
                value: fraction,
                semanticsValue: metric.pct == null ? null : fmtPct(metric.pct),
                minHeight: 7,
                backgroundColor: palette.track,
                valueColor: AlwaysStoppedAnimation(palette.quotaColor(metric.pct)),
              ),
            ),
          ),
        ),
        const SizedBox(width: 5),
        SizedBox(
          width: 32,
          child: Text(
            fmtPct(metric.pct),
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
        ),
      ],
    );
  }
}

class _SegmentedBar extends StatelessWidget {
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;
  final int segments;

  const _SegmentedBar({required this.metric, required this.fraction, required this.palette, this.segments = 10});

  @override
  Widget build(BuildContext context) {
    final lit = metric.pct == null ? 0 : (fraction * segments).round();
    final activeColor = palette.quotaColor(metric.pct);
    return Row(
      children: [
        SizedBox(width: 26, child: Text(metric.label, style: TextStyle(fontSize: 9.5, color: palette.fgSec))),
        Expanded(
          child: Row(
            children: List.generate(segments, (i) {
              return Expanded(
                child: Container(
                  height: 8,
                  margin: EdgeInsets.only(right: i == segments - 1 ? 0 : 1.5),
                  decoration: BoxDecoration(
                    color: (metric.pct != null && i < lit) ? activeColor : palette.track,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              );
            }),
          ),
        ),
        const SizedBox(width: 5),
        SizedBox(
          width: 32,
          child: Text(
            fmtPct(metric.pct),
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
        ),
      ],
    );
  }
}

class _VerticalBar extends StatelessWidget {
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;
  final bool compact;

  const _VerticalBar({required this.metric, required this.fraction, required this.palette, required this.compact});

  @override
  Widget build(BuildContext context) {
    final h = compact ? 24.0 : 38.0;
    return SizedBox(
      width: compact ? 30 : 36,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            fmtPct(metric.pct),
            style: TextStyle(
              fontSize: 9.0,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
            ),
          ),
          const SizedBox(height: 2),
          Container(
            width: compact ? 9 : 12,
            height: h,
            decoration: BoxDecoration(
              color: palette.track,
              borderRadius: BorderRadius.circular(4),
            ),
            alignment: Alignment.bottomCenter,
            child: FractionallySizedBox(
              heightFactor: fraction,
              child: Container(
                decoration: BoxDecoration(
                  color: palette.quotaColor(metric.pct),
                  borderRadius: BorderRadius.circular(4),
                ),
              ),
            ),
          ),
          const SizedBox(height: 2),
          Text(metric.label, style: TextStyle(fontSize: 9, color: palette.fgSec)),
        ],
      ),
    );
  }
}

class _TableCellBar extends StatelessWidget {
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;

  const _TableCellBar({required this.metric, required this.fraction, required this.palette});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 44,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            fmtPct(metric.pct),
            style: TextStyle(
              fontSize: 10.0,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
            ),
          ),
          const SizedBox(height: 2),
          ClipRRect(
            borderRadius: BorderRadius.circular(2),
            child: ExcludeSemantics(
              excluding: metric.pct == null,
              child: LinearProgressIndicator(
                value: fraction,
                semanticsValue: metric.pct == null ? null : fmtPct(metric.pct),
                minHeight: 4,
                backgroundColor: palette.track,
                valueColor: AlwaysStoppedAnimation(palette.quotaColor(metric.pct)),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

// =============================================================================
// 44 NOVOS ESTILOS VIA CUSTOMPAINTER (PARIDADE 1:1 COM CAIRO)
// =============================================================================

void _drawText(
  Canvas canvas,
  String text,
  Offset center,
  double fontSize,
  Color color, {
  bool bold = true,
  String? fontFamily,
}) {
  final tp = TextPainter(
    text: TextSpan(
      text: text,
      style: TextStyle(
        fontSize: fontSize,
        fontWeight: bold ? FontWeight.w700 : FontWeight.w500,
        color: color,
        fontFamily: fontFamily,
        fontFeatures: const [FontFeature.tabularFigures()],
      ),
    ),
    textDirection: TextDirection.ltr,
  )..layout();
  tp.paint(canvas, Offset(center.dx - tp.width / 2, center.dy - tp.height / 2));
}

Path _hexagonPath(Offset center, double r) {
  final p = Path();
  for (var i = 0; i < 6; i++) {
    final ang = -math.pi / 2 + i * (math.pi / 3);
    final pt = Offset(center.dx + r * math.cos(ang), center.dy + r * math.sin(ang));
    if (i == 0) {
      p.moveTo(pt.dx, pt.dy);
    } else {
      p.lineTo(pt.dx, pt.dy);
    }
  }
  p.close();
  return p;
}

Path _starPath(Offset center, double outerR, double innerR) {
  final p = Path();
  for (var i = 0; i < 10; i++) {
    final r = i.isEven ? outerR : innerR;
    final ang = -math.pi / 2 + i * (math.pi / 5);
    final pt = Offset(center.dx + r * math.cos(ang), center.dy + r * math.sin(ang));
    if (i == 0) {
      p.moveTo(pt.dx, pt.dy);
    } else {
      p.lineTo(pt.dx, pt.dy);
    }
  }
  p.close();
  return p;
}

Path _diamondPath(Offset c, double rx, double ry) => Path()
  ..moveTo(c.dx, c.dy - ry)
  ..lineTo(c.dx + rx, c.dy)
  ..lineTo(c.dx, c.dy + ry)
  ..lineTo(c.dx - rx, c.dy)
  ..close();

Path _shieldPath(Offset c, double w, double h) {
  final hw = w / 2;
  final top = c.dy - h / 2;
  return Path()
    ..moveTo(c.dx, top)
    ..lineTo(c.dx + hw, top + h * 0.14)
    ..lineTo(c.dx + hw * 0.92, top + h * 0.56)
    ..cubicTo(c.dx + hw * 0.72, top + h * 0.84, c.dx + hw * 0.30, top + h * 0.94, c.dx, top + h)
    ..cubicTo(c.dx - hw * 0.30, top + h * 0.94, c.dx - hw * 0.72, top + h * 0.84, c.dx - hw * 0.92, top + h * 0.56)
    ..lineTo(c.dx - hw, top + h * 0.14)
    ..close();
}

Path _partialPolyline(List<Offset> pts, double frac) {
  final path = Path();
  if (frac <= 0 || pts.length < 2) return path;
  var total = 0.0;
  final segs = <double>[];
  for (var i = 0; i < pts.length - 1; i++) {
    final d = (pts[i + 1] - pts[i]).distance;
    segs.add(d);
    total += d;
  }
  var rem = total * frac.clamp(0.0, 1.0);
  path.moveTo(pts.first.dx, pts.first.dy);
  for (var i = 0; i < segs.length; i++) {
    if (rem >= segs[i]) {
      path.lineTo(pts[i + 1].dx, pts[i + 1].dy);
      rem -= segs[i];
    } else {
      final t = segs[i] > 0 ? rem / segs[i] : 0.0;
      path.lineTo(
        pts[i].dx + (pts[i + 1].dx - pts[i].dx) * t,
        pts[i].dy + (pts[i + 1].dy - pts[i].dy) * t,
      );
      break;
    }
  }
  return path;
}

class _CustomRowBar extends StatelessWidget {
  final String style;
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;
  final bool compact;

  const _CustomRowBar({
    required this.style,
    required this.metric,
    required this.fraction,
    required this.palette,
    required this.compact,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        SizedBox(
          width: 26,
          child: Text(metric.label, style: TextStyle(fontSize: 9.5, color: palette.fgSec)),
        ),
        Expanded(
          child: SizedBox(
            height: compact ? 15 : 17,
            child: CustomPaint(
              painter: _RowBarPainter(style: style, pct: metric.pct, frac: fraction, palette: palette),
            ),
          ),
        ),
        const SizedBox(width: 5),
        SizedBox(
          width: 32,
          child: Text(
            fmtPct(metric.pct),
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
              fontFeatures: const [FontFeature.tabularFigures()],
            ),
          ),
        ),
      ],
    );
  }
}

class _RowBarPainter extends CustomPainter {
  final String style;
  final double? pct;
  final double frac;
  final AgPalette palette;

  _RowBarPainter({required this.style, required this.pct, required this.frac, required this.palette});

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final cy = h / 2;
    final col = palette.quotaColor(pct);
    final trackPaint = Paint()..color = palette.track;
    final colPaint = Paint()..color = col;

    switch (style) {
      case 'slim_line':
        const th = 2.8;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, cy - th / 2, w, th), const Radius.circular(2)), trackPaint);
        if (pct != null) {
          if (frac > 0) {
            canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, cy - th / 2, math.max(2.0, w * frac), th), const Radius.circular(2)), colPaint);
          }
          final px = (w * frac).clamp(4.0, math.max(4.0, w - 4.0)).toDouble();
          canvas.drawCircle(Offset(px, cy), 4.2, colPaint);
          canvas.drawCircle(Offset(px, cy), 1.6, Paint()..color = palette.bgCard);
        }
        break;
      case 'pill_bar':
        final bh = math.min(h - 2.0, 11.5);
        final by = (h - bh) / 2;
        final outer = RRect.fromRectAndRadius(Rect.fromLTWH(0, by, w, bh), Radius.circular(bh / 2));
        canvas.drawRRect(outer, trackPaint);
        canvas.drawRRect(outer, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = 1);
        if (pct != null && frac > 0) {
          final fw = math.max(bh * 0.7, (w - 3.0) * frac).clamp(0.0, math.max(0.0, w - 3.0)).toDouble();
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(1.5, by + 1.5, fw, bh - 3), Radius.circular((bh - 3) / 2)), colPaint);
        }
        break;
      case 'chevron_bar':
        const n = 8;
        const gap = 1.6;
        final cw = (w - gap * (n - 1)) / n;
        final ch = math.min(h - 3, 10.0);
        final top = (h - ch) / 2;
        final tip = math.min(3.2, cw * 0.45);
        final lit = pct == null ? 0 : (frac * n).round();
        for (var i = 0; i < n; i++) {
          final ox = i * (cw + gap);
          final p = Path()
            ..moveTo(ox, top)
            ..lineTo(ox + cw - tip, top)
            ..lineTo(ox + cw, top + ch / 2)
            ..lineTo(ox + cw - tip, top + ch)
            ..lineTo(ox, top + ch)
            ..lineTo(ox + tip, top + ch / 2)
            ..close();
          canvas.drawPath(p, (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'stripe_bar':
        final bh = math.min(h - 3.0, 9.5);
        final by = (h - bh) / 2;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, w, bh), const Radius.circular(3)), trackPaint);
        if (pct != null && frac > 0) {
          final fw = math.max(3.0, w * frac);
          final rr = RRect.fromRectAndRadius(Rect.fromLTWH(0, by, fw, bh), const Radius.circular(3));
          canvas.save();
          canvas.clipRRect(rr);
          canvas.drawRect(Rect.fromLTWH(0, by, fw, bh), colPaint);
          final sp = Paint()..color = Colors.white.withValues(alpha: 0.28)..strokeWidth = 2.0;
          for (var sx = -bh; sx < fw + bh; sx += 5.5) {
            canvas.drawLine(Offset(sx, by + bh), Offset(sx + bh, by), sp);
          }
          canvas.restore();
        }
        break;
      case 'gradient_bar':
        final bh = math.min(h - 3, 8.5);
        final by = (h - bh) / 2;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, w, bh), Radius.circular(bh / 2)), trackPaint);
        if (pct != null && frac > 0) {
          final fw = math.max(4.0, w * frac);
          final grad = LinearGradient(colors: [palette.crit, palette.warn, palette.ok]).createShader(Rect.fromLTWH(0, by, w, bh));
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, fw, bh), Radius.circular(bh / 2)), Paint()..shader = grad);
        }
        break;
      case 'ruler_bar':
        const bh = 4.6;
        final by = cy - bh / 2 - 2;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, w, bh), const Radius.circular(2)), trackPaint);
        if (pct != null && frac > 0) {
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, math.max(3.0, w * frac), bh), const Radius.circular(2)), colPaint);
        }
        for (var i = 0; i <= 10; i++) {
          final tx = w * (i / 10);
          final th = i % 5 == 0 ? 4.5 : 2.5;
          canvas.drawLine(Offset(tx, by + bh + 1), Offset(tx, by + bh + 1 + th), Paint()..color = palette.fgMuted.withValues(alpha: i % 5 == 0 ? 0.7 : 0.4)..strokeWidth = 1);
        }
        if (pct != null) {
          final mx = w * frac;
          canvas.drawLine(Offset(mx, by - 1.5), Offset(mx, by + bh + 2.5), Paint()..color = palette.fg..strokeWidth = 1.8);
        }
        break;
      case 'split_bar':
        const bh = 3.2;
        const gap = 2.6;
        final y1 = cy - bh - gap / 2;
        final y2 = cy + gap / 2;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, y1, w, bh), const Radius.circular(2)), trackPaint);
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, y2, w, bh), const Radius.circular(2)), trackPaint);
        if (pct != null && frac > 0) {
          final fw = math.max(3.0, w * frac);
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, y1, fw, bh), const Radius.circular(2)), colPaint);
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(w - fw, y2, fw, bh), const Radius.circular(2)), Paint()..color = col.withValues(alpha: 0.72));
        }
        break;
      case 'battery_h':
        const nubW = 2.8;
        final bw = math.max(10.0, w - nubW - 1.0);
        final bh = math.min(h - 2, 11.0);
        final by = (h - bh) / 2;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0.6, by, bw - 0.6, bh), const Radius.circular(2.2)), Paint()..color = palette.fgSec.withValues(alpha: 0.65)..style = PaintingStyle.stroke..strokeWidth = 1.2);
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(bw + 0.8, by + bh * 0.25, nubW, bh * 0.5), const Radius.circular(1)), Paint()..color = palette.fgSec.withValues(alpha: 0.65));
        if (pct != null && frac > 0) {
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(2.2, by + 2.0, math.max(2.5, (bw - 4.4) * frac), bh - 4.0), const Radius.circular(1)), colPaint);
        }
        break;
      case 'dot_matrix':
        const cols = 5, rows = 2;
        final dx = w / cols;
        final dy = math.min(h - 1, 10.5) / rows;
        final r = math.min(math.min(dx * 0.28, dy * 0.42), 2.8);
        final y0 = (h - dy * rows) / 2 + dy / 2;
        final lit = pct == null ? 0 : (frac * cols).round();
        for (var c = 0; c < cols; c++) {
          for (var rr = 0; rr < rows; rr++) {
            canvas.drawCircle(Offset(dx * (c + 0.5), y0 + dy * rr), r, (pct != null && c < lit) ? colPaint : trackPaint);
          }
        }
        break;
      case 'pixel_bar':
        const segs = 10;
        const gap = 1.5;
        final sw = (w - gap * (segs - 1)) / segs;
        final sh = math.min(h - 3, 9.0);
        final sy = (h - sh) / 2;
        final lit = pct == null ? 0 : (frac * segs).round();
        for (var i = 0; i < segs; i++) {
          canvas.drawRect(Rect.fromLTWH(i * (sw + gap), sy, sw, sh), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'hex_cells':
        const n = 5;
        final step = w / n;
        final r = math.min(math.min(step * 0.42, (h - 1) * 0.5), 5.4);
        final lit = pct == null ? 0 : (frac * n).round();
        for (var i = 0; i < n; i++) {
          canvas.drawPath(_hexagonPath(Offset(step * (i + 0.5), cy), r), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'star_5':
        const n = 5;
        final step = w / n;
        final outR = math.min(math.min(step * 0.45, (h - 1) * 0.54), 5.8);
        final fillTotal = pct == null ? 0.0 : frac * n;
        for (var i = 0; i < n; i++) {
          final sc = Offset(step * (i + 0.5), cy);
          final sp = _starPath(sc, outR, outR * 0.45);
          canvas.drawPath(sp, trackPaint);
          final part = (fillTotal - i).clamp(0.0, 1.0);
          if (part > 0) {
            canvas.save();
            canvas.clipRect(Rect.fromLTWH(sc.dx - outR - 1, sc.dy - outR - 1, (outR * 2 + 2) * part, outR * 2 + 2));
            canvas.drawPath(sp, colPaint);
            canvas.restore();
          }
        }
        break;
      case 'dots_row':
        const n = 5;
        final step = w / n;
        final r = math.min(math.min(step * 0.34, (h - 2) * 0.45), 4.6);
        final fillTotal = pct == null ? 0.0 : frac * n;
        for (var i = 0; i < n; i++) {
          final dc = Offset(step * (i + 0.5), cy);
          final part = (fillTotal - i).clamp(0.0, 1.0);
          if (part >= 0.85) {
            canvas.drawCircle(dc, r, colPaint);
          } else if (part >= 0.3) {
            canvas.drawCircle(dc, r, trackPaint);
            canvas.drawCircle(dc, r * 0.62, colPaint);
          } else {
            canvas.drawCircle(dc, r, trackPaint);
          }
        }
        break;
      case 'spark_area':
        final bot = h - 2;
        final top = 2.0;
        canvas.drawLine(Offset(0, bot), Offset(w, bot), Paint()..color = palette.track..strokeWidth = 1);
        if (pct != null && frac > 0) {
          final ah = (bot - top) * frac;
          final pts = [
            Offset(0, bot - ah * 0.55),
            Offset(w * 0.25, bot - ah * 0.78),
            Offset(w * 0.50, bot - ah * 0.62),
            Offset(w * 0.75, bot - ah * 0.92),
            Offset(w, bot - ah),
          ];
          final area = Path()..moveTo(0, bot);
          final line = Path()..moveTo(pts.first.dx, pts.first.dy);
          for (var i = 0; i < pts.length; i++) {
            area.lineTo(pts[i].dx, pts[i].dy);
            if (i > 0) line.lineTo(pts[i].dx, pts[i].dy);
          }
          area.lineTo(w, bot);
          area.close();
          canvas.drawPath(area, Paint()..color = col.withValues(alpha: 0.28));
          canvas.drawPath(line, Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = 1.6);
        }
        break;
      case 'bracket_bar':
        final bh = math.min(h - 3.0, 10.0);
        final by = (h - bh) / 2;
        const bwBr = 3.0;
        final bp = Paint()
          ..color = palette.fgSec.withValues(alpha: 0.85)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.4;
        final lb = Path()
          ..moveTo(bwBr, by - 0.5)
          ..lineTo(0.7, by - 0.5)
          ..lineTo(0.7, by + bh + 0.5)
          ..lineTo(bwBr, by + bh + 0.5);
        final rb = Path()
          ..moveTo(w - bwBr, by - 0.5)
          ..lineTo(w - 0.7, by - 0.5)
          ..lineTo(w - 0.7, by + bh + 0.5)
          ..lineTo(w - bwBr, by + bh + 0.5);
        canvas.drawPath(lb, bp);
        canvas.drawPath(rb, bp);
        const blocks = 8;
        const innerX = 4.5;
        final innerW = math.max(16.0, w - 9.0);
        const gap = 1.6;
        final segW = (innerW - gap * (blocks - 1)) / blocks;
        final lit = pct == null ? 0 : (frac * blocks).round();
        for (var i = 0; i < blocks; i++) {
          final bx = innerX + i * (segW + gap);
          if (pct != null && i < lit) {
            canvas.drawRect(Rect.fromLTWH(bx, by + 1.0, segW, bh - 2.0), colPaint);
          } else {
            canvas.drawCircle(Offset(bx + segW / 2, by + bh / 2), 1.2, trackPaint);
          }
        }
        break;
      case 'progress_pin':
        final by = h * 0.72;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by - 1.5, w, 3), const Radius.circular(1.5)), trackPaint);
        if (pct != null) {
          if (frac > 0) {
            canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by - 1.5, math.max(2.0, w * frac), 3), const Radius.circular(1.5)), colPaint);
          }
          final px = (w * frac).clamp(4.0, math.max(4.0, w - 4.0)).toDouble();
          final tri = Path()
            ..moveTo(px, by - 1.8)
            ..lineTo(px - 3.6, by - 7.5)
            ..lineTo(px + 3.6, by - 7.5)
            ..close();
          canvas.drawPath(tri, colPaint);
        }
        break;
      default:
        if (!paintWave1Row(canvas, size, style, pct, frac, palette) &&
            !paintWave2Row(canvas, size, style, pct, frac, palette) &&
            !paintWave3Row(canvas, size, style, pct, frac, palette) &&
            !paintWave4Row(canvas, size, style, pct, frac, palette) &&
            !paintWave5Row(canvas, size, style, pct, frac, palette) &&
            !paintWave6Row(canvas, size, style, pct, frac, palette) &&
            !paintWave7Row(canvas, size, style, pct, frac, palette)) {
          paintWave8Row(canvas, size, style, pct, frac, palette);
        }
        break;
    }
  }

  @override
  bool shouldRepaint(covariant _RowBarPainter old) =>
      old.style != style || old.pct != pct || old.frac != frac || old.palette != palette;
}

class _CustomSideGauge extends StatelessWidget {
  final String style;
  final MetricSpec metric;
  final double fraction;
  final AgPalette palette;
  final bool compact;

  const _CustomSideGauge({
    required this.style,
    required this.metric,
    required this.fraction,
    required this.palette,
    required this.compact,
  });

  @override
  Widget build(BuildContext context) {
    final w = compact ? 44.0 : 58.0;
    final h = compact ? 36.0 : 48.0;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: w,
          height: h,
          child: CustomPaint(
            painter: _SideGaugePainter(style: style, pct: metric.pct, frac: fraction, palette: palette, compact: compact),
          ),
        ),
        const SizedBox(height: 2),
        Text(metric.label, style: TextStyle(fontSize: 9.5, color: palette.fgSec)),
        if (!compact && metric.resetShort.isNotEmpty)
          Text(metric.resetShort, style: TextStyle(fontSize: 9, color: palette.fgMuted)),
      ],
    );
  }
}

class _SideGaugePainter extends CustomPainter {
  final String style;
  final double? pct;
  final double frac;
  final AgPalette palette;
  final bool compact;

  _SideGaugePainter({
    required this.style,
    required this.pct,
    required this.frac,
    required this.palette,
    required this.compact,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final cx = w / 2;
    final cy = h / 2;
    final r = math.min(w, h) * 0.42;
    final col = palette.quotaColor(pct);
    final trackPaint = Paint()..color = palette.track;
    final colPaint = Paint()..color = col;
    final valTxt = fmtPct(pct);
    final valFg = pct == null ? palette.fgMuted : palette.fg;
    final valFs = compact ? 8.0 : 10.2;
    final topFs = compact ? 8.2 : 10.0;

    switch (style) {
      case 'arc_270':
        final lw = compact ? 3.4 : 4.6;
        final rect = Rect.fromCircle(center: Offset(cx, cy), radius: r);
        const st = 135 * math.pi / 180;
        const sp = 270 * math.pi / 180;
        canvas.drawArc(rect, st, sp, false, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = lw..strokeCap = StrokeCap.round);
        if (pct != null && frac > 0) {
          canvas.drawArc(rect, st, sp * frac, false, Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = lw..strokeCap = StrokeCap.round);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs, valFg);
        break;
      case 'ring_dashed':
        const segs = 12;
        final step = 2 * math.pi / segs;
        final gap = step * 0.24;
        final lit = pct == null ? 0 : (frac * segs).round();
        final rect = Rect.fromCircle(center: Offset(cx, cy), radius: r);
        final lw = compact ? 3.5 : 4.8;
        for (var i = 0; i < segs; i++) {
          canvas.drawArc(
            rect,
            -math.pi / 2 + i * step + gap / 2,
            step - gap,
            false,
            Paint()..color = (pct != null && i < lit) ? col : palette.track..style = PaintingStyle.stroke..strokeWidth = lw,
          );
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs, valFg);
        break;
      case 'ring_thick':
        final lw = compact ? 5.6 : 7.6;
        final rect = Rect.fromCircle(center: Offset(cx, cy), radius: r - lw * 0.1);
        canvas.drawArc(rect, 0, 2 * math.pi, false, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = lw);
        if (pct != null && frac > 0) {
          canvas.drawArc(rect, -math.pi / 2, 2 * math.pi * frac, false, Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = lw);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.3, valFg);
        break;
      case 'ring_double':
        final ro = Rect.fromCircle(center: Offset(cx, cy), radius: r);
        final ri = Rect.fromCircle(center: Offset(cx, cy), radius: r - (compact ? 3.8 : 5.0));
        canvas.drawArc(ro, 0, 2 * math.pi, false, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = compact ? 1.8 : 2.3);
        canvas.drawArc(ri, 0, 2 * math.pi, false, Paint()..color = palette.track.withValues(alpha: 0.16)..style = PaintingStyle.stroke..strokeWidth = compact ? 2.0 : 2.8);
        if (pct != null && frac > 0) {
          canvas.drawArc(ro, -math.pi / 2, 2 * math.pi * frac, false, Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = compact ? 1.8 : 2.3..strokeCap = StrokeCap.round);
          canvas.drawArc(ri, -math.pi / 2, 2 * math.pi * frac, false, Paint()..color = col.withValues(alpha: 0.72)..style = PaintingStyle.stroke..strokeWidth = compact ? 2.0 : 2.8..strokeCap = StrokeCap.round);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.4, valFg);
        break;
      case 'ring_ticks':
        const ticks = 16;
        final lit = pct == null ? 0 : (frac * ticks).round();
        for (var i = 0; i < ticks; i++) {
          final ang = -math.pi / 2 + 2 * math.pi * i / ticks;
          final rIn = r - (i % 4 == 0 ? (compact ? 3.8 : 5.0) : (compact ? 2.2 : 3.2));
          final rOut = r + 1.2;
          canvas.drawLine(
            Offset(cx + rIn * math.cos(ang), cy + rIn * math.sin(ang)),
            Offset(cx + rOut * math.cos(ang), cy + rOut * math.sin(ang)),
            Paint()..color = (pct != null && i < lit) ? col : palette.track..strokeWidth = compact ? 1.6 : 2.1..strokeCap = StrokeCap.round,
          );
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.4, valFg);
        break;
      case 'pie_fill':
        final pr = r + 1.0;
        canvas.drawCircle(Offset(cx, cy), pr, trackPaint);
        if (pct != null && frac > 0) {
          canvas.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr), -math.pi / 2, 2 * math.pi * frac, true, colPaint);
        }
        canvas.drawCircle(Offset(cx, cy), pr * 0.62, Paint()..color = palette.bgCard.withValues(alpha: 0.88));
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.2, valFg);
        break;
      case 'compass_arc':
        final cr = r;
        final c = Offset(cx, cy + 2);
        final rect = Rect.fromCircle(center: c, radius: cr);
        const st = 160 * math.pi / 180;
        const sp = 220 * math.pi / 180;
        canvas.drawArc(rect, st, sp, false, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = compact ? 2.8 : 3.8..strokeCap = StrokeCap.round);
        if (pct != null && frac > 0) {
          final ang = st + sp * frac;
          canvas.drawArc(rect, st, sp * frac, false, Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = compact ? 2.8 : 3.8..strokeCap = StrokeCap.round);
          canvas.drawLine(c, Offset(c.dx + (cr - 2) * math.cos(ang), c.dy + (cr - 2) * math.sin(ang)), Paint()..color = palette.fg..strokeWidth = 1.6);
          canvas.drawCircle(c, 2.2, colPaint);
        }
        _drawText(canvas, valTxt, Offset(cx, c.dy + cr * 0.56), valFs - 0.2, valFg);
        break;
      case 'eq_stack':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        const segs = 8;
        final lit = pct == null ? 0 : (frac * segs).round();
        final bw = compact ? 16.0 : 24.0;
        final top = compact ? 12.0 : 15.0;
        final bot = h - 1;
        const gap = 1.4;
        final sh = ((bot - top) - gap * (segs - 1)) / segs;
        for (var i = 0; i < segs; i++) {
          final yy = bot - (i + 1) * sh - i * gap;
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - bw / 2, yy, bw, sh), const Radius.circular(1)), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'eq_mirror':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        const hs = [0.45, 0.78, 1.0, 0.78, 0.45];
        final bw = compact ? 3.5 : 5.0;
        const gap = 2.4;
        final maxH = h - (compact ? 14 : 18);
        final sx = cx - (hs.length * bw + (hs.length - 1) * gap) / 2;
        final lit = pct == null ? 0 : (frac * 5).round();
        final mcy = (h + (compact ? 10 : 13)) / 2;
        for (var i = 0; i < hs.length; i++) {
          final bh = maxH * hs[i];
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(sx + i * (bw + gap), mcy - bh / 2, bw, bh), Radius.circular(bw / 2)), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'capsule_vert':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        final tw = compact ? 6.5 : 9.0;
        final top = compact ? 12.0 : 15.0;
        final br = compact ? 5.2 : 7.0;
        final bcy = h - br - 1;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - tw / 2, top, tw, bcy - top), Radius.circular(tw / 2)), trackPaint);
        canvas.drawCircle(Offset(cx, bcy), br, trackPaint);
        if (pct != null) {
          canvas.drawCircle(Offset(cx, bcy), br - 1.2, colPaint);
          if (frac > 0) {
            final fh = math.max(3.0, (bcy - top - 3) * frac);
            canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - (tw - 2) / 2, bcy - fh, tw - 2, fh), Radius.circular((tw - 2) / 2)), colPaint);
          }
        }
        break;
      case 'waterfall_cols':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        const n = 6;
        final bw = compact ? 3.8 : 5.2;
        const gap = 1.8;
        final bot = h - 1;
        final maxH = h - (compact ? 14 : 18);
        final sx = cx - (n * bw + (n - 1) * gap) / 2;
        final lit = pct == null ? 0 : (frac * n).round();
        for (var i = 0; i < n; i++) {
          final bh = maxH * (0.28 + 0.72 * (i / (n - 1)));
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(sx + i * (bw + gap), bot - bh, bw, bh), const Radius.circular(1.2)), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'signal_bars':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        const n = 5;
        final bw = compact ? 4.4 : 6.0;
        const gap = 2.0;
        final bot = h - 1;
        final maxH = h - (compact ? 14 : 18);
        final sx = cx - (n * bw + (n - 1) * gap) / 2;
        final lit = (pct != null && pct! > 0) ? (frac * n).ceil() : 0;
        for (var i = 0; i < n; i++) {
          final bh = maxH * ((i + 1) / n);
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(sx + i * (bw + gap), bot - bh, bw, bh), const Radius.circular(1.5)), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'cylinder_3d':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        final cw = compact ? 20.0 : 28.0;
        final top = compact ? 13.0 : 17.0;
        final bot = h - 4;
        const ry = 3.2;
        final ch = bot - top;
        canvas.drawRect(Rect.fromLTWH(cx - cw / 2, top, cw, ch), trackPaint);
        canvas.drawOval(Rect.fromCenter(center: Offset(cx, bot), width: cw, height: ry * 2), trackPaint);
        canvas.drawOval(Rect.fromCenter(center: Offset(cx, top), width: cw, height: ry * 2), trackPaint);
        if (pct != null && frac > 0) {
          final fh = math.max(2.0, ch * frac);
          final fy = bot - fh;
          canvas.drawRect(Rect.fromLTWH(cx - cw / 2, fy, cw, fh), colPaint);
          canvas.drawOval(Rect.fromCenter(center: Offset(cx, bot), width: cw, height: ry * 2), colPaint);
          canvas.drawOval(Rect.fromCenter(center: Offset(cx, fy), width: cw, height: ry * 2), Paint()..color = Color.lerp(col, Colors.white, 0.25)!);
          canvas.drawRect(Rect.fromLTWH(cx - cw * 0.28, fy, cw * 0.14, fh), Paint()..color = Colors.white.withValues(alpha: 0.22));
        }
        break;
      case 'wave_bars':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        const n = 7;
        final bw = compact ? 3.0 : 4.2;
        const gap = 1.6;
        final bot = h - 1;
        final maxH = h - (compact ? 14 : 18);
        final sx = cx - (n * bw + (n - 1) * gap) / 2;
        final lit = pct == null ? 0 : (frac * n).round();
        for (var i = 0; i < n; i++) {
          final bh = maxH * (0.35 + 0.65 * math.sin((i + 0.6) * math.pi / n).abs());
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(sx + i * (bw + gap), bot - bh, bw, bh), Radius.circular(bw / 2)), (pct != null && i < lit) ? colPaint : trackPaint);
        }
        break;
      case 'battery_v':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        final bw = compact ? 15.0 : 20.0;
        final top = compact ? 14.0 : 18.0;
        final bot = h - 1;
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - bw * 0.25, top - 2.6, bw * 0.5, 2.6), const Radius.circular(0.8)), Paint()..color = palette.fgSec.withValues(alpha: 0.65));
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - bw / 2, top, bw, bot - top), const Radius.circular(2.4)), Paint()..color = palette.fgSec.withValues(alpha: 0.65)..style = PaintingStyle.stroke..strokeWidth = 1.3);
        if (pct != null && frac > 0) {
          final ih = math.max(2.5, (bot - top - 4) * frac);
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - bw / 2 + 2, bot - 2 - ih, bw - 4, ih), const Radius.circular(1.2)), colPaint);
        }
        break;
      case 'vu_meter':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        final boxW = compact ? 38.0 : 52.0;
        final boxH = h - (compact ? 12 : 16);
        final by = h - boxH - 1;
        final rr = RRect.fromRectAndRadius(Rect.fromLTWH(cx - boxW / 2, by, boxW, boxH), const Radius.circular(3));
        canvas.drawRRect(rr, trackPaint);
        canvas.drawRRect(rr, Paint()..color = palette.fgMuted.withValues(alpha: 0.45)..style = PaintingStyle.stroke..strokeWidth = 1);
        final vr = boxH * 0.72;
        final pc = Offset(cx, by + boxH - 3);
        final vrect = Rect.fromCircle(center: pc, radius: vr);
        final lw = compact ? 2.4 : 3.2;
        canvas.drawArc(vrect, 200 * math.pi / 180, 40 * math.pi / 180, false, Paint()..color = palette.crit..style = PaintingStyle.stroke..strokeWidth = lw);
        canvas.drawArc(vrect, 242 * math.pi / 180, 36 * math.pi / 180, false, Paint()..color = palette.warn..style = PaintingStyle.stroke..strokeWidth = lw);
        canvas.drawArc(vrect, 280 * math.pi / 180, 60 * math.pi / 180, false, Paint()..color = palette.ok..style = PaintingStyle.stroke..strokeWidth = lw);
        if (pct != null) {
          final ang = (200 + 140 * frac) * math.pi / 180;
          canvas.drawLine(pc, Offset(pc.dx + (vr + 1) * math.cos(ang), pc.dy + (vr + 1) * math.sin(ang)), Paint()..color = palette.fg..strokeWidth = 1.6);
        }
        break;
      case 'radar_sweep':
        final pr = r + 1.0;
        for (final f in [0.42, 0.72, 1.0]) {
          canvas.drawCircle(Offset(cx, cy), pr * f, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = 1);
        }
        if (pct != null && frac > 0) {
          canvas.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr), -math.pi / 2, 2 * math.pi * frac, true, Paint()..color = col.withValues(alpha: 0.35));
          final ang = -math.pi / 2 + 2 * math.pi * frac;
          canvas.drawLine(Offset(cx, cy), Offset(cx + pr * math.cos(ang), cy + pr * math.sin(ang)), Paint()..color = col..strokeWidth = 1.8);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.3, valFg);
        break;
      case 'chip_die':
        final sz = compact ? 24.0 : 34.0;
        final pin = compact ? 3.2 : 4.4;
        final x0 = cx - sz / 2, y0 = cy - sz / 2;
        final pp = Paint()..color = palette.fgSec.withValues(alpha: 0.65)..strokeWidth = 1.2;
        for (var i = 1; i <= 3; i++) {
          final off = sz * i / 4;
          canvas.drawLine(Offset(x0 + off, y0 - pin), Offset(x0 + off, y0), pp);
          canvas.drawLine(Offset(x0 + off, y0 + sz), Offset(x0 + off, y0 + sz + pin), pp);
          canvas.drawLine(Offset(x0 - pin, y0 + off), Offset(x0, y0 + off), pp);
          canvas.drawLine(Offset(x0 + sz, y0 + off), Offset(x0 + sz + pin, y0 + off), pp);
        }
        final outer = RRect.fromRectAndRadius(Rect.fromLTWH(x0, y0, sz, sz), const Radius.circular(3));
        canvas.drawRRect(outer, trackPaint);
        if (pct != null && frac > 0) {
          canvas.save();
          canvas.clipRRect(RRect.fromRectAndRadius(Rect.fromLTWH(x0 + 1.5, y0 + 1.5, sz - 3, sz - 3), const Radius.circular(2)));
          final fh = (sz - 3) * frac;
          canvas.drawRect(Rect.fromLTWH(x0 + 1.5, y0 + sz - 1.5 - fh, sz - 3, fh), Paint()..color = col.withValues(alpha: 0.78));
          canvas.restore();
        }
        canvas.drawRRect(outer, Paint()..color = palette.fgSec.withValues(alpha: 0.55)..style = PaintingStyle.stroke..strokeWidth = 1);
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.5, valFg);
        break;
      case 'liquid_orb':
        final pr = r + 1.0;
        canvas.drawCircle(Offset(cx, cy), pr, trackPaint);
        if (pct != null && frac > 0) {
          canvas.save();
          canvas.clipPath(Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: pr - 1)));
          final levelY = cy + pr - (pr * 2) * frac;
          final wp = Path()
            ..moveTo(cx - pr - 2, cy + pr + 2)
            ..lineTo(cx - pr - 2, levelY)
            ..cubicTo(cx - pr * 0.35, levelY - 2.6, cx + pr * 0.35, levelY + 2.6, cx + pr + 2, levelY)
            ..lineTo(cx + pr + 2, cy + pr + 2)
            ..close();
          canvas.drawPath(wp, Paint()..color = col.withValues(alpha: 0.85));
          canvas.restore();
        }
        canvas.drawCircle(Offset(cx, cy), pr, Paint()..color = pct == null ? palette.track : col..style = PaintingStyle.stroke..strokeWidth = 1.4);
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.2, valFg);
        break;
      case 'diamond_fill':
        _paintClippedShape(canvas, _diamondPath(Offset(cx, cy), r + 1, r + 1), cx, cy, r + 1, frac, col, valTxt, valFs - 0.4, valFg);
        break;
      case 'shield_fill':
        _paintClippedShape(canvas, _shieldPath(Offset(cx, cy), (r + 1) * 1.75, (r + 1) * 1.9), cx, cy, r + 1, frac, col, valTxt, valFs - 0.4, valFg);
        break;
      case 'triangle_fill':
        final tri = Path()
          ..moveTo(cx, cy - r * 0.95)
          ..lineTo(cx + r * 1.1, cy + r * 0.9)
          ..lineTo(cx - r * 1.1, cy + r * 0.9)
          ..close();
        _paintClippedShape(canvas, tri, cx, cy + r * 0.25, r, frac, col, valTxt, valFs - 0.8, valFg);
        break;
      case 'hourglass_fill':
        _drawText(canvas, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
        final top = compact ? 12.0 : 16.0;
        final bot = h - 1;
        final mid = (top + bot) / 2;
        final hw = compact ? 9.5 : 13.5;
        final hg = Path()
          ..moveTo(cx - hw, top)
          ..lineTo(cx + hw, top)
          ..lineTo(cx + 1.8, mid)
          ..lineTo(cx + hw, bot)
          ..lineTo(cx - hw, bot)
          ..lineTo(cx - 1.8, mid)
          ..close();
        canvas.drawPath(hg, trackPaint);
        if (pct != null && frac > 0) {
          canvas.save();
          canvas.clipPath(hg);
          final th = (mid - top) * frac;
          canvas.drawRect(Rect.fromLTWH(cx - hw, mid - th, hw * 2, th), colPaint);
          final pileH = (bot - mid) * (0.2 + 0.72 * (1.0 - frac));
          final pile = Path()
            ..moveTo(cx - hw, bot)
            ..lineTo(cx, bot - pileH)
            ..lineTo(cx + hw, bot)
            ..close();
          canvas.drawPath(pile, Paint()..color = col.withValues(alpha: 0.58));
          canvas.restore();
        }
        canvas.drawPath(hg, Paint()..color = pct == null ? palette.track : col..style = PaintingStyle.stroke..strokeWidth = 1.2);
        break;
      case 'hex_gauge':
        final pr = r + 1.2;
        final pts = List.generate(6, (i) {
          final ang = -math.pi / 2 + i * math.pi / 3;
          return Offset(cx + pr * math.cos(ang), cy + pr * math.sin(ang));
        });
        pts.add(pts.first);
        canvas.drawPath(_hexagonPath(Offset(cx, cy), pr), Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = compact ? 3.0 : 4.0..strokeJoin = StrokeJoin.round);
        if (pct != null && frac > 0) {
          canvas.drawPath(_partialPolyline(pts, frac), Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = compact ? 3.0 : 4.0..strokeCap = StrokeCap.round..strokeJoin = StrokeJoin.round);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.3, valFg);
        break;
      case 'square_gauge':
        final pr = r;
        final pts = [
          Offset(cx, cy - pr),
          Offset(cx + pr, cy - pr),
          Offset(cx + pr, cy + pr),
          Offset(cx - pr, cy + pr),
          Offset(cx - pr, cy - pr),
          Offset(cx, cy - pr),
        ];
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy), width: pr * 2, height: pr * 2), Radius.circular(compact ? 5 : 7)), Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = compact ? 3.0 : 4.0);
        if (pct != null && frac > 0) {
          canvas.drawPath(_partialPolyline(pts, frac), Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = compact ? 3.0 : 4.0..strokeCap = StrokeCap.round..strokeJoin = StrokeJoin.round);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.3, valFg);
        break;
      case 'numeric_badge':
        final bw = compact ? 38.0 : 50.0;
        final bh = compact ? 22.0 : 28.0;
        final rr = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy), width: bw, height: bh), const Radius.circular(7));
        canvas.drawRRect(rr, pct == null ? trackPaint : colPaint);
        if (frac > 0) {
          final base = Offset(rr.left + 6, rr.bottom - 2.5);
          canvas.drawLine(base, base.translate((bw - 12) * frac, 0), Paint()
            ..color = _contrastFg(col)
            ..strokeWidth = 1.5
            ..strokeCap = StrokeCap.round);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), compact ? 10.2 : 12.2, pct == null ? palette.fgMuted : _contrastFg(col));
        break;
      case 'numeric_mono':
        _drawText(canvas, valTxt, Offset(cx, cy - 2), compact ? 12.0 : 14.5, pct == null ? palette.fgMuted : col);
        final uw = compact ? 32.0 : 44.0;
        final uy = cy + (compact ? 9.0 : 11.5);
        canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - uw / 2, uy, uw, 3), const Radius.circular(2)), trackPaint);
        if (pct != null && frac > 0) {
          canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - uw / 2, uy, math.max(3, uw * frac), 3), const Radius.circular(2)), colPaint);
        }
        break;
      case 'rings_nested':
        canvas.drawCircle(Offset(cx, cy), r, Paint()..color = palette.track..style = PaintingStyle.stroke..strokeWidth = compact ? 1.8 : 2.3);
        canvas.drawCircle(Offset(cx, cy), r - (compact ? 4.0 : 5.2), Paint()..color = palette.track.withValues(alpha: 0.14)..style = PaintingStyle.stroke..strokeWidth = compact ? 1.4 : 1.8);
        if (pct != null && frac > 0) {
          final ang = -math.pi / 2 + 2 * math.pi * frac;
          canvas.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r), -math.pi / 2, 2 * math.pi * frac, false, Paint()..color = col..style = PaintingStyle.stroke..strokeWidth = compact ? 2.4 : 3.2..strokeCap = StrokeCap.round);
          final dot = Offset(cx + r * math.cos(ang), cy + r * math.sin(ang));
          canvas.drawCircle(dot, compact ? 3.0 : 3.8, Paint()..color = palette.fg);
          canvas.drawCircle(dot, compact ? 1.8 : 2.2, colPaint);
        }
        _drawText(canvas, valTxt, Offset(cx, cy), valFs - 0.3, valFg);
        break;
      default:
        if (!paintWave1Side(canvas, size, style, pct, frac, palette, compact) &&
            !paintWave2Side(canvas, size, style, pct, frac, palette, compact) &&
            !paintWave3Side(canvas, size, style, pct, frac, palette, compact) &&
            !paintWave4Side(canvas, size, style, pct, frac, palette, compact) &&
            !paintWave5Side(canvas, size, style, pct, frac, palette, compact) &&
            !paintWave6Side(canvas, size, style, pct, frac, palette, compact) &&
            !paintWave7Side(canvas, size, style, pct, frac, palette, compact)) {
          paintWave8Side(canvas, size, style, pct, frac, palette, compact);
        }
        break;
    }
  }

  void _paintClippedShape(
    Canvas canvas,
    Path shape,
    double cx,
    double cy,
    double r,
    double frac,
    Color col,
    String text,
    double fs,
    Color fg,
  ) {
    canvas.drawPath(shape, Paint()..color = palette.track);
    if (pct != null && frac > 0) {
      canvas.save();
      canvas.clipPath(shape);
      final fh = (r * 2) * frac;
      canvas.drawRect(Rect.fromLTWH(cx - r - 2, cy + r - fh, r * 2 + 4, fh + 2), Paint()..color = col.withValues(alpha: 0.85));
      canvas.restore();
    }
    canvas.drawPath(shape, Paint()..color = pct == null ? palette.track : col..style = PaintingStyle.stroke..strokeWidth = 1.3);
    _drawText(canvas, text, Offset(cx, cy), fs, fg);
  }

  @override
  bool shouldRepaint(covariant _SideGaugePainter old) =>
      old.style != style || old.pct != pct || old.frac != frac || old.palette != palette || old.compact != compact;
}
