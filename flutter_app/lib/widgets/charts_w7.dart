import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 7 (60 estilos): telemetry_f1 (20), cybernetics (20), railways (20).
bool paintWave7Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    // --- telemetry_f1 rows (8) ---
    case 'drs_flap_bar':
      drawRRectFill(c, 0, cy + 0.5, w, 3.2, 1.4, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy + 0.5, math.max(2.0, w * f), 3.2, 1.4, cp);
      final lift = pct == null ? 0.0 : 3.2 * f;
      c.drawLine(Offset(w * 0.12, cy - 1.2), Offset(w * 0.88, cy - 1.2 - lift), strokeP(pct != null && f > 0.5 ? col : p.fgMuted, 2.0));
      return true;
    case 'throttle_brake_bar':
      drawRRectFill(c, 0, cy - 3.6, w, 7.2, 2.0, tp);
      if (pct != null && f > 0) {
        drawRRectFill(c, 0, cy - 3.6, math.max(2.0, w * f), 7.2, 2.0, cp);
        c.drawLine(Offset(w * f, cy - 4.2), Offset(w * f, cy + 4.2), strokeP(p.fg, 1.6));
      }
      return true;
    case 'slipstream_bar':
      for (final dy in [-3.2, 0.0, 3.2]) {
        c.drawLine(Offset(0, cy + dy), Offset(w, cy + dy * 0.4), strokeP(p.track, 1.2));
        if (pct != null && f > 0) {
          c.drawLine(Offset(0, cy + dy), Offset(w * f, cy + dy * (1.0 - 0.6 * f)), strokeP(col, dy == 0 ? 2.0 : 1.3));
        }
      }
      return true;
    case 'sector_split_bar':
      const n = 3;
      const gap = 3.0;
      final bw = (w - gap * (n - 1)) / n;
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        drawRRectFill(c, x, cy - 3.4, bw, 6.8, 1.6, tp);
        final segFrac = ((f * n) - i).clamp(0.0, 1.0);
        if (pct != null && segFrac > 0) {
          drawRRectFill(c, x, cy - 3.4, math.max(2.0, bw * segFrac), 6.8, 1.6, cp);
        }
      }
      return true;
    case 'kerb_rumble_bar':
      const n = 9;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * bw;
        final para = polyPath([Offset(x + 2, cy - 3.2), Offset(x + bw + 1, cy - 3.2), Offset(x + bw - 1, cy + 3.2), Offset(x, cy + 3.2)]);
        final on = pct != null && i < lit;
        c.drawPath(para, Paint()..color = on ? (i.isEven ? col : p.fg.withValues(alpha: 0.7)) : p.track);
      }
      return true;
    case 'delta_time_bar':
      final mid = w / 2;
      drawRRectFill(c, 0, cy - 2.6, w, 5.2, 2.0, tp);
      if (pct != null) {
        final delta = (f - 0.5) * 2.0;
        final bw = (mid - 2) * delta.abs();
        if (delta >= 0) {
          drawRRectFill(c, mid, cy - 2.6, math.max(2.0, bw), 5.2, 1.5, cp);
        } else {
          drawRRectFill(c, mid - math.max(2.0, bw), cy - 2.6, math.max(2.0, bw), 5.2, 1.5, cp);
        }
      }
      c.drawLine(Offset(mid, cy - 4.4), Offset(mid, cy + 4.4), strokeP(p.fg, 1.4));
      return true;
    case 'pit_limiter_bar':
      const n = 8;
      final bw = (w - 7) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        drawRRectFill(c, i * (bw + 1), cy - 2.4, bw, 4.8, 0.8, pct != null && i < lit ? cp : tp);
      }
      c.drawLine(Offset(0, cy - 4.0), Offset(w, cy - 4.0), strokeP(p.warn.withValues(alpha: 0.7), 1.0));
      c.drawLine(Offset(0, cy + 4.0), Offset(w, cy + 4.0), strokeP(p.warn.withValues(alpha: 0.7), 1.0));
      return true;
    case 'starting_lights_bar':
      const n = 5;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 7 + (w - 14) * (i / (n - 1));
        c.drawCircle(Offset(x, cy), 3.4, strokeP(p.fgMuted.withValues(alpha: 0.5), 1.1));
        c.drawCircle(Offset(x, cy), 2.5, pct != null && i < lit ? cp : tp);
      }
      return true;

    // --- cybernetics rows (8) ---
    case 'data_bus_bar':
      for (var row = 0; row < 3; row++) {
        final y = cy - 3.0 + row * 3.0;
        c.drawLine(Offset(0, y), Offset(w, y), strokeP(p.track, 1.3));
        if (pct != null && f > 0) {
          final lf = (f * (1.0 - row * 0.12)).clamp(0.0, 1.0);
          c.drawLine(Offset(0, y), Offset(w * lf, y), strokeP(col, 1.7));
        }
      }
      return true;
    case 'packet_stream_bar':
      const widths = [1.4, 0.7, 2.0, 0.9, 1.6, 0.8, 1.8];
      final sum = widths.fold<double>(0, (a, b) => a + b) + (widths.length - 1) * 0.45;
      final unit = w / sum;
      var x = 0.0;
      final lit = pct == null ? 0 : (f * widths.length).round();
      for (var i = 0; i < widths.length; i++) {
        final bw = widths[i] * unit;
        drawRRectFill(c, x, cy - 3.0, bw, 6.0, 1.2, pct != null && i < lit ? cp : tp);
        x += bw + unit * 0.45;
      }
      return true;
    case 'neural_weights_bar':
      c.drawLine(Offset(4, cy), Offset(w - 4, cy), strokeP(p.track, 1.1));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 5 + (w - 10) * (i / (n - 1));
        final on = pct != null && i < lit;
        if (i > 0 && on) c.drawLine(Offset(5 + (w - 10) * ((i - 1) / (n - 1)), cy), Offset(x, cy), strokeP(col, 1.8));
        c.drawCircle(Offset(x, cy), i.isEven ? 3.0 : 2.1, on ? cp : tp);
      }
      return true;
    case 'barcode_scan_bar':
      const bars = [1.0, 2.2, 0.8, 1.4, 2.6, 0.9, 1.5, 2.0, 0.8, 1.8];
      final step = w / bars.length;
      final lit = pct == null ? 0 : (f * bars.length).round();
      for (var i = 0; i < bars.length; i++) {
        final x = i * step + step * 0.5;
        c.drawLine(Offset(x, cy - 3.8), Offset(x, cy + 3.8), strokeP(pct != null && i < lit ? col : p.track, bars[i]));
      }
      return true;
    case 'encryption_lock_bar':
      drawRRectFill(c, 0, cy - 1.2, w, 2.4, 1.0, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 1.2, w * f, 2.4, 1.0, cp);
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final th = i.isEven ? 3.6 : 2.2;
        c.drawLine(Offset(x, cy + 1.0), Offset(x, cy + 1.0 + th), strokeP(pct != null && i < lit ? col : p.track, 1.8));
      }
      return true;
    case 'heartbeat_cyber':
      final ecg = [
        Offset(0, cy),
        Offset(w * 0.22, cy),
        Offset(w * 0.30, cy - 3.8),
        Offset(w * 0.38, cy + 3.8),
        Offset(w * 0.46, cy - 2.0),
        Offset(w * 0.54, cy),
        Offset(w * 0.72, cy),
        Offset(w * 0.78, cy - 3.4),
        Offset(w * 0.84, cy + 2.6),
        Offset(w * 0.90, cy),
        Offset(w, cy),
      ];
      c.drawPath(polyPath(ecg, close: false), strokeP(p.track, 1.3));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(polyPath(ecg, close: false), strokeP(col, 2.0));
        c.restore();
      }
      return true;
    case 'memory_blocks_bar':
      const n = 10;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        c.drawRect(Rect.fromLTWH(i * bw + 0.6, cy - 3.4, bw - 1.2, 6.8), pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'fiber_optic_bar':
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.track, 2.6));
      if (pct != null && f > 0) {
        c.drawLine(Offset(0, cy), Offset(w * f, cy), strokeP(col.withValues(alpha: 0.45), 3.6));
        c.drawLine(Offset(0, cy), Offset(w * f, cy), strokeP(col, 1.4));
        c.drawCircle(Offset(w * f, cy), 2.6, cp);
      }
      return true;

    // --- railways rows (8) ---
    case 'rail_ties_bar':
      const n = 10;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 3 + (w - 6) * (i / (n - 1));
        c.drawLine(Offset(x, cy - 3.8), Offset(x, cy + 3.8), strokeP(pct != null && i < lit ? col : p.track, 1.6));
      }
      c.drawLine(Offset(0, cy - 2.0), Offset(w, cy - 2.0), strokeP(p.fgMuted, 1.2));
      c.drawLine(Offset(0, cy + 2.0), Offset(w, cy + 2.0), strokeP(p.fgMuted, 1.2));
      return true;
    case 'train_cars_bar':
      const n = 6;
      const gap = 2.6;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      c.drawLine(Offset(0, cy + 3.2), Offset(w, cy + 3.2), strokeP(p.track, 1.0));
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final on = pct != null && i < lit;
        drawRRectFill(c, x, cy - 3.2, bw, 5.4, 1.4, on ? cp : tp);
        if (i < n - 1) c.drawLine(Offset(x + bw, cy), Offset(x + bw + gap, cy), strokeP(on ? col : p.track, 1.2));
      }
      return true;
    case 'metro_line_bar':
      c.drawLine(Offset(4, cy), Offset(w - 4, cy), strokeP(p.track, 2.2));
      if (pct != null && f > 0) c.drawLine(Offset(4, cy), Offset(4 + (w - 8) * f, cy), strokeP(col, 2.6));
      const n = 5;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 4 + (w - 8) * (i / (n - 1));
        c.drawCircle(Offset(x, cy), 3.0, Paint()..color = p.bgCard);
        c.drawCircle(Offset(x, cy), 3.0, strokeP(pct != null && i < lit ? col : p.track, 1.8));
      }
      return true;
    case 'catenary_wire_bar':
      c.drawLine(Offset(0, cy - 3.2), Offset(w, cy - 3.2), strokeP(p.track, 1.0));
      c.drawLine(Offset(0, cy + 2.8), Offset(w, cy + 2.8), strokeP(p.track, 1.5));
      if (pct != null && f > 0) c.drawLine(Offset(0, cy + 2.8), Offset(w * f, cy + 2.8), strokeP(col, 2.2));
      for (var i = 0; i <= 4; i++) {
        final x = w * (i / 4);
        c.drawLine(Offset(x, cy - 3.2), Offset(x, cy + 2.8), strokeP(pct != null && (i / 4) <= f ? col : p.track, 1.1));
      }
      return true;
    case 'timetable_strip':
      const n = 7;
      const gap = 1.6;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final on = pct != null && i < lit;
        drawRRectFill(c, x, cy - 3.6, bw, 7.2, 1.2, on ? cp : tp);
        c.drawLine(Offset(x, cy), Offset(x + bw, cy), strokeP(p.bgCard, 0.9));
      }
      return true;
    case 'coupler_links_bar':
      const n = 6;
      final step = (w - 4) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 2 + i * step + step * 0.5;
        c.drawOval(Rect.fromCenter(center: Offset(x, cy), width: step * 0.86, height: 6.0), strokeP(pct != null && i < lit ? col : p.track, 1.8));
      }
      return true;
    case 'gradient_post_bar':
      c.drawLine(Offset(2, cy + 3.4), Offset(w - 2, cy - 3.0), strokeP(p.track, 1.8));
      if (pct != null && f > 0) {
        c.drawLine(Offset(2, cy + 3.4), Offset(2 + (w - 4) * f, cy + 3.4 - 6.4 * f), strokeP(col, 2.4));
      }
      return true;
    case 'platform_edge_bar':
      drawRRectFill(c, 0, cy - 1.0, w, 4.0, 1.2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 1.0, math.max(2.0, w * f), 4.0, 1.2, cp);
      for (var i = 0; i < 12; i++) {
        final x = 3 + (w - 6) * (i / 11);
        c.drawCircle(Offset(x, cy - 3.0), 1.0, Paint()..color = pct != null && (i / 11) <= f ? col : p.track);
      }
      return true;
  }
  return false;
}

bool paintWave7Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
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
    // --- telemetry_f1 side (12) ---
    case 'gforce_circle':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.4));
      c.drawCircle(Offset(cx, cy), r * 0.52, strokeP(p.track, 1.0));
      c.drawLine(Offset(cx - r * 0.94, cy), Offset(cx + r * 0.94, cy), strokeP(p.track, 0.9));
      c.drawLine(Offset(cx, cy - r * 0.94), Offset(cx, cy + r * 0.94), strokeP(p.track, 0.9));
      if (pct != null) {
        final rad = r * 0.80 * f;
        c.drawCircle(Offset(cx + rad * 0.55, cy - rad * 0.65), 3.4, cp);
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.42), pct, vf * 0.84, p);
      return true;
    case 'tyre_wear_ring':
      c.drawCircle(Offset(cx, cy), r * 0.86, strokeP(p.bgControl, 6.2));
      c.drawCircle(Offset(cx, cy), r * 0.86, strokeP(p.track, 2.2));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.86), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.0));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'ers_harvest_arc':
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(135), d2r(125), false, strokeP(p.track, 3.2));
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(280), d2r(125), false, strokeP(p.track, 3.2));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(135), d2r(125 * f), false, strokeP(col, 3.4));
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(280), d2r(125 * f), false, strokeP(p.ring, 3.4));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.92, valFg);
      return true;
    case 'steering_wheel_hud':
      drawRRectStroke(c, cx - r * 0.92, cy - r * 0.56, r * 1.84, r * 1.12, 6.0, strokeP(p.fgMuted, 1.8));
      drawRRectFill(c, cx - r * 0.68, cy - r * 0.36, r * 1.36, r * 0.24, 2.0, tp);
      if (pct != null && f > 0) drawRRectFill(c, cx - r * 0.68, cy - r * 0.36, r * 1.36 * f, r * 0.24, 2.0, cp);
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.20), vf * 0.90, valFg);
      return true;
    case 'brake_temp_disc':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 4.6));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 4.6));
        c.drawCircle(Offset(cx, cy), r * 0.96, strokeP(col.withValues(alpha: 0.35), 1.6));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'lap_sector_ring':
      const n = 3;
      for (var i = 0; i < n; i++) {
        final a0 = -math.pi / 2 + i * (math.pi * 2 / n) + 0.09;
        final span = (math.pi * 2 / n) - 0.18;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), a0, span, false, strokeP(p.track, 3.6));
        final sf = ((f * n) - i).clamp(0.0, 1.0);
        if (pct != null && sf > 0) {
          c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), a0, span * sf, false, strokeP(col, 3.8));
        }
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'apex_corner_arc':
      final road = Path()
        ..moveTo(cx - r * 0.82, cy + r * 0.72)
        ..quadraticBezierTo(cx - r * 0.70, cy - r * 0.78, cx + r * 0.82, cy - r * 0.65);
      c.drawPath(road, strokeP(p.track, 4.2));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(cx - r, cy - r, r * 2 * f, r * 2));
        c.drawPath(road, strokeP(col, 4.2));
        c.restore();
      }
      drawBadgePct(c, Offset(cx + r * 0.15, cy + r * 0.25), pct, vf * 0.86, p);
      return true;
    case 'pit_stop_timer':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 2.0));
      for (var i = 0; i < 10; i++) {
        final a = -math.pi / 2 + i * (math.pi / 5);
        c.drawLine(Offset(cx + r * 0.74 * math.cos(a), cy + r * 0.74 * math.sin(a)), Offset(cx + r * 0.90 * math.cos(a), cy + r * 0.90 * math.sin(a)), strokeP(pct != null && i < (f * 10).round() ? col : p.track, 1.8));
      }
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.90), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.4));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'aero_downforce':
      final wing = Path()
        ..moveTo(cx - r * 0.88, cy - r * 0.18)
        ..quadraticBezierTo(cx, cy + r * 0.45, cx + r * 0.88, cy - r * 0.48)
        ..quadraticBezierTo(cx + r * 0.15, cy - r * 0.05, cx - r * 0.88, cy - r * 0.18)
        ..close();
      drawClippedShapeVertical(c, wing, cx - r, cx + r, cy - r * 0.5, cy + r * 0.4, pct == null ? 0 : f, col, tp, p.fgMuted);
      for (final dx in [-r * 0.45, 0.0, r * 0.45]) {
        c.drawLine(Offset(cx + dx, cy - r * 0.84), Offset(cx + dx, cy - r * (0.84 - 0.55 * f)), strokeP(pct != null ? col : p.track, 1.6));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.56), vf * 0.88, valFg);
      return true;
    case 'fuel_mix_dial':
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = d2r(150 + i * 48);
        c.drawCircle(Offset(cx + r * 0.86 * math.cos(a), cy + r * 0.86 * math.sin(a)), 2.2, pct != null && i < lit ? cp : tp);
      }
      c.drawCircle(Offset(cx, cy), r * 0.54, strokeP(pct != null ? col : p.track, 2.0));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.86, valFg);
      return true;
    case 'suspension_travel':
      final topY = cy - r * 0.82;
      final botY = cy + r * 0.82;
      final compY = botY - (botY - topY) * (0.25 + 0.65 * f);
      final coil = Path()..moveTo(cx, topY);
      for (var i = 1; i <= 6; i++) {
        final y = topY + (compY - topY) * (i / 6);
        coil.lineTo(cx + (i.isEven ? -r * 0.36 : r * 0.36), y);
      }
      c.drawPath(coil, strokeP(pct != null ? col : p.track, 1.9));
      drawRRectFill(c, cx - r * 0.28, compY, r * 0.56, botY - compY, 2.0, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.30), pct, vf * 0.84, p);
      return true;
    case 'podium_steps':
      final lit = pct == null ? 0 : (f * 3).ceil();
      final bw = r * 0.52;
      drawRRectFill(c, cx - bw * 1.55, cy + r * 0.05, bw, r * 0.72, 2.0, pct != null && lit >= 1 ? cp : tp);
      drawRRectFill(c, cx - bw * 0.50, cy - r * 0.35, bw, r * 1.12, 2.0, pct != null && lit >= 2 ? cp : tp);
      drawRRectFill(c, cx + bw * 0.55, cy + r * 0.22, bw, r * 0.55, 2.0, pct != null && lit >= 3 ? cp : tp);
      drawBadgePct(c, Offset(cx, cy - r * 0.58), pct, vf * 0.86, p);
      return true;

    // --- cybernetics side (12) ---
    case 'neural_ring':
      const n = 6;
      final nodes = List.generate(n, (i) {
        final a = -math.pi / 2 + i * (math.pi / 3);
        return Offset(cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a));
      });
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        c.drawLine(nodes[i], nodes[(i + 1) % n], strokeP(pct != null && i < lit ? col : p.track, 1.4));
        c.drawLine(nodes[i], nodes[(i + 2) % n], strokeP(p.track, 0.7));
      }
      for (var i = 0; i < n; i++) {
        c.drawCircle(nodes[i], 2.7, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'iris_scanner':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.6));
      c.drawCircle(Offset(cx, cy), r * 0.62, strokeP(p.track, 1.2));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), -math.pi / 2, math.pi * 1.4 * f, false, strokeP(col, 2.6));
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.62), math.pi / 2, math.pi * 1.6 * f, false, strokeP(col, 2.0));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'cyber_core_hex':
      final hOut = hexPath(Offset(cx, cy), r * 0.94);
      final hIn = hexPath(Offset(cx, cy), r * 0.64);
      c.drawPath(hOut, strokeP(p.track, 1.8));
      drawClippedShapeVertical(c, hIn, cx - r, cx + r, cy - r * 0.64, cy + r * 0.64, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'synapse_hub':
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi / 4);
        final on = pct != null && i < lit;
        final pt = Offset(cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a));
        c.drawLine(Offset(cx, cy), pt, strokeP(on ? col : p.track, 1.4));
        c.drawCircle(pt, 2.1, on ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'holo_brackets':
      final s = r * 0.84;
      final sc = strokeP(pct != null ? col : p.track, 2.0);
      c.drawPath(polyPath([Offset(cx - s + 5, cy - s), Offset(cx - s, cy - s), Offset(cx - s, cy - s + 5)], close: false), sc);
      c.drawPath(polyPath([Offset(cx + s - 5, cy - s), Offset(cx + s, cy - s), Offset(cx + s, cy - s + 5)], close: false), sc);
      c.drawPath(polyPath([Offset(cx - s + 5, cy + s), Offset(cx - s, cy + s), Offset(cx - s, cy + s - 5)], close: false), sc);
      c.drawPath(polyPath([Offset(cx + s - 5, cy + s), Offset(cx + s, cy + s), Offset(cx + s, cy + s - 5)], close: false), sc);
      drawRRectFill(c, cx - s * 0.72, cy + s * 0.36, s * 1.44, 3.6, 1.5, tp);
      if (pct != null && f > 0) drawRRectFill(c, cx - s * 0.72, cy + s * 0.36, s * 1.44 * f, 3.6, 1.5, cp);
      drawGaugeText(c, valTxt, Offset(cx, cy - r * 0.12), vf * 0.94, valFg);
      return true;
    case 'servo_joint':
      c.drawCircle(Offset(cx, cy), r * 0.42, strokeP(p.fgMuted, 2.0));
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), d2r(210), d2r(120), false, strokeP(p.track, 3.0));
      final a = d2r(210 + 120 * f);
      c.drawLine(Offset(cx, cy), Offset(cx + r * 0.86 * math.cos(a), cy + r * 0.86 * math.sin(a)), strokeP(pct != null ? col : p.track, 3.2));
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.56), vf * 0.86, valFg);
      return true;
    case 'lidar_sweep':
      const n = 14;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / n);
        final rad = r * (0.62 + (i % 3) * 0.15);
        c.drawCircle(Offset(cx + rad * math.cos(a), cy + rad * math.sin(a)), 1.9, pct != null && i < lit ? cp : tp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'bionic_eye':
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.track, 1.8));
      const n = 6;
      final open = r * (0.20 + 0.48 * f);
      for (var i = 0; i < n; i++) {
        final a = i * (math.pi / 3);
        c.drawLine(Offset(cx + open * math.cos(a), cy + open * math.sin(a)), Offset(cx + r * 0.90 * math.cos(a + 0.55), cy + r * 0.90 * math.sin(a + 0.55)), strokeP(pct != null ? col : p.track, 1.5));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'quantum_bloch':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 1.4));
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.80, height: r * 0.55), strokeP(p.track, 1.0));
      c.drawLine(Offset(cx, cy - r * 0.90), Offset(cx, cy + r * 0.90), strokeP(p.track, 1.0));
      final a = -math.pi / 2 + math.pi * (1.0 - f);
      final tip = Offset(cx + r * 0.72 * math.sin(a), cy - r * 0.72 * math.cos(a));
      c.drawLine(Offset(cx, cy), tip, strokeP(pct != null ? col : p.track, 2.2));
      c.drawCircle(tip, 2.5, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.42), pct, vf * 0.84, p);
      return true;
    case 'firewall_mesh':
      final oct = List.generate(8, (i) {
        final a = -math.pi / 2 + i * math.pi / 4 + math.pi / 8;
        return Offset(cx + r * 0.92 * math.cos(a), cy + r * 0.92 * math.sin(a));
      });
      drawClippedShapeVertical(c, polyPath(oct), cx - r, cx + r, cy - r, cy + r, pct == null ? 0 : f, col.withValues(alpha: 0.75), tp, p.fgMuted);
      c.drawLine(Offset(cx - r * 0.55, cy), Offset(cx + r * 0.55, cy), strokeP(p.bgCard.withValues(alpha: 0.5), 1.0));
      c.drawLine(Offset(cx, cy - r * 0.55), Offset(cx, cy + r * 0.55), strokeP(p.bgCard.withValues(alpha: 0.5), 1.0));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'tensor_grid':
      final cell = (r * 1.56) / 3;
      final ox = cx - cell * 1.5;
      final oy = cy - cell * 1.5;
      final lit = pct == null ? 0 : (f * 9).round();
      for (var i = 0; i < 9; i++) {
        final px = ox + (i % 3 + 0.5) * cell;
        final py = oy + (i ~/ 3 + 0.5) * cell;
        c.drawCircle(Offset(px, py), cell * 0.34, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.84, p);
      return true;
    case 'mecha_visor':
      final visor = polyPath([
        Offset(cx - r * 0.92, cy - r * 0.28),
        Offset(cx + r * 0.92, cy - r * 0.28),
        Offset(cx + r * 0.68, cy + r * 0.38),
        Offset(cx - r * 0.68, cy + r * 0.38),
      ]);
      drawClippedShapeHorizontal(c, visor, cx - r * 0.92, cy - r * 0.3, r * 1.84, r * 0.7, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.04), pct, vf * 0.88, p);
      return true;

    // --- railways side (12) ---
    case 'semaphore_signal':
      c.drawLine(Offset(cx - r * 0.32, cy - r * 0.88), Offset(cx - r * 0.32, cy + r * 0.88), strokeP(p.fgMuted, 2.2));
      final ang = d2r(-45 * f);
      c.save();
      c.translate(cx - r * 0.32, cy - r * 0.50);
      c.rotate(ang);
      drawRRectFill(c, 0, -3.2, r * 1.05, 6.4, 2.0, pct != null ? cp : tp);
      c.restore();
      c.drawCircle(Offset(cx - r * 0.32, cy - r * 0.50), 3.0, pct != null ? cp : tp);
      drawGaugeText(c, valTxt, Offset(cx + r * 0.22, cy + r * 0.42), vf * 0.88, valFg);
      return true;
    case 'train_wheel_spokes':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 3.0));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.88), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.2));
      for (var i = 0; i < 6; i++) {
        final a = i * math.pi / 3;
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.80 * math.cos(a), cy + r * 0.80 * math.sin(a)), strokeP(p.track, 1.1));
      }
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.65), d2r(40), d2r(100), false, strokeP(p.fgMuted, 3.4));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'rail_crossing_x':
      c.drawLine(Offset(cx - r * 0.72, cy - r * 0.72), Offset(cx + r * 0.72, cy + r * 0.72), strokeP(pct != null && f > 0.25 ? col : p.track, 3.0));
      c.drawLine(Offset(cx + r * 0.72, cy - r * 0.72), Offset(cx - r * 0.72, cy + r * 0.72), strokeP(pct != null && f > 0.65 ? col : p.track, 3.0));
      c.drawCircle(Offset(cx - r * 0.56, cy), 3.0, pct != null && f > 0.1 ? cp : tp);
      c.drawCircle(Offset(cx + r * 0.56, cy), 3.0, pct != null && f > 0.5 ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.45), pct, vf * 0.84, p);
      return true;
    case 'tunnel_portal':
      final arch = Path()
        ..moveTo(cx - r * 0.76, cy + r * 0.78)
        ..lineTo(cx - r * 0.76, cy - r * 0.10)
        ..arcToPoint(Offset(cx + r * 0.76, cy - r * 0.10), radius: Radius.circular(r * 0.76))
        ..lineTo(cx + r * 0.76, cy + r * 0.78)
        ..close();
      drawClippedShapeVertical(c, arch, cx - r, cx + r, cy - r * 0.86, cy + r * 0.78, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.16), pct, vf * 0.86, p);
      return true;
    case 'signal_aspect_3':
      drawRRectStroke(c, cx - r * 0.38, cy - r * 0.90, r * 0.76, r * 1.80, r * 0.38, strokeP(p.fgMuted, 1.4));
      final lit = pct == null ? 0 : (f * 3).ceil();
      final ys = [cy + r * 0.52, cy, cy - r * 0.52];
      for (var i = 0; i < 3; i++) {
        c.drawCircle(Offset(cx, ys[i]), r * 0.21, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.82, p);
      return true;
    case 'turntable_depot':
      c.drawCircle(Offset(cx, cy), r * 0.90, strokeP(p.track, 1.5));
      for (var i = 0; i < 6; i++) {
        final a = i * math.pi / 3;
        c.drawLine(Offset(cx + r * 0.65 * math.cos(a), cy + r * 0.65 * math.sin(a)), Offset(cx + r * 0.92 * math.cos(a), cy + r * 0.92 * math.sin(a)), strokeP(p.track, 1.2));
      }
      final a = -math.pi / 2 + math.pi * f;
      c.drawLine(Offset(cx - r * 0.84 * math.cos(a), cy - r * 0.84 * math.sin(a)), Offset(cx + r * 0.84 * math.cos(a), cy + r * 0.84 * math.sin(a)), strokeP(pct != null ? col : p.track, 3.0));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'steam_gauge_loco':
      c.drawCircle(Offset(cx, cy), r * 0.96, strokeP(p.fgMuted, 1.6));
      c.drawCircle(Offset(cx, cy), r * 0.78, strokeP(p.track, 2.2));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.78), d2r(135), d2r(270 * f), false, strokeP(col, 2.6));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'pantograph_diamond':
      final lift = r * (0.28 + 0.56 * f);
      final pts = [
        Offset(cx, cy + r * 0.72),
        Offset(cx - r * 0.58, cy + r * 0.72 - lift),
        Offset(cx, cy + r * 0.72 - lift * 2),
        Offset(cx + r * 0.58, cy + r * 0.72 - lift),
      ];
      c.drawPath(polyPath(pts), strokeP(pct != null ? col : p.track, 2.0));
      c.drawLine(Offset(cx - r * 0.55, cy + r * 0.72 - lift * 2), Offset(cx + r * 0.55, cy + r * 0.72 - lift * 2), strokeP(p.fgMuted, 2.0));
      drawBadgePct(c, Offset(cx, cy + r * 0.16), pct, vf * 0.84, p);
      return true;
    case 'ticket_punch':
      final ticket = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy), width: r * 1.72, height: r * 1.18), const Radius.circular(3.0));
      drawClippedShapeHorizontal(c, Path()..addRRect(ticket), cx - r * 0.86, cy - r * 0.59, r * 1.72, r * 1.18, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawCircle(Offset(cx - r * 0.86, cy), 3.0, Paint()..color = p.bgCard);
      c.drawCircle(Offset(cx + r * 0.86, cy), 3.0, Paint()..color = p.bgCard);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'bell_crossing':
      c.drawCircle(Offset(cx, cy), r * 0.74, strokeP(p.track, 2.4));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.74), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.8));
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.96), d2r(-45), d2r(90), false, strokeP(col, 1.5));
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.96), d2r(135), d2r(90), false, strokeP(col, 1.5));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.88, valFg);
      return true;
    case 'switch_lever':
      final base = Offset(cx, cy + r * 0.52);
      c.drawArc(Rect.fromCircle(center: base, radius: r * 0.82), math.pi, math.pi, false, strokeP(p.track, 2.8));
      final a = math.pi + math.pi * f;
      final tip = Offset(base.dx + r * 1.02 * math.cos(a), base.dy + r * 1.02 * math.sin(a));
      c.drawLine(base, tip, strokeP(pct != null ? col : p.track, 2.4));
      c.drawCircle(tip, 3.0, pct != null ? cp : tp);
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.20), vf * 0.88, valFg);
      return true;
    case 'clock_station':
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.fgMuted, 2.0));
      for (var i = 0; i < 12; i++) {
        final a = i * math.pi / 6;
        final inner = i % 3 == 0 ? 0.66 : 0.78;
        c.drawLine(Offset(cx + r * inner * math.cos(a), cy + r * inner * math.sin(a)), Offset(cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a)), strokeP(p.fgMuted, i % 3 == 0 ? 1.8 : 1.0));
      }
      if (pct != null) {
        final a = -math.pi / 2 + math.pi * 2 * f;
        final tip = Offset(cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a));
        c.drawLine(Offset(cx, cy), tip, strokeP(col, 1.8));
        c.drawCircle(tip, 2.4, cp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
  }
  return false;
}
