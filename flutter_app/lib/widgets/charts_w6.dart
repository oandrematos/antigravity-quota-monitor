import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 6 (60 estilos): hydraulics (20), origami (20), meteorology (20).
bool paintWave6Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    // --- hydraulics rows (8) ---
    case 'pipe_flow_bar':
      drawRRectFill(c, 3, cy - 2.6, w - 6, 5.2, 1.5, tp);
      if (pct != null && f > 0) drawRRectFill(c, 3, cy - 2.6, math.max(2.0, (w - 6) * f), 5.2, 1.5, cp);
      c.drawLine(Offset(3, cy - 4.4), Offset(3, cy + 4.4), strokeP(p.fgMuted, 2.0));
      c.drawLine(Offset(w - 3, cy - 4.4), Offset(w - 3, cy + 4.4), strokeP(p.fgMuted, 2.0));
      return true;
    case 'hydraulic_ram_h':
      final cylW = w * 0.56;
      drawRRectStroke(c, 0, cy - 3.6, cylW, 7.2, 1.8, strokeP(p.fgMuted, 1.3));
      c.drawLine(Offset(cylW, cy), Offset(cylW + (w - cylW - 3) * (pct == null ? 0.2 : f), cy), strokeP(pct != null ? col : p.track, 3.0));
      if (pct != null && f > 0) drawRRectFill(c, 1.4, cy - 2.4, math.max(2.0, (cylW - 2.8) * f), 4.8, 1.0, cp);
      final tipX = cylW + (w - cylW - 3) * (pct == null ? 0.2 : f);
      c.drawCircle(Offset(tipX, cy), 2.5, pct != null ? cp : tp);
      return true;
    case 'venturi_tube_bar':
      final shape = polyPath([
        Offset(0, cy - 4.0),
        Offset(w * 0.38, cy - 4.0),
        Offset(w * 0.50, cy - 1.8),
        Offset(w * 0.62, cy - 4.0),
        Offset(w, cy - 4.0),
        Offset(w, cy + 4.0),
        Offset(w * 0.62, cy + 4.0),
        Offset(w * 0.50, cy + 1.8),
        Offset(w * 0.38, cy + 4.0),
        Offset(0, cy + 4.0),
      ]);
      drawClippedShapeHorizontal(c, shape, 0, cy - 4.2, w, 8.4, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.45));
      return true;
    case 'bellows_bar':
      final path = Path();
      const n = 10;
      for (var i = 0; i <= n; i++) {
        final x = w * (i / n);
        final y = i.isEven ? cy - 3.6 : cy + 3.6;
        if (i == 0) {
          path.moveTo(x, y);
        } else {
          path.lineTo(x, y);
        }
      }
      c.drawPath(path, strokeP(p.track, 1.6));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(path, strokeP(col, 2.3));
        c.restore();
      }
      return true;
    case 'manifold_ports':
      drawRRectStroke(c, 0, cy - 3.4, w, 6.8, 2.0, strokeP(p.track, 1.2));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 7 + (w - 14) * (i / (n - 1));
        c.drawCircle(Offset(x, cy), 2.3, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'conveyor_rollers':
      c.drawLine(Offset(3, cy - 3.0), Offset(w - 3, cy - 3.0), strokeP(p.track, 1.3));
      if (pct != null && f > 0) c.drawLine(Offset(3, cy - 3.0), Offset(3 + (w - 6) * f, cy - 3.0), strokeP(col, 2.0));
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 5 + (w - 10) * (i / (n - 1));
        c.drawCircle(Offset(x, cy + 1.2), 2.4, strokeP(pct != null && i < lit ? col : p.track, 1.4));
      }
      return true;
    case 'pressure_ticks_h':
      drawRRectFill(c, 0, cy - 2.2, w, 4.4, 2.2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 2.2, math.max(2.0, w * f), 4.4, 2.2, cp);
      c.drawRect(Rect.fromLTWH(w * 0.80, cy - 3.8, w * 0.20, 1.4), Paint()..color = p.crit.withValues(alpha: 0.75));
      for (var i = 1; i < 8; i++) {
        c.drawLine(Offset(w * (i / 8), cy + 2.4), Offset(w * (i / 8), cy + 4.4), strokeP(p.fgMuted, 0.9));
      }
      return true;
    case 'cooling_fins_bar':
      const n = 14;
      final step = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * step + step * 0.5;
        c.drawLine(Offset(x, cy - 3.8), Offset(x, cy + 3.8), strokeP(pct != null && i < lit ? col : p.track, 1.8));
      }
      return true;

    // --- origami rows (8) ---
    case 'accordion_fold_bar':
      const n = 7;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * bw;
        final skew = i.isEven ? 2.0 : -2.0;
        final pth = polyPath([
          Offset(x, cy - 3.0 + skew * 0.4),
          Offset(x + bw - 0.8, cy - 3.0 - skew * 0.4),
          Offset(x + bw - 0.8, cy + 3.0 - skew * 0.4),
          Offset(x, cy + 3.0 + skew * 0.4),
        ]);
        final on = pct != null && i < lit;
        c.drawPath(pth, Paint()..color = on ? col.withValues(alpha: i.isEven ? 1.0 : 0.65) : p.track);
      }
      return true;
    case 'paper_plane_bar':
      c.drawLine(Offset(0, cy), Offset(w - 6, cy), strokeP(p.track, 1.3));
      if (pct != null) {
        final ex = 4 + (w - 10) * f;
        c.drawLine(Offset(0, cy), Offset(ex, cy), strokeP(col, 1.8));
        c.drawPath(polyPath([Offset(ex + 6, cy), Offset(ex - 2, cy - 3.6), Offset(ex + 0.5, cy), Offset(ex - 2, cy + 3.6)]), cp);
      }
      return true;
    case 'ribbon_cut_bar':
      final rib = polyPath([
        Offset(0, cy - 3.5),
        Offset(w, cy - 3.5),
        Offset(w - 6, cy),
        Offset(w, cy + 3.5),
        Offset(0, cy + 3.5),
      ]);
      drawClippedShapeHorizontal(c, rib, 0, cy - 3.6, w, 7.2, pct == null ? 0 : f, col, tp, null);
      return true;
    case 'origami_triangles':
      const n = 8;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * bw;
        final tri = i.isEven
            ? polyPath([Offset(x, cy + 3.6), Offset(x + bw / 2, cy - 3.6), Offset(x + bw, cy + 3.6)])
            : polyPath([Offset(x, cy - 3.6), Offset(x + bw, cy - 3.6), Offset(x + bw / 2, cy + 3.6)]);
        c.drawPath(tri, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'kirigami_slits':
      drawRRectFill(c, 0, cy - 3.6, w, 7.2, 1.6, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 3.6, math.max(2.0, w * f), 7.2, 1.6, cp);
      for (var i = 1; i < 8; i++) {
        final x = w * (i / 8);
        c.drawLine(Offset(x, i.isEven ? cy - 3.6 : cy - 1.2), Offset(x, i.isEven ? cy + 1.2 : cy + 3.6), strokeP(p.bgCard, 1.4));
      }
      return true;
    case 'washi_tape_bar':
      final path = Path()..moveTo(2, cy - 3.4)..lineTo(w - 2, cy - 3.4)..lineTo(w, cy - 1.2)..lineTo(w - 2.5, cy + 1.0)..lineTo(w, cy + 3.4)..lineTo(2, cy + 3.4)..lineTo(0, cy + 1.0)..lineTo(2.5, cy - 1.2)..close();
      drawClippedShapeHorizontal(c, path, 0, cy - 3.6, w, 7.2, pct == null ? 0 : f, col, tp, null);
      return true;
    case 'folded_steps_bar':
      const n = 5;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final yOff = (i % 2 == 0) ? -1.4 : 1.4;
        drawRRectFill(c, i * bw + 0.5, cy - 2.2 + yOff, bw - 1.0, 4.4, 1.0, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'stamp_perf_bar':
      drawRRectFill(c, 0, cy - 3.6, w, 7.2, 1.4, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 3.6, math.max(2.0, w * f), 7.2, 1.4, cp);
      for (var i = 1; i < 9; i++) {
        final x = w * (i / 9);
        c.drawCircle(Offset(x, cy - 3.6), 1.3, Paint()..color = p.bgCard);
        c.drawCircle(Offset(x, cy + 3.6), 1.3, Paint()..color = p.bgCard);
      }
      return true;

    // --- meteorology rows (8) ---
    case 'beaufort_bar':
      const n = 10;
      const gap = 1.4;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final bh = 2.6 + (i / (n - 1)) * 5.2;
        drawRRectFill(c, i * (bw + gap), cy - bh / 2, bw, bh, 1.2, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'isobar_waves_bar':
      for (var row = -1; row <= 1; row++) {
        final path = Path();
        for (var i = 0; i <= 18; i++) {
          final t = i / 18;
          final y = cy + row * 2.5 + math.sin(t * math.pi * 2 + row * 0.6) * 1.1;
          if (i == 0) {
            path.moveTo(w * t, y);
          } else {
            path.lineTo(w * t, y);
          }
        }
        c.drawPath(path, strokeP(p.track, 1.0));
        if (pct != null && f > 0) {
          c.save();
          c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
          c.drawPath(path, strokeP(col, 1.4));
          c.restore();
        }
      }
      return true;
    case 'wind_sock_bar':
      final cone = polyPath([Offset(2, cy - 4.0), Offset(w - 2, cy - 1.6), Offset(w - 2, cy + 1.6), Offset(2, cy + 4.0)]);
      drawClippedShapeHorizontal(c, cone, 2, cy - 4.0, w - 4, 8.0, pct == null ? 0 : f, col, tp, null);
      for (final q in [0.28, 0.54, 0.78]) {
        c.drawLine(Offset(w * q, cy - 3.8), Offset(w * q, cy + 3.8), strokeP(p.bgCard, 1.4));
      }
      return true;
    case 'rain_streaks_bar':
      const n = 11;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 4 + (w - 8) * (i / (n - 1));
        c.drawLine(Offset(x + 2, cy - 3.5), Offset(x - 2, cy + 3.5), strokeP(pct != null && i < lit ? col : p.track, 1.7));
      }
      return true;
    case 'thermal_front_bar':
      c.drawLine(Offset(0, cy + 1.0), Offset(w, cy + 1.0), strokeP(p.track, 1.5));
      if (pct != null && f > 0) c.drawLine(Offset(0, cy + 1.0), Offset(w * f, cy + 1.0), strokeP(col, 1.9));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final on = pct != null && i < lit;
        if (i.isEven) {
          c.drawPath(polyPath([Offset(x - 2.6, cy + 1.0), Offset(x, cy - 3.4), Offset(x + 2.6, cy + 1.0)]), on ? cp : tp);
        } else {
          c.drawArc(Rect.fromCircle(center: Offset(x, cy + 1.0), radius: 2.8), math.pi, math.pi, true, on ? cp : tp);
        }
      }
      return true;
    case 'visibility_fog_bar':
      const n = 8;
      final bw = (w - 7) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final on = pct != null && i < lit;
        drawRRectFill(c, i * (bw + 1), cy - 3.4, bw, 6.8, 1.8, Paint()..color = on ? col.withValues(alpha: 0.30 + 0.70 * ((i + 1) / n)) : p.track);
      }
      return true;
    case 'lightning_bar':
      final bolt = Path();
      const segs = 10;
      for (var i = 0; i <= segs; i++) {
        final x = w * (i / segs);
        final y = i == 0 || i == segs ? cy : cy + (i.isEven ? 3.2 : -3.2);
        if (i == 0) {
          bolt.moveTo(x, y);
        } else {
          bolt.lineTo(x, y);
        }
      }
      c.drawPath(bolt, strokeP(p.track, 1.3));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(bolt, strokeP(col, 2.1));
        c.restore();
      }
      return true;
    case 'aqi_blocks_bar':
      const n = 6;
      const gap = 1.8;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        drawRRectFill(c, i * (bw + gap), cy - 2.6, bw, 5.2, 2.0, pct != null && i < lit ? cp : tp);
      }
      if (pct != null) {
        final px = w * f;
        c.drawPath(polyPath([Offset(px, cy - 3.0), Offset(px - 2.5, cy - 5.6), Offset(px + 2.5, cy - 5.6)]), Paint()..color = p.fg);
      }
      return true;
  }
  return false;
}

bool paintWave6Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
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
    // --- hydraulics side (12) ---
    case 'bourdon_gauge':
      c.drawCircle(Offset(cx, cy), r * 0.96, strokeP(p.fgMuted, 1.8));
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.76), d2r(135), d2r(270), false, strokeP(p.track, 2.8));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.76), d2r(135), d2r(270 * f), false, strokeP(col, 3.0));
        final a = d2r(135 + 270 * f);
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.70 * math.cos(a), cy + r * 0.70 * math.sin(a)), strokeP(p.fg, 1.8));
      }
      c.drawCircle(Offset(cx, cy), 2.3, Paint()..color = p.fg);
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.56), vf * 0.84, valFg);
      return true;
    case 'gate_valve_wheel':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 3.4));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.6));
      for (var i = 0; i < 5; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / 5);
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a)), strokeP(pct != null && i < (f * 5).ceil() ? col : p.track, 1.6));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'piston_cylinder':
      final box = Rect.fromCenter(center: Offset(cx, cy + r * 0.14), width: r * 1.05, height: r * 1.45);
      drawRRectStroke(c, box.left, box.top, box.width, box.height, 3.0, strokeP(p.fgMuted, 1.4));
      final headY = box.bottom - box.height * (0.15 + 0.75 * f);
      c.drawLine(Offset(cx, cy - r * 0.92), Offset(cx, headY), strokeP(p.fgMuted, 2.4));
      if (pct != null && f > 0) {
        c.drawRect(Rect.fromLTRB(box.left + 1.5, headY, box.right - 1.5, box.bottom - 1.5), cp);
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.18), pct, vf * 0.86, p);
      return true;
    case 'gear_pump_twin':
      final c1 = Offset(cx - r * 0.34, cy - r * 0.16);
      final c2 = Offset(cx + r * 0.36, cy + r * 0.24);
      c.drawCircle(c1, r * 0.48, strokeP(p.track, 3.2));
      c.drawCircle(c2, r * 0.40, strokeP(p.track, 2.8));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: c1, radius: r * 0.48), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.4));
        c.drawArc(Rect.fromCircle(center: c2, radius: r * 0.40), math.pi / 2, -math.pi * 2 * f, false, strokeP(col.withValues(alpha: 0.75), 3.0));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'pressure_vessel':
      final tank = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.15, height: r * 1.82), Radius.circular(r * 0.55));
      drawClippedShapeVertical(c, Path()..addRRect(tank), cx - r, cx + r, cy - r * 0.91, cy + r * 0.91, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx - r * 0.55, cy - r * 0.32), Offset(cx + r * 0.55, cy - r * 0.32), strokeP(p.bgCard.withValues(alpha: 0.55), 1.0));
      c.drawLine(Offset(cx - r * 0.55, cy + r * 0.32), Offset(cx + r * 0.55, cy + r * 0.32), strokeP(p.bgCard.withValues(alpha: 0.55), 1.0));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'impeller_blades':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.5));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi / 3);
        final on = pct != null && i < lit;
        final blade = Path()
          ..moveTo(cx, cy)
          ..quadraticBezierTo(cx + r * 0.55 * math.cos(a + 0.55), cy + r * 0.55 * math.sin(a + 0.55), cx + r * 0.86 * math.cos(a), cy + r * 0.86 * math.sin(a));
        c.drawPath(blade, strokeP(on ? col : p.track, 2.5));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'oil_sight_dome':
      final circle = Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88));
      drawClippedShapeVertical(c, circle, cx - r, cx + r, cy - r * 0.88, cy + r * 0.88, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawCircle(Offset(cx, cy), r * 0.62, strokeP(p.bgCard.withValues(alpha: 0.45), 1.0));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'flywheel_spokes':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 4.4));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 4.6));
      c.drawCircle(Offset(cx, cy), r * 0.55, strokeP(p.fgMuted.withValues(alpha: 0.5), 1.0));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'steam_boiler_dial':
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.25), radius: r * 0.92), math.pi, math.pi, false, strokeP(p.track, 3.6));
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.25), radius: r * 0.92), d2r(320), d2r(40), false, strokeP(p.crit.withValues(alpha: 0.6), 3.6));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.25), radius: r * 0.92), math.pi, math.pi * f, false, strokeP(col, 3.8));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.16), vf * 0.94, valFg);
      return true;
    case 'check_valve_ball':
      final seat = polyPath([Offset(cx - r * 0.72, cy + r * 0.72), Offset(cx - r * 0.26, cy + r * 0.18), Offset(cx + r * 0.26, cy + r * 0.18), Offset(cx + r * 0.72, cy + r * 0.72)]);
      c.drawPath(seat, strokeP(p.fgMuted, 2.0));
      final ballY = cy + r * 0.16 - r * 0.72 * f;
      c.drawCircle(Offset(cx, ballY), r * 0.34, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.48), pct, vf * 0.86, p);
      return true;
    case 'silo_hopper':
      final silo = polyPath([
        Offset(cx - r * 0.68, cy - r * 0.82),
        Offset(cx + r * 0.68, cy - r * 0.82),
        Offset(cx + r * 0.68, cy + r * 0.15),
        Offset(cx + r * 0.18, cy + r * 0.86),
        Offset(cx - r * 0.18, cy + r * 0.86),
        Offset(cx - r * 0.68, cy + r * 0.15),
      ]);
      drawClippedShapeVertical(c, silo, cx - r, cx + r, cy - r * 0.82, cy + r * 0.86, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy - r * 0.12), pct, vf * 0.88, p);
      return true;
    case 'pipe_flange_ring':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 5.2));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 5.2));
      for (var i = 0; i < 8; i++) {
        final a = i * math.pi / 4;
        c.drawCircle(Offset(cx + r * 0.90 * math.cos(a), cy + r * 0.90 * math.sin(a)), 1.5, Paint()..color = p.bgCard);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;

    // --- origami side (12) ---
    case 'origami_crane':
      final crane = polyPath([
        Offset(cx - r * 0.92, cy - r * 0.18),
        Offset(cx - r * 0.12, cy - r * 0.28),
        Offset(cx + r * 0.42, cy - r * 0.86),
        Offset(cx + r * 0.24, cy + r * 0.08),
        Offset(cx + r * 0.92, cy + r * 0.25),
        Offset(cx + r * 0.08, cy + r * 0.72),
        Offset(cx - r * 0.56, cy + r * 0.35),
      ]);
      drawClippedShapeVertical(c, crane, cx - r, cx + r, cy - r * 0.86, cy + r * 0.72, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.14), pct, vf * 0.86, p);
      return true;
    case 'paper_pinwheel':
      final lit = pct == null ? 0 : (f * 4).ceil();
      for (var i = 0; i < 4; i++) {
        c.save();
        c.translate(cx, cy);
        c.rotate(i * math.pi / 2);
        final blade = polyPath([Offset.zero, Offset(r * 0.88, -r * 0.22), Offset(r * 0.45, -r * 0.88)]);
        c.drawPath(blade, pct != null && i < lit ? cp : tp);
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'folded_envelope':
      final env = Path()..addRect(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.72, height: r * 1.28));
      drawClippedShapeVertical(c, env, cx - r, cx + r, cy - r * 0.64, cy + r * 0.64, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx - r * 0.86, cy - r * 0.64), Offset(cx, cy + r * 0.08), strokeP(p.bgCard, 1.3));
      c.drawLine(Offset(cx + r * 0.86, cy - r * 0.64), Offset(cx, cy + r * 0.08), strokeP(p.bgCard, 1.3));
      drawBadgePct(c, Offset(cx, cy + r * 0.18), pct, vf * 0.86, p);
      return true;
    case 'shuriken_fold':
      final pts = <Offset>[];
      for (var i = 0; i < 8; i++) {
        final a = -math.pi / 2 + i * math.pi / 4 + (i.isOdd ? 0.22 : 0.0);
        final rad = i.isEven ? r * 0.96 : r * 0.36;
        pts.add(Offset(cx + rad * math.cos(a), cy + rad * math.sin(a)));
      }
      drawClippedShapeVertical(c, polyPath(pts), cx - r, cx + r, cy - r, cy + r, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'paper_boat':
      final boat = polyPath([
        Offset(cx, cy - r * 0.80),
        Offset(cx + r * 0.36, cy + r * 0.10),
        Offset(cx + r * 0.94, cy + r * 0.10),
        Offset(cx + r * 0.62, cy + r * 0.72),
        Offset(cx - r * 0.62, cy + r * 0.72),
        Offset(cx - r * 0.94, cy + r * 0.10),
        Offset(cx - r * 0.36, cy + r * 0.10),
      ]);
      drawClippedShapeVertical(c, boat, cx - r, cx + r, cy - r * 0.80, cy + r * 0.72, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.26), pct, vf * 0.86, p);
      return true;
    case 'kabuto_helmet':
      final helm = polyPath([
        Offset(cx - r * 0.86, cy - r * 0.78),
        Offset(cx - r * 0.22, cy - r * 0.28),
        Offset(cx, cy - r * 0.72),
        Offset(cx + r * 0.22, cy - r * 0.28),
        Offset(cx + r * 0.86, cy - r * 0.78),
        Offset(cx + r * 0.84, cy + r * 0.65),
        Offset(cx - r * 0.84, cy + r * 0.65),
      ]);
      drawClippedShapeVertical(c, helm, cx - r, cx + r, cy - r * 0.78, cy + r * 0.65, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.18), pct, vf * 0.86, p);
      return true;
    case 'fortune_teller':
      final s = r * 0.84;
      final quads = [
        polyPath([Offset(cx, cy), Offset(cx - s, cy - s), Offset(cx, cy - s)]),
        polyPath([Offset(cx, cy), Offset(cx + s, cy - s), Offset(cx + s, cy)]),
        polyPath([Offset(cx, cy), Offset(cx + s, cy + s), Offset(cx, cy + s)]),
        polyPath([Offset(cx, cy), Offset(cx - s, cy + s), Offset(cx - s, cy)]),
      ];
      c.drawRect(Rect.fromCenter(center: Offset(cx, cy), width: s * 2, height: s * 2), strokeP(p.track, 1.3));
      final lit = pct == null ? 0 : (f * 4).ceil();
      for (var i = 0; i < 4; i++) {
        c.drawPath(quads[i], pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'prism_octahedron':
      final oct = polyPath([Offset(cx, cy - r * 0.92), Offset(cx + r * 0.78, cy), Offset(cx, cy + r * 0.92), Offset(cx - r * 0.78, cy)]);
      drawClippedShapeVertical(c, oct, cx - r, cx + r, cy - r * 0.92, cy + r * 0.92, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx, cy - r * 0.92), Offset(cx, cy + r * 0.92), strokeP(p.bgCard.withValues(alpha: 0.55), 1.1));
      c.drawLine(Offset(cx - r * 0.78, cy), Offset(cx + r * 0.78, cy), strokeP(p.bgCard.withValues(alpha: 0.55), 1.1));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'fan_pleated':
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      final base = Offset(cx, cy + r * 0.58);
      for (var i = 0; i < n; i++) {
        final a0 = math.pi + i * (math.pi / n);
        final a1 = a0 + (math.pi / n) - 0.04;
        final wedge = Path()
          ..moveTo(base.dx, base.dy)
          ..lineTo(base.dx + r * 0.98 * math.cos(a0), base.dy + r * 0.98 * math.sin(a0))
          ..lineTo(base.dx + r * 0.98 * math.cos(a1), base.dy + r * 0.98 * math.sin(a1))
          ..close();
        c.drawPath(wedge, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.24), pct, vf * 0.86, p);
      return true;
    case 'bookmark_corner':
      final corner = polyPath([Offset(cx - r * 0.82, cy - r * 0.82), Offset(cx + r * 0.82, cy - r * 0.82), Offset(cx + r * 0.82, cy + r * 0.82)]);
      drawClippedShapeVertical(c, corner, cx - r, cx + r, cy - r * 0.82, cy + r * 0.82, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx + r * 0.16, cy - r * 0.16), pct, vf * 0.86, p);
      return true;
    case 'paper_lantern':
      final lant = Path()..addOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.56, height: r * 1.66));
      drawClippedShapeVertical(c, lant, cx - r, cx + r, cy - r * 0.83, cy + r * 0.83, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 0.78, height: r * 1.66), strokeP(p.bgCard.withValues(alpha: 0.5), 1.0));
      drawRRectFill(c, cx - r * 0.34, cy - r * 0.96, r * 0.68, r * 0.18, 1.5, Paint()..color = p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'tessellation_hex':
      final h1 = hexPath(Offset(cx, cy), r * 0.92);
      drawClippedShapeVertical(c, h1, cx - r, cx + r, cy - r, cy + r, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawPath(hexPath(Offset(cx, cy), r * 0.52), strokeP(p.bgCard.withValues(alpha: 0.6), 1.2));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;

    // --- meteorology side (12) ---
    case 'anemometer_cups':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 1.4));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.2));
      for (var i = 0; i < 3; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / 3) + f * 1.8;
        final tip = Offset(cx + r * 0.64 * math.cos(a), cy + r * 0.64 * math.sin(a));
        c.drawLine(Offset(cx, cy), tip, strokeP(pct != null ? col : p.track, 1.5));
        c.drawCircle(tip, 3.2, pct != null ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'barometer_dial':
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), d2r(150), d2r(240), false, strokeP(p.track, 3.4));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), d2r(150), d2r(240 * f), false, strokeP(col, 3.6));
        final a = d2r(150 + 240 * f);
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)), strokeP(p.fg, 1.7));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.50), vf * 0.86, valFg);
      return true;
    case 'rain_gauge_v':
      final tube = polyPath([
        Offset(cx - r * 0.65, cy - r * 0.85),
        Offset(cx + r * 0.65, cy - r * 0.85),
        Offset(cx + r * 0.34, cy - r * 0.40),
        Offset(cx + r * 0.34, cy + r * 0.85),
        Offset(cx - r * 0.34, cy + r * 0.85),
        Offset(cx - r * 0.34, cy - r * 0.40),
      ]);
      drawClippedShapeVertical(c, tube, cx - r, cx + r, cy - r * 0.85, cy + r * 0.85, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.16), pct, vf * 0.86, p);
      return true;
    case 'cyclone_eye':
      c.drawCircle(Offset(cx, cy), r * 0.44, strokeP(pct != null ? col : p.track, 2.2));
      for (var s = 0; s < 2; s++) {
        final a0 = s * math.pi;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.84), a0, math.pi * (0.25 + 0.65 * f), false, strokeP(pct != null ? col : p.track, 2.8));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.84, valFg);
      return true;
    case 'hygrometer_drop':
      final drop = Path()
        ..moveTo(cx, cy - r * 0.84)
        ..cubicTo(cx + r * 0.72, cy + r * 0.05, cx + r * 0.64, cy + r * 0.82, cx, cy + r * 0.82)
        ..cubicTo(cx - r * 0.64, cy + r * 0.82, cx - r * 0.72, cy + r * 0.05, cx, cy - r * 0.84)
        ..close();
      drawClippedShapeVertical(c, drop, cx - r, cx + r, cy - r * 0.84, cy + r * 0.82, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.98), -math.pi / 2, math.pi * 2 * f, false, strokeP(pct != null ? col : p.track, 1.5));
      drawBadgePct(c, Offset(cx, cy + r * 0.22), pct, vf * 0.86, p);
      return true;
    case 'uv_index_arc':
      const n = 5;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a0 = d2r(180 + i * 36 + 3);
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.28), radius: r * 0.90), a0, d2r(30), false, strokeP(pct != null && i < lit ? col : p.track, 4.4, cap: StrokeCap.butt));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.16), vf * 0.94, valFg);
      return true;
    case 'wind_vane_rose':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 1.5));
      final a = -math.pi / 2 + math.pi * 2 * f;
      final tip = Offset(cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a));
      final tail = Offset(cx - r * 0.72 * math.cos(a), cy - r * 0.72 * math.sin(a));
      c.drawLine(tail, tip, strokeP(pct != null ? col : p.track, 2.2));
      c.drawCircle(tip, 2.5, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'cloud_density':
      final cloud = Path()
        ..addOval(Rect.fromCircle(center: Offset(cx - r * 0.42, cy + r * 0.12), radius: r * 0.42))
        ..addOval(Rect.fromCircle(center: Offset(cx + r * 0.42, cy + r * 0.16), radius: r * 0.38))
        ..addOval(Rect.fromCircle(center: Offset(cx, cy - r * 0.12), radius: r * 0.50))
        ..addRect(Rect.fromLTRB(cx - r * 0.44, cy + r * 0.10, cx + r * 0.44, cy + r * 0.54));
      drawClippedShapeVertical(c, cloud, cx - r, cx + r, cy - r * 0.62, cy + r * 0.54, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.12), pct, vf * 0.86, p);
      return true;
    case 'snowflake_crystal':
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi / 3);
        final on = pct != null && i < lit;
        final sc = on ? col : p.track;
        final tip = Offset(cx + r * 0.90 * math.cos(a), cy + r * 0.90 * math.sin(a));
        c.drawLine(Offset(cx, cy), tip, strokeP(sc, 1.8));
        final mid = Offset(cx + r * 0.58 * math.cos(a), cy + r * 0.58 * math.sin(a));
        c.drawLine(mid, Offset(mid.dx + r * 0.24 * math.cos(a + 0.7), mid.dy + r * 0.24 * math.sin(a + 0.7)), strokeP(sc, 1.2));
        c.drawLine(mid, Offset(mid.dx + r * 0.24 * math.cos(a - 0.7), mid.dy + r * 0.24 * math.sin(a - 0.7)), strokeP(sc, 1.2));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'storm_cell_radar':
      c.drawRect(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.75, height: r * 1.75), strokeP(p.track, 1.1));
      final rad = r * (0.24 + 0.58 * f);
      if (pct != null && f > 0) {
        c.drawCircle(Offset(cx, cy), rad, Paint()..color = col.withValues(alpha: 0.25));
        c.drawCircle(Offset(cx, cy), rad * 0.65, Paint()..color = col.withValues(alpha: 0.52));
        c.drawCircle(Offset(cx, cy), rad * 0.34, cp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'sun_elevation_h':
      final baseY = cy + r * 0.45;
      c.drawLine(Offset(cx - r * 0.92, baseY), Offset(cx + r * 0.92, baseY), strokeP(p.track, 1.4));
      c.drawArc(Rect.fromCircle(center: Offset(cx, baseY), radius: r * 0.82), math.pi, math.pi, false, strokeP(p.track, 1.5));
      if (pct != null) {
        final a = math.pi + math.pi * f;
        c.drawArc(Rect.fromCircle(center: Offset(cx, baseY), radius: r * 0.82), math.pi, math.pi * f, false, strokeP(col, 2.2));
        c.drawCircle(Offset(cx + r * 0.82 * math.cos(a), baseY + r * 0.82 * math.sin(a)), 3.2, cp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.12), vf * 0.90, valFg);
      return true;
    case 'dew_point_ring':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 2.4));
      c.drawCircle(Offset(cx, cy), r * 0.68, strokeP(p.track, 2.0));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.6));
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.68), -math.pi / 2, math.pi * 2 * (f * 0.78), false, strokeP(col.withValues(alpha: 0.55), 2.2));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
  }
  return false;
}
