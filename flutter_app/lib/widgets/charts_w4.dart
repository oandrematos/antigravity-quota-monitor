import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 4 (60 estilos): nautical (20), astronomy (20), alchemy (20).
bool paintWave4Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    // --- nautical rows (8) ---
    case 'anchor_chain_bar':
      const n = 7;
      final step = (w - 6) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 3 + i * step + step * 0.5;
        final rx = step * 0.44;
        final ry = i.isEven ? 3.2 : 2.1;
        c.drawRRect(
          RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(x, cy), width: rx * 2, height: ry * 2), Radius.circular(ry)),
          strokeP(pct != null && i < lit ? col : p.track, i.isEven ? 1.7 : 1.3),
        );
      }
      return true;
    case 'knot_speed_bar':
      c.drawLine(Offset(2, cy + 2.5), Offset(w - 2, cy + 2.5), strokeP(p.track, 1.4));
      if (pct != null && f > 0) c.drawLine(Offset(2, cy + 2.5), Offset(2 + (w - 4) * f, cy + 2.5), strokeP(col, 1.8));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 4 + (w - 10) * (i / (n - 1));
        final on = pct != null && i < lit;
        c.drawLine(Offset(x, cy + 2.5), Offset(x, cy - 3.6), strokeP(on ? col : p.track, 1.1));
        c.drawPath(polyPath([Offset(x, cy - 3.6), Offset(x + 5.2, cy - 1.9), Offset(x, cy - 0.2)]), Paint()..color = on ? col : p.track);
      }
      return true;
    case 'tide_gauge_h':
      final base = Path();
      final fill = Path();
      const segs = 28;
      for (var i = 0; i <= segs; i++) {
        final t = i / segs;
        final x = w * t;
        final y = cy + math.sin(t * math.pi * 4) * 3.0;
        if (i == 0) {
          base.moveTo(x, y);
          fill.moveTo(x, y);
        } else {
          base.lineTo(x, y);
          if (t <= f) fill.lineTo(x, y);
        }
      }
      c.drawPath(base, strokeP(p.track, 1.4));
      if (pct != null && f > 0) {
        c.drawPath(fill, strokeP(col, 2.2));
        final ex = w * f;
        final ey = cy + math.sin(f * math.pi * 4) * 3.0;
        c.drawCircle(Offset(ex, ey), 2.4, cp);
      }
      return true;
    case 'sail_pennant_bar':
      final shape = polyPath([Offset(0, cy - 4.5), Offset(w, cy), Offset(0, cy + 4.5)]);
      drawClippedShapeHorizontal(c, shape, 0, cy - 4.5, w, 9.0, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.4));
      return true;
    case 'hull_draft_bar':
      final hull = polyPath([Offset(0, cy - 3.2), Offset(w - 6, cy - 3.2), Offset(w, cy + 3.2), Offset(6, cy + 3.2)]);
      drawClippedShapeHorizontal(c, hull, 0, cy - 3.2, w, 6.4, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.45));
      for (var i = 1; i < 6; i++) {
        final x = w * (i / 6);
        c.drawLine(Offset(x, cy - 3.2), Offset(x, cy + 0.5), strokeP(p.bgCard, 1.0));
      }
      return true;
    case 'morse_lamp_bar':
      const pattern = [1.0, 2.6, 1.0, 1.0, 2.6, 1.0, 2.6, 1.0];
      final totalUnits = pattern.fold<double>(0, (a, b) => a + b) + (pattern.length - 1) * 0.9;
      final unit = (w - 4) / totalUnits;
      var x = 2.0;
      final lit = pct == null ? 0 : (f * pattern.length).round();
      for (var i = 0; i < pattern.length; i++) {
        final bw = pattern[i] * unit;
        drawRRectFill(c, x, cy - 2.2, bw, 4.4, 2.2, pct != null && i < lit ? cp : tp);
        x += bw + unit * 0.9;
      }
      return true;
    case 'oar_strokes_bar':
      const n = 9;
      final step = (w - 6) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 3 + i * step;
        final on = pct != null && i < lit;
        c.drawLine(Offset(x + 2, cy - 3.5), Offset(x + step * 0.7, cy + 3.5), strokeP(on ? col : p.track, 2.0));
      }
      return true;
    case 'wake_foam_bar':
      c.drawLine(Offset(2, cy), Offset(w - 2, cy - 4.0), strokeP(p.track, 1.2));
      c.drawLine(Offset(2, cy), Offset(w - 2, cy + 4.0), strokeP(p.track, 1.2));
      if (pct != null && f > 0) {
        final ex = 2 + (w - 4) * f;
        c.drawLine(Offset(2, cy), Offset(ex, cy - 4.0 * f), strokeP(col, 1.8));
        c.drawLine(Offset(2, cy), Offset(ex, cy + 4.0 * f), strokeP(col, 1.8));
        for (var i = 1; i <= 4; i++) {
          final t = f * (i / 4);
          c.drawCircle(Offset(2 + (w - 4) * t, cy), 1.3, cp);
        }
      }
      return true;

    // --- astronomy rows (8) ---
    case 'redshift_bar':
      drawRRectFill(c, 0, cy - 3.6, w, 7.2, 2.0, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 3.6, math.max(2.0, w * f), 7.2, 2.0, cp);
      for (final pos in [0.14, 0.27, 0.31, 0.52, 0.68, 0.81, 0.85]) {
        c.drawLine(Offset(w * pos, cy - 3.8), Offset(w * pos, cy + 3.8), strokeP(p.bgCard, 1.2));
      }
      return true;
    case 'star_magnitude_bar':
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final rad = 3.8 - i * 0.32;
        final on = pct != null && i < lit;
        c.drawCircle(Offset(x, cy), rad, on ? cp : tp);
        if (on) {
          c.drawLine(Offset(x - rad - 1.5, cy), Offset(x + rad + 1.5, cy), strokeP(col, 0.9));
          c.drawLine(Offset(x, cy - rad - 1.5), Offset(x, cy + rad + 1.5), strokeP(col, 0.9));
        }
      }
      return true;
    case 'meteor_shower_bar':
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final on = pct != null && i < lit;
        c.drawLine(Offset(x - 4.5, cy - 3.4), Offset(x + 2.5, cy + 2.8), strokeP(on ? col : p.track, 1.5));
        c.drawCircle(Offset(x + 2.5, cy + 2.8), 1.5, on ? cp : tp);
      }
      return true;
    case 'parallax_scale':
      c.drawLine(Offset(2, cy + 3.2), Offset(w - 2, cy + 3.2), strokeP(p.track, 1.2));
      final apexX = 4 + (w - 8) * (pct == null ? 0.5 : f);
      c.drawLine(Offset(4, cy + 3.2), Offset(apexX, cy - 3.6), strokeP(pct != null ? col : p.track, 1.4));
      c.drawLine(Offset(w - 4, cy + 3.2), Offset(apexX, cy - 3.6), strokeP(pct != null ? col.withValues(alpha: 0.55) : p.track, 1.2));
      c.drawCircle(Offset(apexX, cy - 3.6), 2.1, pct != null ? cp : tp);
      return true;
    case 'ephemeris_strip':
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final on = pct != null && i < lit;
        c.drawCircle(Offset(x, cy), 3.4, strokeP(on ? col : p.track, 1.1));
        if (on) {
          c.drawArc(Rect.fromCircle(center: Offset(x, cy), radius: 3.0), -math.pi / 2, math.pi * ((i + 1) / n * 2).clamp(0.4, 2.0), true, cp);
        }
      }
      return true;
    case 'radio_dish_array':
      const n = 5;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 7 + (w - 14) * (i / (n - 1));
        final on = pct != null && i < lit;
        final sc = on ? col : p.track;
        c.drawArc(Rect.fromCenter(center: Offset(x, cy - 0.5), width: 8, height: 6), d2r(20), d2r(140), false, strokeP(sc, 1.6));
        c.drawLine(Offset(x, cy + 2.5), Offset(x, cy + 4.4), strokeP(sc, 1.3));
        c.drawCircle(Offset(x, cy - 2.0), 1.0, Paint()..color = sc);
      }
      return true;
    case 'light_curve_bar':
      final path = Path()
        ..moveTo(0, cy - 2.5)
        ..lineTo(w * 0.35, cy - 2.5)
        ..lineTo(w * 0.43, cy + 3.2)
        ..lineTo(w * 0.57, cy + 3.2)
        ..lineTo(w * 0.65, cy - 2.5)
        ..lineTo(w, cy - 2.5);
      c.drawPath(path, strokeP(p.track, 1.4));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(path, strokeP(col, 2.2));
        c.restore();
      }
      return true;
    case 'horizon_azimuth':
      c.drawLine(Offset(0, cy + 2.0), Offset(w, cy + 2.0), strokeP(p.track, 1.2));
      for (var i = 0; i <= 8; i++) {
        final x = w * (i / 8);
        c.drawLine(Offset(x, cy + 2.0), Offset(x, cy - (i.isEven ? 2.8 : 1.0)), strokeP(p.track, 1.1));
      }
      if (pct != null) {
        final px = w * f;
        c.drawPath(polyPath([Offset(px, cy - 4.2), Offset(px - 3.0, cy + 1.2), Offset(px + 3.0, cy + 1.2)]), cp);
      }
      return true;

    // --- alchemy rows (8) ---
    case 'ph_litmus_bar':
      const n = 10;
      const gap = 1.4;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final on = pct != null && i < lit;
        final tone = i < 3 ? p.crit : (i < 7 ? p.warn : p.ok);
        drawRRectFill(c, i * (bw + gap), cy - 3.4, bw, 6.8, 1.2, Paint()..color = on ? tone : p.track);
      }
      return true;
    case 'titration_burette':
      final tubeW = w - 10;
      drawRRectStroke(c, 0, cy - 2.8, tubeW, 5.6, 1.6, strokeP(p.track, 1.2));
      if (pct != null && f > 0) drawRRectFill(c, 1, cy - 2.0, math.max(2.0, (tubeW - 2) * f), 4.0, 1.0, cp);
      c.drawLine(Offset(tubeW, cy), Offset(w - 2, cy), strokeP(p.fgMuted, 1.4));
      c.drawLine(Offset(tubeW + 3, cy - 3.2), Offset(tubeW + 3, cy + 3.2), strokeP(col, 1.6));
      return true;
    case 'chromatogram_bar':
      drawRRectFill(c, 0, cy - 3.4, w, 6.8, 1.8, tp);
      if (pct != null && f > 0) {
        final bands = [0.22, 0.50, 0.78, 0.96];
        for (var i = 0; i < bands.length; i++) {
          final bx = w * f * bands[i];
          drawRRectFill(c, (bx - 4).clamp(0, w - 5), cy - 3.0, 5.0, 6.0, 1.2, Paint()..color = col.withValues(alpha: 0.45 + i * 0.17));
        }
      }
      return true;
    case 'crystal_lattice_bar':
      const n = 7;
      final step = (w - 6) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 3 + i * step + step * 0.5;
        final d = polyPath([Offset(x, cy - 3.6), Offset(x + step * 0.44, cy), Offset(x, cy + 3.6), Offset(x - step * 0.44, cy)]);
        c.drawPath(d, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'condenser_coil_bar':
      final coil = Path();
      const loops = 7;
      for (var i = 0; i <= loops * 4; i++) {
        final t = i / (loops * 4);
        final x = 2 + (w - 4) * t;
        final y = cy + math.sin(t * loops * math.pi * 2) * 3.3;
        if (i == 0) {
          coil.moveTo(x, y);
        } else {
          coil.lineTo(x, y);
        }
      }
      c.drawPath(coil, strokeP(p.track, 1.3));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(coil, strokeP(col, 1.9));
        c.restore();
      }
      return true;
    case 'reagent_racks_bar':
      const n = 8;
      final step = (w - 4) / n;
      final lit = pct == null ? 0 : (f * n).round();
      c.drawLine(Offset(2, cy + 3.4), Offset(w - 2, cy + 3.4), strokeP(p.fgMuted.withValues(alpha: 0.45), 1.0));
      for (var i = 0; i < n; i++) {
        final x = 2 + i * step + step * 0.25;
        final tw = math.max(2.6, step * 0.5);
        drawRRectFill(c, x, cy - 3.4, tw, 6.4, tw / 2, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'catalyst_arrows':
      c.drawLine(Offset(2, cy - 2.0), Offset(w - 2, cy - 2.0), strokeP(p.track, 1.3));
      c.drawLine(Offset(2, cy + 2.0), Offset(w - 2, cy + 2.0), strokeP(p.track, 1.3));
      if (pct != null && f > 0) {
        final ex = 2 + (w - 4) * f;
        c.drawLine(Offset(2, cy - 2.0), Offset(ex, cy - 2.0), strokeP(col, 1.8));
        c.drawLine(Offset(ex - 3.5, cy - 4.2), Offset(ex, cy - 2.0), strokeP(col, 1.5));
        final rx = (w - 2) - (w - 4) * f;
        c.drawLine(Offset(w - 2, cy + 2.0), Offset(rx, cy + 2.0), strokeP(col.withValues(alpha: 0.6), 1.6));
        c.drawLine(Offset(rx + 3.5, cy + 4.2), Offset(rx, cy + 2.0), strokeP(col.withValues(alpha: 0.6), 1.4));
      }
      return true;
    case 'distill_drops_bar':
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final on = pct != null && i < lit;
        final drop = Path()
          ..moveTo(x + 3.8, cy)
          ..quadraticBezierTo(x, cy - 3.2, x - 2.6, cy)
          ..quadraticBezierTo(x, cy + 3.2, x + 3.8, cy)
          ..close();
        c.drawPath(drop, on ? cp : tp);
      }
      return true;
  }
  return false;
}

bool paintWave4Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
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
    // --- nautical side (12) ---
    case 'ships_wheel':
      final rr = r * 0.78;
      c.drawCircle(Offset(cx, cy), rr, strokeP(p.track, 2.6));
      for (var i = 0; i < 8; i++) {
        final a = -math.pi / 2 + i * math.pi / 4;
        final on = pct != null && i < (f * 8).round();
        c.drawLine(
          Offset(cx + rr * 0.35 * math.cos(a), cy + rr * 0.35 * math.sin(a)),
          Offset(cx + r * 1.05 * math.cos(a), cy + r * 1.05 * math.sin(a)),
          strokeP(on ? col : p.track, 1.5),
        );
      }
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: rr), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.8));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.92, p);
      return true;
    case 'anchor_depth':
      c.drawCircle(Offset(cx, cy - r * 0.72), r * 0.22, strokeP(pct != null && f > 0.75 ? col : p.track, 1.8));
      c.drawLine(Offset(cx, cy - r * 0.50), Offset(cx, cy + r * 0.72), strokeP(p.track, 2.2));
      c.drawLine(Offset(cx - r * 0.45, cy - r * 0.22), Offset(cx + r * 0.45, cy - r * 0.22), strokeP(p.track, 2.0));
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.08), radius: r * 0.72), d2r(20), d2r(140), false, strokeP(p.track, 2.6));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, cy + r - (r * 2 * f), w, r * 2 * f + 2));
        c.drawLine(Offset(cx, cy - r * 0.50), Offset(cx, cy + r * 0.72), strokeP(col, 2.4));
        c.drawLine(Offset(cx - r * 0.45, cy - r * 0.22), Offset(cx + r * 0.45, cy - r * 0.22), strokeP(col, 2.2));
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy + r * 0.08), radius: r * 0.72), d2r(20), d2r(140), false, strokeP(col, 2.8));
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.10), pct, vf * 0.9, p);
      return true;
    case 'sextant_arc':
      final apex = Offset(cx, cy - r * 0.65);
      final sr = r * 1.42;
      c.drawArc(Rect.fromCircle(center: apex, radius: sr), d2r(55), d2r(70), false, strokeP(p.track, 3.0));
      c.drawLine(apex, Offset(apex.dx + sr * math.cos(d2r(55)), apex.dy + sr * math.sin(d2r(55))), strokeP(p.track, 1.3));
      c.drawLine(apex, Offset(apex.dx + sr * math.cos(d2r(125)), apex.dy + sr * math.sin(d2r(125))), strokeP(p.track, 1.3));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: apex, radius: sr), d2r(125 - 70 * f), d2r(70 * f), false, strokeP(col, 3.2));
        final a = d2r(125 - 70 * f);
        c.drawLine(apex, Offset(apex.dx + sr * math.cos(a), apex.dy + sr * math.sin(a)), strokeP(col, 1.8));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.12), vf, valFg);
      return true;
    case 'porthole_hull':
      final shape = Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.78));
      drawClippedShapeVertical(c, shape, cx - r, cx + r, cy - r * 0.78, cy + r * 0.78, pct == null ? 0 : f, col.withValues(alpha: 0.72), tp, p.fgMuted);
      c.drawCircle(Offset(cx, cy), r * 0.96, strokeP(p.fgMuted.withValues(alpha: 0.55), 1.6));
      for (var i = 0; i < 6; i++) {
        final a = i * math.pi / 3;
        c.drawCircle(Offset(cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a)), 1.2, Paint()..color = p.fgMuted);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.92, p);
      return true;
    case 'lighthouse_beam':
      final tower = polyPath([
        Offset(cx - r * 0.20, cy - r * 0.48),
        Offset(cx + r * 0.20, cy - r * 0.48),
        Offset(cx + r * 0.34, cy + r * 0.85),
        Offset(cx - r * 0.34, cy + r * 0.85),
      ]);
      drawClippedShapeVertical(c, tower, cx - r * 0.4, cx + r * 0.4, cy - r * 0.48, cy + r * 0.85, pct == null ? 0 : f, col, tp, p.fgMuted);
      if (pct != null && f > 0) {
        final span = d2r(22 + 50 * f);
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy - r * 0.58), radius: r * 0.92), -span / 2, span, true, Paint()..color = col.withValues(alpha: 0.25));
      }
      c.drawCircle(Offset(cx, cy - r * 0.58), 2.5, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.26), pct, vf * 0.88, p);
      return true;
    case 'sonar_ping':
      for (final k in [0.35, 0.65, 0.95]) {
        c.drawCircle(Offset(cx, cy), r * k, strokeP(p.track, 1.0));
      }
      c.drawLine(Offset(cx - r, cy), Offset(cx + r, cy), strokeP(p.track, 0.8));
      c.drawLine(Offset(cx, cy - r), Offset(cx, cy + r), strokeP(p.track, 0.8));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.95), -math.pi / 2, math.pi * 2 * f, true, Paint()..color = col.withValues(alpha: 0.24));
        final a = -math.pi / 2 + math.pi * 2 * f;
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.95 * math.cos(a), cy + r * 0.95 * math.sin(a)), strokeP(col, 1.8));
        c.drawCircle(Offset(cx + r * 0.58 * math.cos(a - 0.35), cy + r * 0.58 * math.sin(a - 0.35)), 2.2, cp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.9, p);
      return true;
    case 'buoy_bob':
      final waterY = cy + r * 0.36;
      c.drawLine(Offset(cx - r, waterY), Offset(cx + r, waterY), strokeP(p.track, 1.6));
      final buoy = polyPath([
        Offset(cx, cy - r * 0.82),
        Offset(cx + r * 0.42, waterY),
        Offset(cx + r * 0.52, cy + r * 0.68),
        Offset(cx - r * 0.52, cy + r * 0.68),
        Offset(cx - r * 0.42, waterY),
      ]);
      drawClippedShapeVertical(c, buoy, cx - r * 0.55, cx + r * 0.55, cy - r * 0.82, cy + r * 0.68, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.14), pct, vf * 0.9, p);
      return true;
    case 'compass_rose_8':
      final pts = <Offset>[];
      for (var i = 0; i < 16; i++) {
        final a = -math.pi / 2 + i * math.pi / 8;
        final rad = i.isEven ? (i % 4 == 0 ? r * 0.96 : r * 0.72) : r * 0.30;
        pts.add(Offset(cx + rad * math.cos(a), cy + rad * math.sin(a)));
      }
      drawClippedShapeVertical(c, polyPath(pts), cx - r, cx + r, cy - r, cy + r, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.5));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'submarine_trim':
      final tilt = (f - 0.5) * 0.55;
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.track, 1.2));
      c.save();
      c.translate(cx, cy);
      c.rotate(tilt);
      drawRRectFill(c, -r * 0.68, -r * 0.18, r * 1.36, r * 0.36, r * 0.18, pct != null ? cp : tp);
      drawRRectFill(c, -r * 0.14, -r * 0.42, r * 0.28, r * 0.28, 2.0, pct != null ? cp : tp);
      c.restore();
      drawBadgePct(c, Offset(cx, cy + r * 0.46), pct, vf * 0.86, p);
      return true;
    case 'life_ring':
      final rr = r * 0.80;
      c.drawCircle(Offset(cx, cy), rr, strokeP(p.track, 5.2));
      final lit = pct == null ? 0 : (f * 4).ceil();
      for (var i = 0; i < 4; i++) {
        if (pct != null && i < lit) {
          c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: rr), -math.pi / 2 + i * math.pi / 2 + 0.12, math.pi / 2 - 0.24, false, strokeP(col, 5.2));
        }
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.92, valFg);
      return true;
    case 'bell_brass':
      final bell = Path()
        ..moveTo(cx, cy - r * 0.82)
        ..cubicTo(cx + r * 0.52, cy - r * 0.72, cx + r * 0.54, cy + r * 0.25, cx + r * 0.78, cy + r * 0.65)
        ..lineTo(cx - r * 0.78, cy + r * 0.65)
        ..cubicTo(cx - r * 0.54, cy + r * 0.25, cx - r * 0.52, cy - r * 0.72, cx, cy - r * 0.82)
        ..close();
      drawClippedShapeVertical(c, bell, cx - r, cx + r, cy - r * 0.82, cy + r * 0.65, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawCircle(Offset(cx, cy + r * 0.78), 2.4, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.08), pct, vf * 0.88, p);
      return true;
    case 'periscope_reticle':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.5));
      c.drawLine(Offset(cx - r * 0.9, cy), Offset(cx + r * 0.9, cy), strokeP(p.track, 1.0));
      c.drawLine(Offset(cx, cy - r * 0.9), Offset(cx, cy + r * 0.9), strokeP(p.track, 1.0));
      for (var i = -2; i <= 2; i++) {
        if (i == 0) continue;
        c.drawLine(Offset(cx - 3, cy + i * r * 0.3), Offset(cx + 3, cy + i * r * 0.3), strokeP(p.fgMuted, 1.0));
      }
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.5));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.9, p);
      return true;

    // --- astronomy side (12) ---
    case 'astrolabe_ring':
      c.drawCircle(Offset(cx, cy), r * 0.95, strokeP(p.track, 2.0));
      c.drawCircle(Offset(cx, cy - r * 0.16), r * 0.62, strokeP(p.track, 1.1));
      c.drawCircle(Offset(cx, cy + r * 0.10), r * 0.42, strokeP(p.track, 1.0));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.95), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.6));
        final a = -math.pi / 2 + math.pi * 2 * f;
        c.drawLine(Offset(cx - r * 0.72 * math.cos(a), cy - r * 0.72 * math.sin(a)), Offset(cx + r * 0.92 * math.cos(a), cy + r * 0.92 * math.sin(a)), strokeP(col, 1.5));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.9, p);
      return true;
    case 'armillary_sphere':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 1.6));
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.80, height: r * 0.62), strokeP(p.track, 1.2));
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 0.68, height: r * 1.80), strokeP(p.track, 1.2));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.5));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.9, p);
      return true;
    case 'telescope_dome':
      final dome = Path()
        ..moveTo(cx - r * 0.85, cy + r * 0.55)
        ..arcToPoint(Offset(cx + r * 0.85, cy + r * 0.55), radius: Radius.circular(r * 0.86))
        ..close();
      drawClippedShapeVertical(c, dome, cx - r, cx + r, cy - r * 0.35, cy + r * 0.55, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx + r * 0.12, cy - r * 0.25), Offset(cx + r * 0.68, cy - r * 0.82), strokeP(pct != null ? col : p.track, 2.2));
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.78), vf * 0.86, valFg);
      return true;
    case 'pulsar_beacon':
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.85, height: r * 0.55), strokeP(p.track, 1.3));
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.25, height: r * 0.38), strokeP(p.track, 1.1));
      if (pct != null && f > 0) {
        final jet = r * (0.35 + 0.62 * f);
        c.drawLine(Offset(cx - jet * 0.35, cy - jet), Offset(cx + jet * 0.35, cy + jet), strokeP(col, 2.4));
      }
      c.drawCircle(Offset(cx, cy), r * 0.26, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.44), pct, vf * 0.88, p);
      return true;
    case 'zodiac_wheel':
      final rr = r * 0.88;
      c.drawCircle(Offset(cx, cy), rr, strokeP(p.track, 1.2));
      c.drawCircle(Offset(cx, cy), rr * 0.62, strokeP(p.track, 1.0));
      final lit = pct == null ? 0 : (f * 12).round();
      for (var i = 0; i < 12; i++) {
        final a0 = -math.pi / 2 + i * (math.pi / 6);
        final on = pct != null && i < lit;
        if (on) {
          c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: rr * 0.81), a0 + 0.04, math.pi / 6 - 0.08, false, strokeP(col, rr * 0.34, cap: StrokeCap.butt));
        }
        c.drawLine(Offset(cx + rr * 0.62 * math.cos(a0), cy + rr * 0.62 * math.sin(a0)), Offset(cx + rr * math.cos(a0), cy + rr * math.sin(a0)), strokeP(p.bgCard, 0.9));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'lunar_craters':
      c.drawCircle(Offset(cx, cy), r * 0.90, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipPath(Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90)));
        c.drawRect(Rect.fromLTWH(cx - r, cy - r, r * 2 * f, r * 2), cp);
        c.restore();
      }
      c.drawCircle(Offset(cx - r * 0.28, cy - r * 0.24), r * 0.16, strokeP(p.bgCard.withValues(alpha: 0.5), 1.1));
      c.drawCircle(Offset(cx + r * 0.26, cy + r * 0.22), r * 0.12, strokeP(p.bgCard.withValues(alpha: 0.5), 1.1));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.9, p);
      return true;
    case 'nebula_spiral':
      for (var arm = 0; arm < 2; arm++) {
        final base = Path();
        final active = Path();
        const steps = 24;
        for (var i = 0; i <= steps; i++) {
          final t = i / steps;
          final a = arm * math.pi + t * math.pi * 2.4;
          final rad = r * 0.14 + r * 0.82 * t;
          final pt = Offset(cx + rad * math.cos(a), cy + rad * math.sin(a));
          if (i == 0) {
            base.moveTo(pt.dx, pt.dy);
            active.moveTo(pt.dx, pt.dy);
          } else {
            base.lineTo(pt.dx, pt.dy);
            if (t <= f) active.lineTo(pt.dx, pt.dy);
          }
        }
        c.drawPath(base, strokeP(p.track, 1.5));
        if (pct != null && f > 0) c.drawPath(active, strokeP(col, 2.2));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'orrery_planets':
      final radii = [r * 0.42, r * 0.68, r * 0.94];
      for (var i = 0; i < radii.length; i++) {
        c.drawCircle(Offset(cx, cy), radii[i], strokeP(p.track, 1.1));
        if (pct != null) {
          final a = -math.pi / 2 + math.pi * 2 * f * (i + 1) * 0.65;
          c.drawCircle(Offset(cx + radii[i] * math.cos(a), cy + radii[i] * math.sin(a)), 2.5 - i * 0.3, cp);
        }
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'quasar_jet':
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.9, height: r * 0.46), tp);
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.9, height: r * 0.46), 0, math.pi * 2 * f, false, strokeP(col, 2.6));
        c.drawLine(Offset(cx, cy - r * f), Offset(cx, cy + r * f), strokeP(col, 2.2));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'zenith_reticle':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.3));
      c.drawCircle(Offset(cx, cy), r * 0.55, strokeP(p.track, 1.0));
      c.drawLine(Offset(cx - r * 0.94, cy), Offset(cx + r * 0.94, cy), strokeP(p.track, 0.9));
      c.drawLine(Offset(cx, cy - r * 0.94), Offset(cx, cy + r * 0.94), strokeP(p.track, 0.9));
      if (pct != null) {
        final dist = r * 0.90 * (1.0 - f);
        c.drawCircle(Offset(cx + dist * 0.6, cy - dist * 0.8), 3.0, cp);
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.44), pct, vf * 0.86, p);
      return true;
    case 'solar_corona':
      c.drawCircle(Offset(cx, cy), r * 0.58, Paint()..color = p.bgCard);
      c.drawCircle(Offset(cx, cy), r * 0.58, strokeP(p.track, 1.4));
      final rays = 10;
      final lit = pct == null ? 0 : (f * rays).round();
      for (var i = 0; i < rays; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / rays);
        final on = pct != null && i < lit;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.86), a, math.pi / rays * 1.1, false, strokeP(on ? col : p.track, 2.4));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'binary_stars':
      c.drawCircle(Offset(cx, cy), r * 0.72, strokeP(p.track, 1.2));
      final a = -math.pi / 2 + math.pi * 2 * f;
      final s1 = Offset(cx + r * 0.56 * math.cos(a), cy + r * 0.56 * math.sin(a));
      final s2 = Offset(cx - r * 0.56 * math.cos(a), cy - r * 0.56 * math.sin(a));
      c.drawLine(s1, s2, strokeP(pct != null ? col.withValues(alpha: 0.45) : p.track, 1.2));
      c.drawCircle(s1, 4.0, pct != null ? cp : tp);
      c.drawCircle(s2, 2.8, Paint()..color = pct != null ? col.withValues(alpha: 0.7) : p.track);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;

    // --- alchemy side (12) ---
    case 'alembic_retort':
      final bulb = Path()..addOval(Rect.fromCircle(center: Offset(cx - r * 0.16, cy + r * 0.18), radius: r * 0.60));
      drawClippedShapeVertical(c, bulb, cx - r, cx + r, cy - r * 0.42, cy + r * 0.78, pct == null ? 0 : f, col, tp, p.fgMuted);
      final spout = Path()
        ..moveTo(cx - r * 0.04, cy - r * 0.40)
        ..quadraticBezierTo(cx + r * 0.65, cy - r * 0.65, cx + r * 0.88, cy + r * 0.18);
      c.drawPath(spout, strokeP(pct != null ? col : p.track, 2.2));
      drawBadgePct(c, Offset(cx - r * 0.16, cy + r * 0.18), pct, vf * 0.86, p);
      return true;
    case 'philosopher_seal':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.6));
      final tri = polyPath([
        Offset(cx, cy - r * 0.82),
        Offset(cx + r * 0.76, cy + r * 0.52),
        Offset(cx - r * 0.76, cy + r * 0.52),
      ]);
      drawClippedShapeVertical(c, tri, cx - r, cx + r, cy - r * 0.82, cy + r * 0.52, pct == null ? 0 : f, col.withValues(alpha: 0.78), tp, p.fgMuted);
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.4));
      drawBadgePct(c, Offset(cx, cy + r * 0.08), pct, vf * 0.86, p);
      return true;
    case 'crucible_glow':
      final cup = polyPath([
        Offset(cx - r * 0.74, cy - r * 0.45),
        Offset(cx + r * 0.74, cy - r * 0.45),
        Offset(cx + r * 0.48, cy + r * 0.72),
        Offset(cx - r * 0.48, cy + r * 0.72),
      ]);
      drawClippedShapeVertical(c, cup, cx - r, cx + r, cy - r * 0.45, cy + r * 0.72, pct == null ? 0 : f, col, tp, p.fgMuted);
      if (pct != null && f > 0.2) {
        c.drawArc(Rect.fromCenter(center: Offset(cx, cy - r * 0.56), width: r * 0.8, height: r * 0.3), math.pi, math.pi, false, strokeP(col, 1.8));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.14), pct, vf * 0.88, p);
      return true;
    case 'potion_round_flask':
      final flask = Path()
        ..moveTo(cx - r * 0.22, cy - r * 0.86)
        ..lineTo(cx + r * 0.22, cy - r * 0.86)
        ..lineTo(cx + r * 0.22, cy - r * 0.35)
        ..cubicTo(cx + r * 0.82, cy - r * 0.18, cx + r * 0.82, cy + r * 0.82, cx, cy + r * 0.82)
        ..cubicTo(cx - r * 0.82, cy + r * 0.82, cx - r * 0.82, cy - r * 0.18, cx - r * 0.22, cy - r * 0.35)
        ..close();
      drawClippedShapeVertical(c, flask, cx - r, cx + r, cy - r * 0.86, cy + r * 0.82, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.22), pct, vf * 0.88, p);
      return true;
    case 'mortar_pestle':
      c.drawLine(Offset(cx + r * 0.08, cy), Offset(cx + r * 0.65, cy - r * 0.80), strokeP(p.fgMuted, 3.0));
      final bowl = Path()
        ..moveTo(cx - r * 0.78, cy - r * 0.10)
        ..lineTo(cx + r * 0.78, cy - r * 0.10)
        ..quadraticBezierTo(cx + r * 0.66, cy + r * 0.76, cx, cy + r * 0.76)
        ..quadraticBezierTo(cx - r * 0.66, cy + r * 0.76, cx - r * 0.78, cy - r * 0.10)
        ..close();
      drawClippedShapeVertical(c, bowl, cx - r, cx + r, cy - r * 0.10, cy + r * 0.76, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.32), pct, vf * 0.86, p);
      return true;
    case 'ouroboros_ring':
      final rr = r * 0.84;
      c.drawCircle(Offset(cx, cy), rr, strokeP(p.track, 3.6));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: rr), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.8));
        final a = -math.pi / 2 + math.pi * 2 * f;
        final hx = cx + rr * math.cos(a);
        final hy = cy + rr * math.sin(a);
        c.drawCircle(Offset(hx, hy), 3.4, cp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf, valFg);
      return true;
    case 'crystal_cluster':
      const angles = [-0.55, -0.25, 0.0, 0.25, 0.55];
      const heights = [0.62, 0.84, 1.0, 0.82, 0.58];
      final lit = pct == null ? 0 : (f * 5).round();
      for (var i = 0; i < 5; i++) {
        final on = pct != null && i < lit;
        c.save();
        c.translate(cx, cy + r * 0.65);
        c.rotate(angles[i]);
        final ch = r * 1.45 * heights[i];
        final crystal = polyPath([Offset(-3.2, 0), Offset(-3.2, -ch * 0.75), Offset(0, -ch), Offset(3.2, -ch * 0.75), Offset(3.2, 0)]);
        c.drawPath(crystal, on ? cp : tp);
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.28), pct, vf * 0.86, p);
      return true;
    case 'transmute_circle':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.6));
      final t1 = polyPath([Offset(cx, cy - r * 0.76), Offset(cx + r * 0.66, cy + r * 0.38), Offset(cx - r * 0.66, cy + r * 0.38)]);
      final t2 = polyPath([Offset(cx, cy + r * 0.76), Offset(cx + r * 0.66, cy - r * 0.38), Offset(cx - r * 0.66, cy - r * 0.38)]);
      c.drawPath(t1, strokeP(p.track, 1.2));
      c.drawPath(t2, strokeP(p.track, 1.2));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.6));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'bunsen_flame':
      final outer = Path()
        ..moveTo(cx, cy - r * 0.92)
        ..quadraticBezierTo(cx + r * 0.62, cy, cx + r * 0.40, cy + r * 0.78)
        ..lineTo(cx - r * 0.40, cy + r * 0.78)
        ..quadraticBezierTo(cx - r * 0.62, cy, cx, cy - r * 0.92)
        ..close();
      drawClippedShapeVertical(c, outer, cx - r, cx + r, cy - r * 0.92, cy + r * 0.78, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.20), pct, vf * 0.88, p);
      return true;
    case 'centrifuge_rotor':
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.track, 1.4));
      final lit = pct == null ? 0 : (f * 6).round();
      for (var i = 0; i < 6; i++) {
        final a = -math.pi / 2 + i * math.pi / 3;
        final on = pct != null && i < lit;
        c.drawCircle(Offset(cx + r * 0.58 * math.cos(a), cy + r * 0.58 * math.sin(a)), r * 0.20, on ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'dropper_vial':
      final vial = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy + r * 0.05), width: r * 0.64, height: r * 1.40), Radius.circular(r * 0.30));
      drawClippedShapeVertical(c, Path()..addRRect(vial), cx - r * 0.4, cx + r * 0.4, cy - r * 0.65, cy + r * 0.75, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawRRectFill(c, cx - r * 0.22, cy - r * 0.96, r * 0.44, r * 0.32, 3.0, Paint()..color = p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.14), pct, vf * 0.86, p);
      return true;
    case 'balance_scales':
      c.drawLine(Offset(cx, cy - r * 0.65), Offset(cx, cy + r * 0.78), strokeP(p.fgMuted, 1.8));
      c.drawLine(Offset(cx - r * 0.42, cy + r * 0.78), Offset(cx + r * 0.42, cy + r * 0.78), strokeP(p.fgMuted, 2.0));
      final tilt = (0.5 - f) * 0.55;
      final lx = cx - r * 0.75 * math.cos(tilt);
      final ly = cy - r * 0.42 - r * 0.75 * math.sin(tilt);
      final rx = cx + r * 0.75 * math.cos(tilt);
      final ry = cy - r * 0.42 + r * 0.75 * math.sin(tilt);
      c.drawLine(Offset(lx, ly), Offset(rx, ry), strokeP(pct != null ? col : p.track, 2.2));
      c.drawArc(Rect.fromCenter(center: Offset(lx, ly + r * 0.38), width: r * 0.52, height: r * 0.34), 0, math.pi, false, strokeP(pct != null ? col : p.track, 2.0));
      c.drawArc(Rect.fromCenter(center: Offset(rx, ry + r * 0.38), width: r * 0.52, height: r * 0.34), 0, math.pi, false, strokeP(p.track, 2.0));
      drawBadgePct(c, Offset(cx, cy + r * 0.28), pct, vf * 0.86, p);
      return true;
  }
  return false;
}
