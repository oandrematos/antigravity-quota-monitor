import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';

double clampFrac(double? pct) =>
    pct == null ? 0.0 : (pct.clamp(0.0, 100.0) / 100.0);

String fmtPctGauge(double? pct) {
  if (pct == null) return '--';
  return '${pct.round().clamp(0, 100)}%';
}

void drawGaugeText(
  Canvas canvas,
  String text,
  Offset center,
  double fontSize,
  Color color, {
  bool bold = true,
}) {
  final tp = TextPainter(
    text: TextSpan(
      text: text,
      style: TextStyle(
        fontSize: fontSize,
        fontWeight: bold ? FontWeight.w700 : FontWeight.w500,
        color: color,
        fontFeatures: const [FontFeature.tabularFigures()],
      ),
    ),
    textDirection: TextDirection.ltr,
  )..layout();
  tp.paint(canvas, Offset(center.dx - tp.width / 2, center.dy - tp.height / 2));
}

void drawBadgePct(
  Canvas canvas,
  Offset center,
  double? pct,
  double fs,
  AgPalette p,
) {
  final t = fmtPctGauge(pct);
  final wp = fs * (t.length * 0.64 + 0.72);
  final hp = fs + 3.4;
  canvas.drawRRect(
    RRect.fromRectAndRadius(
      Rect.fromCenter(center: center, width: wp, height: hp),
      Radius.circular(hp / 2),
    ),
    Paint()..color = p.bgCard.withValues(alpha: 0.90),
  );
  drawGaugeText(canvas, t, center, fs, pct == null ? p.fgMuted : p.fg);
}

Path polyPath(List<Offset> pts, {bool close = true}) {
  final path = Path();
  if (pts.isEmpty) return path;
  path.moveTo(pts.first.dx, pts.first.dy);
  for (var i = 1; i < pts.length; i++) {
    path.lineTo(pts[i].dx, pts[i].dy);
  }
  if (close) path.close();
  return path;
}

Path partialPoly(List<Offset> pts, double frac) {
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

Path hexPath(Offset c, double r) {
  final pts = List.generate(6, (i) {
    final a = -math.pi / 2 + i * (math.pi / 3);
    return Offset(c.dx + r * math.cos(a), c.dy + r * math.sin(a));
  });
  return polyPath(pts);
}

Path shieldPathAt(Offset c, double w, double h) {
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

Path heartPathAt(Offset c, double sz) {
  return Path()
    ..moveTo(c.dx, c.dy + sz * 0.48)
    ..cubicTo(c.dx - sz * 0.62, c.dy + sz * 0.05, c.dx - sz * 0.56, c.dy - sz * 0.52, c.dx, c.dy - sz * 0.16)
    ..cubicTo(c.dx + sz * 0.56, c.dy - sz * 0.52, c.dx + sz * 0.62, c.dy + sz * 0.05, c.dx, c.dy + sz * 0.48)
    ..close();
}

void drawRRectFill(Canvas c, double x, double y, double w, double h, double r, Paint paint) {
  if (w <= 0 || h <= 0) return;
  c.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(x, y, w, h), Radius.circular(r)), paint);
}

void drawRRectStroke(Canvas c, double x, double y, double w, double h, double r, Paint paint) {
  c.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(x, y, w, h), Radius.circular(r)), paint);
}

void drawClippedShapeVertical(
  Canvas canvas,
  Path shape,
  double minX,
  double maxX,
  double topY,
  double botY,
  double frac,
  Color col,
  Paint trackPaint,
  Color strokeCol,
) {
  canvas.drawPath(shape, trackPaint);
  if (frac > 0) {
    final fh = (botY - topY) * frac;
    canvas.save();
    canvas.clipPath(shape);
    canvas.drawRect(Rect.fromLTWH(minX - 2, botY - fh, (maxX - minX) + 4, fh + 2), Paint()..color = col);
    canvas.restore();
  }
  canvas.drawPath(
    shape,
    Paint()
      ..color = strokeCol
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.1,
  );
}

void drawClippedShapeHorizontal(
  Canvas canvas,
  Path shape,
  double x,
  double y,
  double w,
  double h,
  double frac,
  Color col,
  Paint trackPaint,
  Color? strokeCol,
) {
  canvas.drawPath(shape, trackPaint);
  if (frac > 0) {
    canvas.save();
    canvas.clipPath(shape);
    canvas.drawRect(Rect.fromLTWH(x, y - 1, math.max(2.0, w * frac), h + 2), Paint()..color = col);
    canvas.restore();
  }
  if (strokeCol != null) {
    canvas.drawPath(
      shape,
      Paint()
        ..color = strokeCol
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.0,
    );
  }
}

Paint strokeP(Color c, double w, {StrokeCap cap = StrokeCap.round, StrokeJoin join = StrokeJoin.round}) {
  return Paint()
    ..color = c
    ..style = PaintingStyle.stroke
    ..strokeWidth = w
    ..strokeCap = cap
    ..strokeJoin = join;
}

double d2r(double deg) => deg * math.pi / 180.0;
