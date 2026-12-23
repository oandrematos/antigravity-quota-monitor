import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';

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
  return '${pct.round()}%';
}

class QuotaGroupCharts extends StatelessWidget {
  final String style;
  final List<MetricSpec> metrics;
  final AgPalette palette;
  final bool compact;

  const QuotaGroupCharts({
    super.key,
    required this.style,
    required this.metrics,
    required this.palette,
    this.compact = false,
  });

  @override
  Widget build(BuildContext context) {
    if (style == 'horizontal') {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: metrics
            .map((m) => Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: _HorizontalBar(metric: m, palette: palette),
                ))
            .toList(),
      );
    }
    if (style == 'segmented') {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: metrics
            .map((m) => Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: _SegmentedBar(metric: m, palette: palette, segments: 10),
                ))
            .toList(),
      );
    }
    if (style == 'table') {
      return Row(
        mainAxisSize: MainAxisSize.min,
        children: metrics
            .map((m) => Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 3),
                  child: _TableCellBar(metric: m, palette: palette),
                ))
            .toList(),
      );
    }
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: metrics.map((m) {
        Widget w;
        if (style == 'vertical') {
          w = _VerticalBar(metric: m, palette: palette, compact: compact);
        } else if (style == 'gauge') {
          w = _SemiGauge(metric: m, palette: palette, compact: compact);
        } else {
          w = _CircularRing(metric: m, palette: palette, compact: compact);
        }
        return Padding(
          padding: const EdgeInsets.only(right: 8),
          child: w,
        );
      }).toList(),
    );
  }
}

class _CircularRing extends StatelessWidget {
  final MetricSpec metric;
  final AgPalette palette;
  final bool compact;

  const _CircularRing({required this.metric, required this.palette, required this.compact});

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
              pct: metric.pct,
              color: palette.quotaColor(metric.pct),
              track: palette.track,
              strokeWidth: compact ? 3.5 : 4.5,
            ),
            child: Center(
              child: Text(
                fmtPct(metric.pct),
                style: TextStyle(
                  fontSize: compact ? 9.5 : 11.5,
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
  final double? pct;
  final Color color;
  final Color track;
  final double strokeWidth;

  _RingPainter({required this.pct, required this.color, required this.track, required this.strokeWidth});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (math.min(size.width, size.height) - strokeWidth) / 2;
    final trackPaint = Paint()
      ..color = track
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth;
    canvas.drawCircle(center, radius, trackPaint);

    if (pct != null && pct! > 0) {
      final sweep = 2 * math.pi * (pct!.clamp(0, 100) / 100);
      final arcPaint = Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth
        ..strokeCap = StrokeCap.round;
      canvas.drawArc(
        Rect.fromCircle(center: center, radius: radius),
        -math.pi / 2,
        sweep,
        false,
        arcPaint,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _RingPainter oldDelegate) =>
      oldDelegate.pct != pct || oldDelegate.color != color || oldDelegate.track != track;
}

class _SemiGauge extends StatelessWidget {
  final MetricSpec metric;
  final AgPalette palette;
  final bool compact;

  const _SemiGauge({required this.metric, required this.palette, required this.compact});

  @override
  Widget build(BuildContext context) {
    final w = compact ? 46.0 : 62.0;
    final h = compact ? 30.0 : 38.0;
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: w,
          height: h,
          child: CustomPaint(
            painter: _GaugePainter(
              pct: metric.pct,
              color: palette.quotaColor(metric.pct),
              track: palette.track,
              strokeWidth: compact ? 3.5 : 4.5,
            ),
            child: Align(
              alignment: Alignment.bottomCenter,
              child: Text(
                fmtPct(metric.pct),
                style: TextStyle(
                  fontSize: compact ? 9 : 11,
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
  final double? pct;
  final Color color;
  final Color track;
  final double strokeWidth;

  _GaugePainter({required this.pct, required this.color, required this.track, required this.strokeWidth});

  @override
  void paint(Canvas canvas, Size size) {
    final radius = math.min(size.width / 2 - strokeWidth, size.height - strokeWidth);
    final center = Offset(size.width / 2, size.height - 2);
    final rect = Rect.fromCircle(center: center, radius: radius);
    final tp = Paint()
      ..color = track
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(rect, math.pi, math.pi, false, tp);

    if (pct != null && pct! > 0) {
      final ap = Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth
        ..strokeCap = StrokeCap.round;
      canvas.drawArc(rect, math.pi, math.pi * (pct!.clamp(0, 100) / 100), false, ap);
    }
  }

  @override
  bool shouldRepaint(covariant _GaugePainter oldDelegate) =>
      oldDelegate.pct != pct || oldDelegate.color != color;
}

class _HorizontalBar extends StatelessWidget {
  final MetricSpec metric;
  final AgPalette palette;

  const _HorizontalBar({required this.metric, required this.palette});

  @override
  Widget build(BuildContext context) {
    final frac = metric.pct == null ? 0.0 : (metric.pct!.clamp(0, 100) / 100);
    return Row(
      children: [
        SizedBox(width: 28, child: Text(metric.label, style: TextStyle(fontSize: 10, color: palette.fgSec))),
        Expanded(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: frac,
              minHeight: 7,
              backgroundColor: palette.track,
              valueColor: AlwaysStoppedAnimation(palette.quotaColor(metric.pct)),
            ),
          ),
        ),
        const SizedBox(width: 6),
        SizedBox(
          width: 34,
          child: Text(
            fmtPct(metric.pct),
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 10.5,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
            ),
          ),
        ),
      ],
    );
  }
}

class _SegmentedBar extends StatelessWidget {
  final MetricSpec metric;
  final AgPalette palette;
  final int segments;

  const _SegmentedBar({required this.metric, required this.palette, this.segments = 10});

  @override
  Widget build(BuildContext context) {
    final lit = metric.pct == null ? 0 : (metric.pct!.clamp(0, 100) / (100 / segments)).round();
    final activeColor = palette.quotaColor(metric.pct);
    return Row(
      children: [
        SizedBox(width: 28, child: Text(metric.label, style: TextStyle(fontSize: 10, color: palette.fgSec))),
        Expanded(
          child: Row(
            children: List.generate(segments, (i) {
              return Expanded(
                child: Container(
                  height: 8,
                  margin: EdgeInsets.only(right: i == segments - 1 ? 0 : 2),
                  decoration: BoxDecoration(
                    color: (metric.pct != null && i < lit) ? activeColor : palette.track,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              );
            }),
          ),
        ),
        const SizedBox(width: 6),
        SizedBox(
          width: 34,
          child: Text(
            fmtPct(metric.pct),
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 10.5,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
            ),
          ),
        ),
      ],
    );
  }
}

class _VerticalBar extends StatelessWidget {
  final MetricSpec metric;
  final AgPalette palette;
  final bool compact;

  const _VerticalBar({required this.metric, required this.palette, required this.compact});

  @override
  Widget build(BuildContext context) {
    final frac = metric.pct == null ? 0.0 : (metric.pct!.clamp(0, 100) / 100);
    final h = compact ? 24.0 : 38.0;
    return SizedBox(
      width: compact ? 28 : 34,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            fmtPct(metric.pct),
            style: TextStyle(
              fontSize: 9.2,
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
              heightFactor: frac,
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
  final AgPalette palette;

  const _TableCellBar({required this.metric, required this.palette});

  @override
  Widget build(BuildContext context) {
    final frac = metric.pct == null ? 0.0 : (metric.pct!.clamp(0, 100) / 100);
    return SizedBox(
      width: 44,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            metric.pct == null ? '--' : '${metric.pct!.round()}',
            style: TextStyle(
              fontSize: 10.5,
              fontWeight: FontWeight.w700,
              color: metric.pct == null ? palette.fgMuted : palette.fg,
            ),
          ),
          const SizedBox(height: 2),
          ClipRRect(
            borderRadius: BorderRadius.circular(2),
            child: LinearProgressIndicator(
              value: frac,
              minHeight: 4,
              backgroundColor: palette.track,
              valueColor: AlwaysStoppedAnimation(palette.quotaColor(metric.pct)),
            ),
          ),
        ],
      ),
    );
  }
}
