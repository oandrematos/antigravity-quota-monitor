import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 8 (60 estilos): optics (20), pcb_circuits (20), culinary (20).
bool paintWave8Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    // --- optics rows (8) ---
    case 'ev_scale_bar':
      c.drawLine(Offset(0, cy + 2.4), Offset(w, cy + 2.4), strokeP(p.track, 1.2));
      for (var i = 0; i <= 12; i++) {
        final x = w * (i / 12);
        final th = i % 3 == 0 ? 5.6 : 2.8;
        c.drawLine(Offset(x, cy + 2.4), Offset(x, cy + 2.4 - th), strokeP(pct != null && (i / 12) <= f ? col : p.track, i % 3 == 0 ? 1.6 : 1.0));
      }
      if (pct != null) {
        c.drawCircle(Offset(w * f, cy - 3.6), 2.1, cp);
      }
      return true;
    case 'focal_length_bar':
      drawRRectFill(c, 0, cy - 1.6, w, 3.2, 1.6, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 1.6, math.max(2.0, w * f), 3.2, 1.6, cp);
      for (final pos in [0.12, 0.30, 0.55, 0.82]) {
        c.drawLine(Offset(w * pos, cy - 4.0), Offset(w * pos, cy + 4.0), strokeP(p.fgMuted, 1.1));
      }
      return true;
    case 'film_strip_35mm':
      drawRRectStroke(c, 0, cy - 3.8, w, 7.6, 1.2, strokeP(p.track, 1.1));
      const n = 5;
      const gap = 2.0;
      final bw = (w - 4 - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        drawRRectFill(c, 2 + i * (bw + gap), cy - 2.2, bw, 4.4, 0.8, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'laser_beam_bar':
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.track, 1.4));
      if (pct != null && f > 0) {
        c.drawLine(Offset(0, cy), Offset(w * f, cy), strokeP(col.withValues(alpha: 0.35), 4.6));
        c.drawLine(Offset(0, cy), Offset(w * f, cy), strokeP(col, 1.6));
        c.drawCircle(Offset(w * f, cy), 2.5, cp);
      }
      return true;
    case 'spectrum_bands_bar':
      const n = 8;
      const gap = 1.2;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final on = pct != null && i < lit;
        final cBand = i < 2 ? p.crit : (i < 5 ? p.warn : p.ok);
        drawRRectFill(c, i * (bw + gap), cy - 3.4, bw, 6.8, 1.2, Paint()..color = on ? cBand : p.track);
      }
      return true;
    case 'shutter_curtain':
      drawRRectStroke(c, 0, cy - 3.4, w, 6.8, 1.6, strokeP(p.track, 1.2));
      if (pct != null && f > 0) {
        final openW = math.max(3.0, w * f);
        drawRRectFill(c, (w - openW) / 2, cy - 2.8, openW, 5.6, 1.0, cp);
      }
      return true;
    case 'histogram_rgb_bar':
      const cols = [0.22, 0.45, 0.85, 0.96, 0.72, 0.58, 0.88, 0.64, 0.38, 0.20];
      final bw = w / cols.length;
      final lit = pct == null ? 0 : (f * cols.length).round();
      for (var i = 0; i < cols.length; i++) {
        final bh = 7.6 * cols[i];
        c.drawRect(Rect.fromLTWH(i * bw + 0.5, cy + 3.8 - bh, bw - 1.0, bh), pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'refraction_ray_bar':
      final ray = [Offset(0, cy - 2.8), Offset(w * 0.42, cy - 2.8), Offset(w * 0.58, cy + 2.6), Offset(w, cy + 2.6)];
      c.drawLine(Offset(w * 0.50, cy - 4.4), Offset(w * 0.50, cy + 4.4), strokeP(p.fgMuted.withValues(alpha: 0.55), 1.4));
      c.drawPath(polyPath(ray, close: false), strokeP(p.track, 1.5));
      if (pct != null && f > 0) c.drawPath(partialPoly(ray, f), strokeP(col, 2.2));
      return true;

    // --- pcb_circuits rows (8) ---
    case 'resistor_zigzag':
      final zz = Path()..moveTo(0, cy)..lineTo(w * 0.16, cy);
      const peaks = 6;
      for (var i = 0; i < peaks; i++) {
        final x = w * (0.16 + 0.68 * ((i + 0.5) / peaks));
        zz.lineTo(x, i.isEven ? cy - 3.6 : cy + 3.6);
      }
      zz
        ..lineTo(w * 0.84, cy)
        ..lineTo(w, cy);
      c.drawPath(zz, strokeP(p.track, 1.5));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(zz, strokeP(col, 2.0));
        c.restore();
      }
      return true;
    case 'pcb_trace_bus':
      final t1 = [Offset(0, cy - 2.4), Offset(w * 0.35, cy - 2.4), Offset(w * 0.45, cy - 0.8), Offset(w, cy - 0.8)];
      final t2 = [Offset(0, cy + 2.4), Offset(w * 0.55, cy + 2.4), Offset(w * 0.65, cy + 0.8), Offset(w, cy + 0.8)];
      c.drawPath(polyPath(t1, close: false), strokeP(p.track, 1.4));
      c.drawPath(polyPath(t2, close: false), strokeP(p.track, 1.4));
      if (pct != null && f > 0) {
        c.drawPath(partialPoly(t1, f), strokeP(col, 1.9));
        c.drawPath(partialPoly(t2, f), strokeP(col.withValues(alpha: 0.7), 1.6));
      }
      return true;
    case 'pin_header_bar':
      const n = 8;
      final step = (w - 4) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 2 + i * step + step * 0.5;
        final on = pct != null && i < lit;
        c.drawRect(Rect.fromCenter(center: Offset(x, cy), width: 4.8, height: 4.8), strokeP(on ? col : p.track, 1.3));
        c.drawRect(Rect.fromCenter(center: Offset(x, cy), width: 2.2, height: 2.2), on ? cp : tp);
      }
      return true;
    case 'fuse_glass_bar':
      drawRRectFill(c, 0, cy - 3.6, 5.5, 7.2, 1.4, Paint()..color = p.fgMuted);
      drawRRectFill(c, w - 5.5, cy - 3.6, 5.5, 7.2, 1.4, Paint()..color = p.fgMuted);
      drawRRectStroke(c, 5.5, cy - 3.0, w - 11.0, 6.0, 1.2, strokeP(p.track, 1.2));
      c.drawLine(Offset(6, cy), Offset(w - 6, cy), strokeP(p.track, 1.2));
      if (pct != null && f > 0) c.drawLine(Offset(6, cy), Offset(6 + (w - 12) * f, cy), strokeP(col, 2.2));
      return true;
    case 'smd_caps_row':
      const n = 6;
      const gap = 2.4;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final on = pct != null && i < lit;
        drawRRectFill(c, x, cy - 3.0, bw, 6.0, 1.0, Paint()..color = p.fgMuted.withValues(alpha: 0.45));
        drawRRectFill(c, x + 2.0, cy - 2.8, math.max(2.0, bw - 4.0), 5.6, 0.8, on ? cp : tp);
      }
      return true;
    case 'logic_analyzer_bar':
      final ttl = Path()..moveTo(0, cy + 3.0);
      const n = 6;
      final sw = w / n;
      for (var i = 0; i < n; i++) {
        final y = i.isEven ? cy - 3.0 : cy + 3.0;
        ttl
          ..lineTo(i * sw, y)
          ..lineTo((i + 1) * sw, y);
      }
      c.drawPath(ttl, strokeP(p.track, 1.4));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(ttl, strokeP(col, 2.0));
        c.restore();
      }
      return true;
    case 'ribbon_cable_bar':
      for (var row = 0; row < 4; row++) {
        final y = cy - 3.0 + row * 2.0;
        c.drawLine(Offset(0, y), Offset(w, y), strokeP(row == 0 ? p.crit.withValues(alpha: 0.45) : p.track, 1.2));
        if (pct != null && f > 0) {
          c.drawLine(Offset(0, y), Offset(w * f, y), strokeP(row == 0 ? p.crit : col, 1.2));
        }
      }
      return true;
    case 'solder_pads_bar':
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final on = pct != null && i < lit;
        c.drawOval(Rect.fromCenter(center: Offset(x, cy), width: 7.4, height: 4.8), strokeP(on ? col : p.track, 1.8));
        c.drawCircle(Offset(x, cy), 1.2, Paint()..color = p.bgCard);
      }
      return true;

    // --- culinary rows (8) ---
    case 'meat_probe_bar':
      drawRRectFill(c, 0, cy - 3.2, 10, 6.4, 3.0, Paint()..color = p.fgMuted);
      c.drawLine(Offset(10, cy), Offset(w - 2, cy), strokeP(p.track, 2.2));
      if (pct != null && f > 0) c.drawLine(Offset(10, cy), Offset(10 + (w - 12) * f, cy), strokeP(col, 2.6));
      return true;
    case 'scoville_heat_bar':
      const n = 6;
      const gap = 2.0;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final bh = 3.2 + (i / (n - 1)) * 4.4;
        drawRRectFill(c, x, cy + 3.8 - bh, bw, bh, 2.0, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'bread_slices_bar':
      const n = 7;
      const gap = 2.0;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        c.drawRRect(
          RRect.fromRectAndCorners(Rect.fromLTWH(x, cy - 3.4, bw, 6.8), topLeft: const Radius.circular(3.0), topRight: const Radius.circular(3.0), bottomLeft: const Radius.circular(1.0), bottomRight: const Radius.circular(1.0)),
          pct != null && i < lit ? cp : tp,
        );
      }
      return true;
    case 'rolling_pin_bar':
      drawRRectFill(c, 0, cy - 1.5, 6, 3.0, 1.4, Paint()..color = p.fgMuted);
      drawRRectFill(c, w - 6, cy - 1.5, 6, 3.0, 1.4, Paint()..color = p.fgMuted);
      drawRRectFill(c, 7, cy - 3.4, w - 14, 6.8, 2.2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 7, cy - 3.4, math.max(2.0, (w - 14) * f), 6.8, 2.2, cp);
      return true;
    case 'knife_edge_bar':
      final blade = polyPath([
        Offset(0, cy - 2.2),
        Offset(w * 0.22, cy - 2.2),
        Offset(w * 0.22, cy - 3.6),
        Offset(w * 0.85, cy - 3.6),
        Offset(w, cy + 2.8),
        Offset(w * 0.22, cy + 3.4),
        Offset(w * 0.22, cy + 2.2),
        Offset(0, cy + 2.2),
      ]);
      drawClippedShapeHorizontal(c, blade, 0, cy - 3.8, w, 7.6, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.4));
      return true;
    case 'grill_marks_bar':
      const n = 10;
      final step = (w - 4) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 2 + i * step;
        c.drawLine(Offset(x, cy + 3.4), Offset(x + step * 0.75, cy - 3.4), strokeP(pct != null && i < lit ? col : p.track, 2.1));
      }
      return true;
    case 'espresso_shots_bar':
      const n = 5;
      const gap = 3.0;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final cup = polyPath([Offset(x, cy - 3.4), Offset(x + bw, cy - 3.4), Offset(x + bw - 1.5, cy + 3.4), Offset(x + 1.5, cy + 3.4)]);
        c.drawPath(cup, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'spice_jar_row':
      const n = 6;
      const gap = 2.2;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        drawRRectFill(c, x + 1.2, cy - 4.0, math.max(2.0, bw - 2.4), 1.8, 0.8, Paint()..color = p.fgMuted);
        drawRRectFill(c, x, cy - 1.8, bw, 5.4, 1.4, pct != null && i < lit ? cp : tp);
      }
      return true;
  }
  return false;
}

bool paintWave8Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
  final w = sz.width;
  final h = sz.height;
  final cx = w / 2;
  final cy = h / 2;
  final r = math.min(w, h) * 0.41;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;
  final valTxt = fmtPctGauge(pct);
  final valFg = pct == null ? p.fgMuted : p.fg;
  final vf = compact ? 7.6 : 9.6;

  switch (style) {
    // --- optics side (12) ---
    case 'aperture_iris':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.8));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi / 3);
        final a2 = a + math.pi / 2.2;
        final on = pct != null && i < lit;
        c.drawLine(
          Offset(cx + r * 0.42 * math.cos(a), cy + r * 0.42 * math.sin(a)),
          Offset(cx + r * 0.92 * math.cos(a2), cy + r * 0.92 * math.sin(a2)),
          strokeP(on ? col : p.track, 2.0),
        );
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'fresnel_rings':
      final radii = [0.35, 0.56, 0.76, 0.96];
      final lit = pct == null ? 0 : (f * radii.length).ceil();
      for (var i = 0; i < radii.length; i++) {
        c.drawCircle(Offset(cx, cy), r * radii[i], strokeP(pct != null && i < lit ? col : p.track, 2.0 - i * 0.2));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'camera_viewfinder':
      final box = Rect.fromCenter(center: Offset(cx, cy), width: r * 1.85, height: r * 1.42);
      c.drawRect(box, strokeP(p.track, 1.4));
      c.drawLine(Offset(box.left + box.width / 3, box.top), Offset(box.left + box.width / 3, box.bottom), strokeP(p.track, 0.8));
      c.drawLine(Offset(box.left + box.width * 2 / 3, box.top), Offset(box.left + box.width * 2 / 3, box.bottom), strokeP(p.track, 0.8));
      c.drawLine(Offset(box.left, box.top + box.height / 3), Offset(box.right, box.top + box.height / 3), strokeP(p.track, 0.8));
      c.drawLine(Offset(box.left, box.top + box.height * 2 / 3), Offset(box.right, box.top + box.height * 2 / 3), strokeP(p.track, 0.8));
      if (pct != null && f > 0) c.drawLine(Offset(box.left, box.bottom + 3), Offset(box.left + box.width * f, box.bottom + 3), strokeP(col, 2.4));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'concave_lens':
      final lens = Path()
        ..moveTo(cx - r * 0.56, cy - r * 0.86)
        ..lineTo(cx + r * 0.56, cy - r * 0.86)
        ..quadraticBezierTo(cx + r * 0.12, cy, cx + r * 0.56, cy + r * 0.86)
        ..lineTo(cx - r * 0.56, cy + r * 0.86)
        ..quadraticBezierTo(cx - r * 0.12, cy, cx - r * 0.56, cy - r * 0.86)
        ..close();
      drawClippedShapeVertical(c, lens, cx - r, cx + r, cy - r * 0.86, cy + r * 0.86, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'convex_lens':
      final lens = Path()
        ..moveTo(cx, cy - r * 0.90)
        ..quadraticBezierTo(cx + r * 0.78, cy, cx, cy + r * 0.90)
        ..quadraticBezierTo(cx - r * 0.78, cy, cx, cy - r * 0.90)
        ..close();
      drawClippedShapeVertical(c, lens, cx - r, cx + r, cy - r * 0.90, cy + r * 0.90, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'polarizer_dial':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 2.0));
      c.save();
      c.translate(cx, cy);
      c.rotate(f * math.pi);
      for (var dy = -r * 0.55; dy <= r * 0.55; dy += r * 0.275) {
        c.drawLine(Offset(-r * 0.72, dy), Offset(r * 0.72, dy), strokeP(pct != null ? col.withValues(alpha: 0.75) : p.track, 1.4));
      }
      c.restore();
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'kaleidoscope_6':
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a0 = -math.pi / 2 + i * (math.pi / 3);
        final a1 = a0 + math.pi / 3 - 0.06;
        final tri = polyPath([Offset(cx, cy), Offset(cx + r * 0.92 * math.cos(a0), cy + r * 0.92 * math.sin(a0)), Offset(cx + r * 0.92 * math.cos(a1), cy + r * 0.92 * math.sin(a1))]);
        c.drawPath(tri, pct != null && i < lit ? (Paint()..color = col.withValues(alpha: i.isEven ? 0.9 : 0.55)) : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'exposure_dial':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 2.6));
      for (var i = 0; i < 12; i++) {
        final a = i * math.pi / 6;
        c.drawLine(Offset(cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a)), Offset(cx + r * 1.02 * math.cos(a), cy + r * 1.02 * math.sin(a)), strokeP(p.fgMuted, 1.4));
      }
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.0));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'focus_peaking':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 1.6));
      final offset = r * 0.24 * (1.0 - f);
      c.drawArc(Rect.fromCircle(center: Offset(cx - offset, cy), radius: r * 0.58), math.pi, math.pi, false, strokeP(pct != null ? col : p.track, 2.2));
      c.drawArc(Rect.fromCircle(center: Offset(cx + offset, cy), radius: r * 0.58), 0, math.pi, false, strokeP(pct != null ? col : p.track, 2.2));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'light_meter_lux':
      c.drawCircle(Offset(cx, cy - r * 0.42), r * 0.40, pct != null ? cp : tp);
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.36), radius: r * 0.78), d2r(200), d2r(140), false, strokeP(p.track, 3.0));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.36), radius: r * 0.78), d2r(200), d2r(140 * f), false, strokeP(col, 3.2));
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.52), vf * 0.86, valFg);
      return true;
    case 'bokeh_cluster':
      const specs = [(-0.34, -0.26, 0.44), (0.34, -0.18, 0.38), (0.0, 0.28, 0.46), (-0.36, 0.24, 0.30), (0.36, 0.28, 0.32)];
      final lit = pct == null ? 0 : (f * specs.length).ceil();
      for (var i = 0; i < specs.length; i++) {
        final (dx, dy, rad) = specs[i];
        c.drawCircle(Offset(cx + r * dx, cy + r * dy), r * rad, Paint()..color = pct != null && i < lit ? col.withValues(alpha: 0.42) : p.track.withValues(alpha: 0.5));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'mirror_corner':
      c.drawLine(Offset(cx - r * 0.65, cy - r * 0.65), Offset(cx + r * 0.65, cy + r * 0.65), strokeP(p.fgMuted, 2.2));
      final ray = [Offset(cx - r * 0.88, cy + r * 0.05), Offset(cx, cy + r * 0.05), Offset(cx, cy - r * 0.88)];
      c.drawPath(polyPath(ray, close: false), strokeP(p.track, 1.8));
      if (pct != null && f > 0) c.drawPath(partialPoly(ray, f), strokeP(col, 2.4));
      drawBadgePct(c, Offset(cx + r * 0.24, cy + r * 0.24), pct, vf * 0.84, p);
      return true;

    // --- pcb_circuits side (12) ---
    case 'qfp_ic_pins':
      final s = r * 1.18;
      final rect = Rect.fromCenter(center: Offset(cx, cy), width: s, height: s);
      for (var i = -1; i <= 1; i++) {
        final off = i * s * 0.28;
        c.drawLine(Offset(cx + off, rect.top), Offset(cx + off, rect.top - 4), strokeP(p.fgMuted, 1.4));
        c.drawLine(Offset(cx + off, rect.bottom), Offset(cx + off, rect.bottom + 4), strokeP(p.fgMuted, 1.4));
        c.drawLine(Offset(rect.left, cy + off), Offset(rect.left - 4, cy + off), strokeP(p.fgMuted, 1.4));
        c.drawLine(Offset(rect.right, cy + off), Offset(rect.right + 4, cy + off), strokeP(p.fgMuted, 1.4));
      }
      drawClippedShapeVertical(c, Path()..addRRect(RRect.fromRectAndRadius(rect, const Radius.circular(3))), rect.left, rect.right, rect.top, rect.bottom, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'pcb_via_ring':
      c.drawLine(Offset(cx - r * 0.96, cy), Offset(cx - r * 0.65, cy), strokeP(p.track, 2.0));
      c.drawLine(Offset(cx + r * 0.65, cy), Offset(cx + r * 0.96, cy), strokeP(p.track, 2.0));
      c.drawCircle(Offset(cx, cy), r * 0.72, strokeP(p.track, 4.4));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.72), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 4.6));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.86, valFg);
      return true;
    case 'transistor_sym':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 1.8));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.4));
      c.drawLine(Offset(cx - r * 0.30, cy - r * 0.45), Offset(cx - r * 0.30, cy + r * 0.45), strokeP(p.fgMuted, 2.2));
      c.drawLine(Offset(cx - r * 0.76, cy), Offset(cx - r * 0.30, cy), strokeP(p.fgMuted, 1.6));
      c.drawLine(Offset(cx - r * 0.30, cy - r * 0.22), Offset(cx + r * 0.45, cy - r * 0.62), strokeP(pct != null ? col : p.track, 1.8));
      c.drawLine(Offset(cx - r * 0.30, cy + r * 0.22), Offset(cx + r * 0.45, cy + r * 0.62), strokeP(pct != null ? col : p.track, 1.8));
      drawBadgePct(c, Offset(cx + r * 0.16, cy), pct, vf * 0.84, p);
      return true;
    case 'inductor_toroid':
      c.drawCircle(Offset(cx, cy), r * 0.76, strokeP(p.track, 4.0));
      const n = 10;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / n);
        c.drawLine(Offset(cx + r * 0.56 * math.cos(a), cy + r * 0.56 * math.sin(a)), Offset(cx + r * 0.96 * math.cos(a), cy + r * 0.96 * math.sin(a)), strokeP(pct != null && i < lit ? col : p.fgMuted, 2.0));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.86, valFg);
      return true;
    case 'dip_switch_4':
      final box = Rect.fromCenter(center: Offset(cx, cy), width: r * 1.75, height: r * 1.38);
      drawRRectStroke(c, box.left, box.top, box.width, box.height, 3.0, strokeP(p.fgMuted, 1.3));
      const n = 4;
      final sw = (box.width - 10) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = box.left + 5 + i * sw + 1;
        final on = pct != null && i < lit;
        drawRRectFill(c, x, box.top + 3, sw - 2, box.height - 6, 1.2, tp);
        drawRRectFill(c, x, on ? box.top + 3 : cy, sw - 2, (box.height - 6) / 2, 1.2, on ? cp : (Paint()..color = p.fgMuted));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.52), pct, vf * 0.82, p);
      return true;
    case 'crystal_osc_can':
      final can = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy - r * 0.08), width: r * 1.65, height: r * 1.05), Radius.circular(r * 0.52));
      drawClippedShapeHorizontal(c, Path()..addRRect(can), cx - r * 0.82, cy - r * 0.60, r * 1.65, r * 1.05, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx - r * 0.36, cy + r * 0.45), Offset(cx - r * 0.36, cy + r * 0.88), strokeP(p.fgMuted, 1.8));
      c.drawLine(Offset(cx + r * 0.36, cy + r * 0.45), Offset(cx + r * 0.36, cy + r * 0.88), strokeP(p.fgMuted, 1.8));
      drawBadgePct(c, Offset(cx, cy - r * 0.08), pct, vf * 0.86, p);
      return true;
    case 'logic_gate_and':
      final gate = Path()
        ..moveTo(cx - r * 0.78, cy - r * 0.66)
        ..lineTo(cx, cy - r * 0.66)
        ..arcToPoint(Offset(cx, cy + r * 0.66), radius: Radius.circular(r * 0.66))
        ..lineTo(cx - r * 0.78, cy + r * 0.66)
        ..close();
      drawClippedShapeHorizontal(c, gate, cx - r * 0.78, cy - r * 0.66, r * 1.44, r * 1.32, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx - r * 0.06, cy), pct, vf * 0.86, p);
      return true;
    case 'opamp_triangle':
      final tri = polyPath([Offset(cx - r * 0.76, cy - r * 0.76), Offset(cx + r * 0.86, cy), Offset(cx - r * 0.76, cy + r * 0.76)]);
      drawClippedShapeHorizontal(c, tri, cx - r * 0.76, cy - r * 0.76, r * 1.62, r * 1.52, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx - r * 0.16, cy), pct, vf * 0.84, p);
      return true;
    case 'bga_ball_grid':
      final cell = (r * 1.64) / 4;
      final ox = cx - cell * 2;
      final oy = cy - cell * 2;
      final lit = pct == null ? 0 : (f * 16).round();
      for (var i = 0; i < 16; i++) {
        c.drawCircle(Offset(ox + (i % 4 + 0.5) * cell, oy + (i ~/ 4 + 0.5) * cell), cell * 0.32, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.84, p);
      return true;
    case 'potentiometer_trim':
      final s = r * 1.58;
      drawRRectStroke(c, cx - s / 2, cy - s / 2, s, s, 3.0, strokeP(p.track, 1.8));
      c.drawCircle(Offset(cx, cy), r * 0.58, strokeP(pct != null ? col : p.track, 2.2));
      final a = d2r(135 + 270 * f);
      c.drawLine(Offset(cx - r * 0.42 * math.cos(a), cy - r * 0.42 * math.sin(a)), Offset(cx + r * 0.42 * math.cos(a), cy + r * 0.42 * math.sin(a)), strokeP(pct != null ? col : p.fgMuted, 2.0));
      drawBadgePct(c, Offset(cx, cy + r * 0.46), pct, vf * 0.82, p);
      return true;
    case 'heatsink_radial':
      const n = 12;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / n);
        c.drawLine(Offset(cx + r * 0.42 * math.cos(a), cy + r * 0.42 * math.sin(a)), Offset(cx + r * 0.96 * math.cos(a), cy + r * 0.96 * math.sin(a)), strokeP(pct != null && i < lit ? col : p.track, 2.2));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.86, valFg);
      return true;
    case 'diode_led_sym':
      final tri = polyPath([Offset(cx - r * 0.62, cy - r * 0.55), Offset(cx + r * 0.34, cy), Offset(cx - r * 0.62, cy + r * 0.55)]);
      drawClippedShapeHorizontal(c, tri, cx - r * 0.62, cy - r * 0.55, r * 0.96, r * 1.10, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx + r * 0.38, cy - r * 0.55), Offset(cx + r * 0.38, cy + r * 0.55), strokeP(pct != null ? col : p.fgMuted, 2.2));
      if (pct != null && f > 0.25) {
        c.drawLine(Offset(cx + r * 0.42, cy - r * 0.62), Offset(cx + r * 0.82, cy - r * 0.92), strokeP(col, 1.5));
        c.drawLine(Offset(cx + r * 0.55, cy - r * 0.35), Offset(cx + r * 0.92, cy - r * 0.65), strokeP(col, 1.5));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.48), pct, vf * 0.84, p);
      return true;

    // --- culinary side (12) ---
    case 'espresso_pressure':
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), d2r(135), d2r(270), false, strokeP(p.track, 3.2));
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), d2r(255), d2r(65), false, strokeP(p.ok.withValues(alpha: 0.45), 3.6));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), d2r(135), d2r(270 * f), false, strokeP(col, 3.4));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'oven_temp_dial':
      c.drawCircle(Offset(cx, cy), r * 0.72, Paint()..color = p.bgControl);
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 2.0));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(140), d2r(260 * f), false, strokeP(col, 2.8));
        final a = d2r(140 + 260 * f);
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.66 * math.cos(a), cy + r * 0.66 * math.sin(a)), strokeP(col, 2.2));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.45), pct, vf * 0.84, p);
      return true;
    case 'kitchen_timer':
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.track, 1.8));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.86), -math.pi / 2, math.pi * 2 * f, true, Paint()..color = col.withValues(alpha: 0.68));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'coffee_cup_fill':
      final cup = RRect.fromRectAndCorners(Rect.fromCenter(center: Offset(cx - r * 0.10, cy + r * 0.08), width: r * 1.18, height: r * 1.32), bottomLeft: Radius.circular(r * 0.36), bottomRight: Radius.circular(r * 0.36), topLeft: const Radius.circular(2), topRight: const Radius.circular(2));
      drawClippedShapeVertical(c, Path()..addRRect(cup), cx - r, cx + r, cy - r * 0.58, cy + r * 0.74, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawArc(Rect.fromCenter(center: Offset(cx + r * 0.52, cy + r * 0.04), width: r * 0.55, height: r * 0.66), -math.pi / 2, math.pi, false, strokeP(p.fgMuted, 2.0));
      drawBadgePct(c, Offset(cx - r * 0.10, cy + r * 0.12), pct, vf * 0.86, p);
      return true;
    case 'measuring_jug':
      final jug = polyPath([
        Offset(cx - r * 0.76, cy - r * 0.72),
        Offset(cx + r * 0.64, cy - r * 0.72),
        Offset(cx + r * 0.52, cy + r * 0.80),
        Offset(cx - r * 0.52, cy + r * 0.80),
      ]);
      drawClippedShapeVertical(c, jug, cx - r, cx + r, cy - r * 0.72, cy + r * 0.80, pct == null ? 0 : f, col, tp, p.fgMuted);
      for (var i = 1; i <= 3; i++) {
        final y = cy - r * 0.72 + (r * 1.52) * (i / 4);
        c.drawLine(Offset(cx - r * 0.42, y), Offset(cx - r * 0.10, y), strokeP(p.bgCard.withValues(alpha: 0.7), 1.1));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.12), pct, vf * 0.86, p);
      return true;
    case 'pizza_slices_8':
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a0 = -math.pi / 2 + i * (math.pi / 4) + 0.04;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), a0, math.pi / 4 - 0.08, true, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'burner_flame_ring':
      const n = 12;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / n);
        c.drawLine(Offset(cx + r * 0.62 * math.cos(a), cy + r * 0.62 * math.sin(a)), Offset(cx + r * 0.96 * math.cos(a), cy + r * 0.96 * math.sin(a)), strokeP(pct != null && i < lit ? col : p.track, 2.6));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'chef_scale_dial':
      c.drawLine(Offset(cx - r * 0.62, cy - r * 0.84), Offset(cx + r * 0.62, cy - r * 0.84), strokeP(p.fgMuted, 2.2));
      c.drawLine(Offset(cx, cy - r * 0.84), Offset(cx, cy - r * 0.58), strokeP(p.fgMuted, 1.8));
      c.drawCircle(Offset(cx, cy + r * 0.14), r * 0.72, strokeP(p.track, 2.6));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.14), radius: r * 0.72), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.8));
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.14), vf * 0.86, valFg);
      return true;
    case 'tea_infuser':
      c.drawLine(Offset(cx, cy - r * 0.96), Offset(cx, cy - r * 0.62), strokeP(p.fgMuted, 1.4));
      final ball = Path()..addOval(Rect.fromCircle(center: Offset(cx, cy + r * 0.10), radius: r * 0.74));
      drawClippedShapeVertical(c, ball, cx - r, cx + r, cy - r * 0.64, cy + r * 0.84, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.10), pct, vf * 0.86, p);
      return true;
    case 'whisk_loops':
      for (final wScale in [0.42, 0.84, 1.24]) {
        c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * wScale, height: r * 1.76), strokeP(pct != null && f > (wScale - 0.3) * 0.7 ? col : p.track, 1.6));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'wine_glass_fill':
      final bowl = Path()
        ..moveTo(cx - r * 0.58, cy - r * 0.84)
        ..lineTo(cx + r * 0.58, cy - r * 0.84)
        ..cubicTo(cx + r * 0.58, cy + r * 0.15, cx + r * 0.25, cy + r * 0.26, cx, cy + r * 0.26)
        ..cubicTo(cx - r * 0.25, cy + r * 0.26, cx - r * 0.58, cy + r * 0.15, cx - r * 0.58, cy - r * 0.84)
        ..close();
      drawClippedShapeVertical(c, bowl, cx - r, cx + r, cy - r * 0.84, cy + r * 0.26, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx, cy + r * 0.26), Offset(cx, cy + r * 0.84), strokeP(p.fgMuted, 1.8));
      c.drawLine(Offset(cx - r * 0.42, cy + r * 0.84), Offset(cx + r * 0.42, cy + r * 0.84), strokeP(p.fgMuted, 2.0));
      drawBadgePct(c, Offset(cx, cy - r * 0.24), pct, vf * 0.86, p);
      return true;
    case 'citrus_wheel':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.fgMuted.withValues(alpha: 0.6), 1.6));
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a0 = -math.pi / 2 + i * (math.pi / 4) + 0.08;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.80), a0, math.pi / 4 - 0.16, true, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
  }
  return false;
}
