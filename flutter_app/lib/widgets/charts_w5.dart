import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 5 (60 estilos): botanical (20), cartography (20), studio_synth (20).
bool paintWave5Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    // --- botanical rows (8) ---
    case 'fern_frond_bar':
      c.drawLine(Offset(2, cy), Offset(w - 2, cy), strokeP(p.track, 1.3));
      if (pct != null && f > 0) c.drawLine(Offset(2, cy), Offset(2 + (w - 4) * f, cy), strokeP(col, 1.6));
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 5 + (w - 10) * (i / (n - 1));
        final on = pct != null && i < lit;
        final sc = on ? col : p.track;
        c.drawLine(Offset(x, cy), Offset(x + 3.5, cy - 3.6), strokeP(sc, 1.6));
        c.drawLine(Offset(x, cy), Offset(x + 3.5, cy + 3.6), strokeP(sc, 1.6));
      }
      return true;
    case 'vine_tendril_bar':
      final vine = Path();
      const segs = 24;
      for (var i = 0; i <= segs; i++) {
        final t = i / segs;
        final x = 2 + (w - 4) * t;
        final y = cy + math.sin(t * math.pi * 3) * 2.6;
        if (i == 0) {
          vine.moveTo(x, y);
        } else {
          vine.lineTo(x, y);
        }
      }
      c.drawPath(vine, strokeP(p.track, 1.4));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawPath(vine, strokeP(col, 2.0));
        c.restore();
        for (var i = 1; i <= 5; i++) {
          final t = i / 6;
          if (t <= f) {
            final lx = 2 + (w - 4) * t;
            final ly = cy + (i.isEven ? -3.0 : 3.0);
            c.drawOval(Rect.fromCenter(center: Offset(lx, ly), width: 4.8, height: 2.6), cp);
          }
        }
      }
      return true;
    case 'pollen_chain_bar':
      const n = 9;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 5 + (w - 10) * (i / (n - 1));
        final rad = 1.8 + (i % 3) * 0.9;
        c.drawCircle(Offset(x, cy + (i.isEven ? -0.9 : 0.9)), rad, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'root_network_bar':
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.track, 1.6));
      for (var i = 1; i <= 5; i++) {
        final x = w * (i / 6);
        c.drawLine(Offset(x, cy), Offset(x + 6, cy + (i.isEven ? -3.5 : 3.5)), strokeP(p.track, 1.1));
      }
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, w * f, h));
        c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(col, 2.0));
        for (var i = 1; i <= 5; i++) {
          final x = w * (i / 6);
          c.drawLine(Offset(x, cy), Offset(x + 6, cy + (i.isEven ? -3.5 : 3.5)), strokeP(col, 1.5));
        }
        c.restore();
      }
      return true;
    case 'bamboo_nodes_bar':
      const n = 6;
      const gap = 2.6;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final on = pct != null && i < lit;
        drawRRectFill(c, x, cy - 2.6, bw, 5.2, 1.5, on ? cp : tp);
        if (i < n - 1) {
          c.drawLine(Offset(x + bw + gap / 2, cy - 3.6), Offset(x + bw + gap / 2, cy + 3.6), strokeP(on ? col : p.track, 1.3));
        }
      }
      return true;
    case 'petal_row_bar':
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        c.save();
        c.translate(x, cy);
        c.rotate(-0.45);
        c.drawOval(Rect.fromCenter(center: Offset.zero, width: 7.5, height: 3.4), pct != null && i < lit ? cp : tp);
        c.restore();
      }
      return true;
    case 'wheat_ear_bar':
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 5 + (w - 10) * (i / (n - 1));
        final on = pct != null && i < lit;
        c.drawOval(Rect.fromCenter(center: Offset(x, cy - 2.1), width: 4.8, height: 2.3), on ? cp : tp);
        c.drawOval(Rect.fromCenter(center: Offset(x + 1.8, cy + 2.1), width: 4.8, height: 2.3), on ? cp : tp);
      }
      return true;
    case 'moss_strata_bar':
      final path = Path()..moveTo(0, cy + 3.6);
      const segs = 16;
      for (var i = 0; i <= segs; i++) {
        final t = i / segs;
        path.lineTo(w * t, cy - 2.2 - math.sin(t * math.pi * 6).abs() * 2.0);
      }
      path
        ..lineTo(w, cy + 3.6)
        ..close();
      drawClippedShapeHorizontal(c, path, 0, cy - 4.5, w, 8.5, pct == null ? 0 : f, col, tp, null);
      return true;

    // --- cartography rows (8) ---
    case 'scale_bar_map':
      const n = 6;
      final bw = w / n;
      for (var i = 0; i < n; i++) {
        final x = i * bw;
        c.drawRect(Rect.fromLTWH(x, i.isEven ? cy - 3.2 : cy, bw, 3.2), tp);
      }
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, cy - 4, w * f, 8));
        for (var i = 0; i < n; i++) {
          c.drawRect(Rect.fromLTWH(i * bw, i.isEven ? cy - 3.2 : cy, bw, 3.2), cp);
        }
        c.restore();
      }
      c.drawRect(Rect.fromLTWH(0, cy - 3.2, w, 6.4), strokeP(p.fgMuted.withValues(alpha: 0.4), 0.9));
      return true;
    case 'elevation_profile':
      final pts = [
        Offset(0, cy + 3.8),
        Offset(w * 0.14, cy + 0.5),
        Offset(w * 0.28, cy - 3.6),
        Offset(w * 0.44, cy + 0.2),
        Offset(w * 0.62, cy - 4.2),
        Offset(w * 0.80, cy - 1.2),
        Offset(w, cy + 3.8),
      ];
      drawClippedShapeHorizontal(c, polyPath(pts), 0, cy - 4.5, w, 8.5, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.35));
      return true;
    case 'route_waypoints':
      c.drawLine(Offset(4, cy), Offset(w - 4, cy), strokeP(p.track, 1.3));
      if (pct != null && f > 0) c.drawLine(Offset(4, cy), Offset(4 + (w - 8) * f, cy), strokeP(col, 1.8));
      const n = 5;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 4 + (w - 8) * (i / (n - 1));
        final on = pct != null && i < lit;
        c.drawCircle(Offset(x, cy), 2.8, Paint()..color = p.bgCard);
        c.drawCircle(Offset(x, cy), 2.8, strokeP(on ? col : p.track, 1.6));
        if (on) c.drawCircle(Offset(x, cy), 1.3, cp);
      }
      return true;
    case 'latitude_ruler':
      c.drawLine(Offset(0, cy + 3.2), Offset(w, cy + 3.2), strokeP(p.track, 1.2));
      for (var i = 0; i <= 16; i++) {
        final x = w * (i / 16);
        final th = i % 4 == 0 ? 6.4 : (i.isEven ? 4.2 : 2.2);
        final on = pct != null && (i / 16) <= f;
        c.drawLine(Offset(x, cy + 3.2), Offset(x, cy + 3.2 - th), strokeP(on ? col : p.track, i % 4 == 0 ? 1.6 : 1.0));
      }
      return true;
    case 'contour_bands_h':
      for (var row = 0; row < 3; row++) {
        final y = cy - 3.2 + row * 3.0;
        final inset = row * 4.0;
        drawRRectFill(c, inset, y, math.max(4.0, w - inset * 2), 2.1, 1.0, tp);
        if (pct != null && f > 0) {
          drawRRectFill(c, inset, y, math.max(2.0, (w - inset * 2) * f), 2.1, 1.0, Paint()..color = col.withValues(alpha: 0.55 + row * 0.2));
        }
      }
      return true;
    case 'border_dash_bar':
      const n = 7;
      final step = (w - 4) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 2 + i * step;
        final on = pct != null && i < lit;
        final sc = on ? col : p.track;
        c.drawLine(Offset(x, cy), Offset(x + step * 0.55, cy), strokeP(sc, 1.8));
        final cx2 = x + step * 0.78;
        c.drawLine(Offset(cx2 - 1.8, cy - 1.8), Offset(cx2 + 1.8, cy + 1.8), strokeP(sc, 1.2));
        c.drawLine(Offset(cx2 + 1.8, cy - 1.8), Offset(cx2 - 1.8, cy + 1.8), strokeP(sc, 1.2));
      }
      return true;
    case 'highway_milepost':
      c.drawLine(Offset(0, cy + 3.4), Offset(w, cy + 3.4), strokeP(p.track, 1.4));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 6 + (w - 12) * (i / (n - 1));
        final on = pct != null && i < lit;
        drawRRectFill(c, x - 2.6, cy - 3.6, 5.2, 6.2, 1.4, on ? cp : tp);
      }
      return true;
    case 'bathymetry_bar':
      const n = 8;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final depth = 2.6 + (i % 4) * 1.4;
        c.drawRect(Rect.fromLTWH(i * bw, cy - 3.6, bw - 1.0, depth), pct != null && i < lit ? cp : tp);
      }
      return true;

    // --- studio_synth rows (8) ---
    case 'step_seq_16':
      const n = 8;
      const gap = 1.6;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final on = pct != null && i < lit;
        drawRRectFill(c, x, cy - 1.8, bw, 5.6, 1.4, on ? cp : tp);
        c.drawCircle(Offset(x + bw / 2, cy - 3.8), 1.3, on ? cp : tp);
      }
      return true;
    case 'piano_roll_bar':
      const n = 10;
      final bw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        c.drawRect(Rect.fromLTWH(i * bw, cy - 3.6, bw - 0.8, 7.2), pct != null && i < lit ? cp : tp);
        if (i % 7 != 2 && i % 7 != 6 && i < n - 1) {
          c.drawRect(Rect.fromLTWH((i + 0.68) * bw, cy - 3.6, bw * 0.56, 4.2), Paint()..color = p.bgCard);
        }
      }
      return true;
    case 'crossfader_dj':
      drawRRectFill(c, 0, cy - 1.2, w, 2.4, 1.2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, cy - 1.2, w * f, 2.4, 1.2, cp);
      final kx = 4 + (w - 8) * (pct == null ? 0.5 : f);
      drawRRectFill(c, kx - 3.5, cy - 4.4, 7.0, 8.8, 1.6, Paint()..color = p.fg);
      c.drawLine(Offset(kx, cy - 3.2), Offset(kx, cy + 3.2), strokeP(col, 1.5));
      return true;
    case 'ribbon_controller':
      drawRRectStroke(c, 0, cy - 3.0, w, 6.0, 3.0, strokeP(p.track, 1.3));
      if (pct != null && f > 0) {
        drawRRectFill(c, 1.2, cy - 2.0, math.max(2.0, (w - 2.4) * f), 4.0, 2.0, Paint()..color = col.withValues(alpha: 0.45));
        final px = (w - 2) * f;
        c.drawLine(Offset(px, cy - 4.4), Offset(px, cy + 4.4), strokeP(col, 2.2));
      }
      return true;
    case 'midi_velocity_bar':
      const n = 10;
      const gap = 1.6;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final bh = 2.4 + (i / (n - 1)) * 5.6;
        drawRRectFill(c, i * (bw + gap), cy + 4.0 - bh, bw, bh, 1.0, pct != null && i < lit ? cp : tp);
      }
      return true;
    case 'tape_delay_bar':
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.track, 1.1));
      const n = 6;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = 5 + (w - 10) * (i / (n - 1));
        final amp = 4.2 * (1.0 - i * 0.12);
        final on = pct != null && i < lit;
        c.drawLine(Offset(x, cy - amp), Offset(x, cy + amp), strokeP(on ? col.withValues(alpha: 1.0 - i * 0.12) : p.track, 2.2));
      }
      return true;
    case 'chord_grid_bar':
      const n = 6;
      const gap = 1.6;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final x = i * (bw + gap);
        final on = pct != null && i < lit;
        drawRRectFill(c, x, cy - 3.6, bw, 3.0, 1.0, on ? cp : tp);
        drawRRectFill(c, x, cy + 0.6, bw, 3.0, 1.0, on ? (Paint()..color = col.withValues(alpha: 0.65)) : tp);
      }
      return true;
    case 'vu_led_bridge':
      const n = 12;
      const gap = 1.2;
      final bw = (w - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final on = pct != null && i < lit;
        final cLed = i >= 10 ? p.crit : (i >= 7 ? p.warn : col);
        drawRRectFill(c, i * (bw + gap), cy - 3.0, bw, 6.0, 0.9, Paint()..color = on ? cLed : p.track);
      }
      return true;
  }
  return false;
}

bool paintWave5Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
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
    // --- botanical side (12) ---
    case 'lotus_petals':
      const n = 7;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi + (i + 0.5) * (math.pi / n);
        c.save();
        c.translate(cx, cy + r * 0.48);
        c.rotate(a + math.pi / 2);
        c.drawOval(Rect.fromCenter(center: Offset(0, -r * 0.56), width: r * 0.36, height: r * 0.98), pct != null && i < lit ? cp : tp);
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.30), pct, vf * 0.88, p);
      return true;
    case 'monstera_leaf':
      final leaf = Path()
        ..moveTo(cx, cy - r * 0.88)
        ..cubicTo(cx + r * 0.95, cy - r * 0.55, cx + r * 0.90, cy + r * 0.65, cx, cy + r * 0.86)
        ..cubicTo(cx - r * 0.90, cy + r * 0.65, cx - r * 0.95, cy - r * 0.55, cx, cy - r * 0.88)
        ..close();
      drawClippedShapeVertical(c, leaf, cx - r, cx + r, cy - r * 0.88, cy + r * 0.86, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawLine(Offset(cx, cy - r * 0.55), Offset(cx, cy + r * 0.72), strokeP(p.bgCard.withValues(alpha: 0.65), 1.3));
      c.drawLine(Offset(cx + r * 0.25, cy - r * 0.15), Offset(cx + r * 0.72, cy - r * 0.26), strokeP(p.bgCard, 1.5));
      c.drawLine(Offset(cx - r * 0.25, cy + r * 0.15), Offset(cx - r * 0.72, cy + r * 0.06), strokeP(p.bgCard, 1.5));
      drawBadgePct(c, Offset(cx, cy + r * 0.05), pct, vf * 0.88, p);
      return true;
    case 'sunflower_spiral':
      const n = 22;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = i * 2.39996;
        final rad = r * 0.92 * math.sqrt((i + 1) / n);
        c.drawCircle(Offset(cx + rad * math.cos(a), cy + rad * math.sin(a)), 1.9, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'acorn_cup':
      final nut = Path()
        ..moveTo(cx - r * 0.58, cy - r * 0.15)
        ..lineTo(cx + r * 0.58, cy - r * 0.15)
        ..quadraticBezierTo(cx + r * 0.52, cy + r * 0.72, cx, cy + r * 0.88)
        ..quadraticBezierTo(cx - r * 0.52, cy + r * 0.72, cx - r * 0.58, cy - r * 0.15)
        ..close();
      drawClippedShapeVertical(c, nut, cx - r, cx + r, cy - r * 0.15, cy + r * 0.88, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawArc(Rect.fromCenter(center: Offset(cx, cy - r * 0.15), width: r * 1.48, height: r * 0.95), math.pi, math.pi, true, Paint()..color = p.fgMuted.withValues(alpha: 0.7));
      drawBadgePct(c, Offset(cx, cy + r * 0.30), pct, vf * 0.86, p);
      return true;
    case 'clover_four':
      final lit = pct == null ? 0 : (f * 4).ceil();
      final offs = [Offset(0, -r * 0.44), Offset(r * 0.44, 0), Offset(0, r * 0.44), Offset(-r * 0.44, 0)];
      for (var i = 0; i < 4; i++) {
        c.drawCircle(Offset(cx, cy) + offs[i], r * 0.42, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'pinecone_scales':
      final cone = polyPath([
        Offset(cx, cy - r * 0.90),
        Offset(cx + r * 0.65, cy + r * 0.15),
        Offset(cx + r * 0.38, cy + r * 0.85),
        Offset(cx - r * 0.38, cy + r * 0.85),
        Offset(cx - r * 0.65, cy + r * 0.15),
      ]);
      drawClippedShapeVertical(c, cone, cx - r, cx + r, cy - r * 0.90, cy + r * 0.85, pct == null ? 0 : f, col, tp, p.fgMuted);
      for (var row = -1; row <= 1; row++) {
        c.drawLine(Offset(cx - r * 0.42, cy + row * r * 0.32), Offset(cx + r * 0.42, cy + row * r * 0.32), strokeP(p.bgCard.withValues(alpha: 0.55), 1.0));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.08), pct, vf * 0.86, p);
      return true;
    case 'cactus_saguaro':
      final cactus = Path()
        ..addRRect(RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy + r * 0.04), width: r * 0.46, height: r * 1.65), Radius.circular(r * 0.23)))
        ..addRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx - r * 0.72, cy - r * 0.35, r * 0.30, r * 0.68), Radius.circular(r * 0.15)))
        ..addRRect(RRect.fromRectAndRadius(Rect.fromLTWH(cx + r * 0.42, cy - r * 0.15, r * 0.30, r * 0.62), Radius.circular(r * 0.15)));
      drawClippedShapeVertical(c, cactus, cx - r, cx + r, cy - r * 0.80, cy + r * 0.86, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.18), pct, vf * 0.86, p);
      return true;
    case 'bonsai_canopy':
      c.drawLine(Offset(cx, cy + r * 0.82), Offset(cx - r * 0.14, cy + r * 0.15), strokeP(p.fgMuted, 2.6));
      c.drawLine(Offset(cx - r * 0.42, cy + r * 0.82), Offset(cx + r * 0.42, cy + r * 0.82), strokeP(p.fgMuted, 2.2));
      final cloud = Path()
        ..addOval(Rect.fromCircle(center: Offset(cx - r * 0.35, cy - r * 0.18), radius: r * 0.38))
        ..addOval(Rect.fromCircle(center: Offset(cx + r * 0.35, cy - r * 0.14), radius: r * 0.36))
        ..addOval(Rect.fromCircle(center: Offset(cx, cy - r * 0.42), radius: r * 0.44));
      drawClippedShapeVertical(c, cloud, cx - r, cx + r, cy - r * 0.86, cy + r * 0.25, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy - r * 0.22), pct, vf * 0.86, p);
      return true;
    case 'mushroom_cap':
      drawRRectFill(c, cx - r * 0.22, cy + r * 0.05, r * 0.44, r * 0.78, 3.0, tp);
      final cap = Path()
        ..moveTo(cx - r * 0.86, cy + r * 0.14)
        ..cubicTo(cx - r * 0.84, cy - r * 0.90, cx + r * 0.84, cy - r * 0.90, cx + r * 0.86, cy + r * 0.14)
        ..close();
      drawClippedShapeVertical(c, cap, cx - r, cx + r, cy - r * 0.72, cy + r * 0.14, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.42), pct, vf * 0.86, p);
      return true;
    case 'seed_sprout':
      c.drawLine(Offset(cx, cy + r * 0.84), Offset(cx, cy - r * 0.10), strokeP(pct != null ? col : p.track, 2.0));
      final l1 = Path()
        ..moveTo(cx, cy + r * 0.02)
        ..quadraticBezierTo(cx - r * 0.86, cy - r * 0.15, cx - r * 0.74, cy - r * 0.72)
        ..quadraticBezierTo(cx - r * 0.10, cy - r * 0.65, cx, cy + r * 0.02);
      final l2 = Path()
        ..moveTo(cx, cy - r * 0.10)
        ..quadraticBezierTo(cx + r * 0.86, cy - r * 0.25, cx + r * 0.74, cy - r * 0.82)
        ..quadraticBezierTo(cx + r * 0.10, cy - r * 0.75, cx, cy - r * 0.10);
      final growth = pct == null ? 0.0 : f;
      drawClippedShapeVertical(c, l1, cx - r, cx, cy - r * 0.72, cy + r * 0.02,
          (growth * 2).clamp(0.0, 1.0), col, tp, p.fgMuted);
      drawClippedShapeVertical(c, l2, cx, cx + r, cy - r * 0.82, cy - r * 0.10,
          (growth * 2 - 1).clamp(0.0, 1.0), col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.38), pct, vf * 0.86, p);
      return true;
    case 'dandelion_puff':
      const n = 12;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / n);
        final on = pct != null && i < lit;
        c.drawLine(Offset(cx, cy), Offset(cx + r * 0.86 * math.cos(a), cy + r * 0.86 * math.sin(a)), strokeP(on ? col : p.track, 1.1));
        c.drawCircle(Offset(cx + r * 0.90 * math.cos(a), cy + r * 0.90 * math.sin(a)), 1.7, on ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'terrarium_dome':
      final jar = Path()
        ..moveTo(cx - r * 0.76, cy + r * 0.78)
        ..lineTo(cx - r * 0.76, cy - r * 0.12)
        ..arcToPoint(Offset(cx + r * 0.76, cy - r * 0.12), radius: Radius.circular(r * 0.76))
        ..lineTo(cx + r * 0.76, cy + r * 0.78)
        ..close();
      drawClippedShapeVertical(c, jar, cx - r, cx + r, cy - r * 0.88, cy + r * 0.78, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.14), pct, vf * 0.88, p);
      return true;

    // --- cartography side (12) ---
    case 'topo_contours':
      final scales = [0.95, 0.72, 0.50, 0.28];
      final lit = pct == null ? 0 : (f * 4).ceil();
      for (var i = 0; i < scales.length; i++) {
        final k = scales[i];
        final on = pct != null && i < lit;
        c.drawOval(Rect.fromCenter(center: Offset(cx + (i - 1.5) * 1.4, cy - (i - 1.5) * 0.9), width: r * 1.9 * k, height: r * 1.55 * k), strokeP(on ? col : p.track, 1.8));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'globe_meridians':
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.track, 1.8));
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy), width: r * 0.90, height: r * 1.84), strokeP(p.track, 1.1));
      c.drawLine(Offset(cx - r * 0.92, cy), Offset(cx + r * 0.92, cy), strokeP(p.track, 1.0));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.92), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.6));
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'map_pin_drop':
      final pin = Path()
        ..moveTo(cx, cy + r * 0.92)
        ..cubicTo(cx + r * 0.88, cy + r * 0.12, cx + r * 0.78, cy - r * 0.88, cx, cy - r * 0.88)
        ..cubicTo(cx - r * 0.78, cy - r * 0.88, cx - r * 0.88, cy + r * 0.12, cx, cy + r * 0.92)
        ..close();
      drawClippedShapeVertical(c, pin, cx - r, cx + r, cy - r * 0.88, cy + r * 0.92, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy - r * 0.15), pct, vf * 0.86, p);
      return true;
    case 'compass_caliper':
      final top = Offset(cx, cy - r * 0.76);
      c.drawArc(Rect.fromCircle(center: top, radius: r * 1.35), d2r(50), d2r(80), false, strokeP(p.track, 2.4));
      final spread = d2r(15 + 32 * f);
      c.drawLine(top, Offset(top.dx - r * 1.48 * math.sin(spread), top.dy + r * 1.48 * math.cos(spread)), strokeP(pct != null ? col : p.track, 2.0));
      c.drawLine(top, Offset(top.dx + r * 1.48 * math.sin(spread), top.dy + r * 1.48 * math.cos(spread)), strokeP(pct != null ? col : p.track, 2.0));
      c.drawCircle(top, 2.4, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.25), pct, vf * 0.88, p);
      return true;
    case 'triangulation_net':
      final pts = [
        Offset(cx, cy - r * 0.88),
        Offset(cx + r * 0.86, cy - r * 0.15),
        Offset(cx + r * 0.48, cy + r * 0.82),
        Offset(cx - r * 0.48, cy + r * 0.82),
        Offset(cx - r * 0.86, cy - r * 0.15),
      ];
      c.drawPath(polyPath(pts), strokeP(p.track, 1.2));
      for (final pt in pts) {
        c.drawLine(Offset(cx, cy), pt, strokeP(p.track, 0.9));
      }
      final lit = pct == null ? 0 : (f * 5).round();
      for (var i = 0; i < 5; i++) {
        if (pct != null && i < lit) {
          c.drawPath(polyPath([Offset(cx, cy), pts[i], pts[(i + 1) % 5]]), Paint()..color = col.withValues(alpha: 0.35));
          c.drawCircle(pts[i], 2.4, cp);
        }
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'radar_island':
      final isl = polyPath([
        Offset(cx - r * 0.6, cy - r * 0.3),
        Offset(cx + r * 0.1, cy - r * 0.7),
        Offset(cx + r * 0.72, cy - r * 0.1),
        Offset(cx + r * 0.45, cy + r * 0.65),
        Offset(cx - r * 0.48, cy + r * 0.55),
      ]);
      c.drawCircle(Offset(cx, cy), r * 0.96, strokeP(p.track, 1.2));
      drawClippedShapeVertical(c, isl, cx - r, cx + r, cy - r * 0.7, cy + r * 0.65, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'grid_utm_cell':
      final cell = (r * 1.65) / 3;
      final ox = cx - cell * 1.5;
      final oy = cy - cell * 1.5;
      final lit = pct == null ? 0 : (f * 9).round();
      for (var i = 0; i < 9; i++) {
        final gx = i % 3;
        final gy = i ~/ 3;
        drawRRectFill(c, ox + gx * cell + 1, oy + gy * cell + 1, cell - 2, cell - 2, 1.6, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'north_arrow_geo':
      final left = polyPath([Offset(cx, cy - r * 0.92), Offset(cx, cy + r * 0.42), Offset(cx - r * 0.56, cy + r * 0.80)]);
      final right = polyPath([Offset(cx, cy - r * 0.92), Offset(cx + r * 0.56, cy + r * 0.80), Offset(cx, cy + r * 0.42)]);
      drawClippedShapeVertical(c, left, cx - r, cx + r, cy - r * 0.92, cy + r * 0.80, pct == null ? 0 : f, col, tp, p.fgMuted);
      drawClippedShapeVertical(c, right, cx - r, cx + r, cy - r * 0.92, cy + r * 0.80, pct == null ? 0 : f, col.withValues(alpha: 0.5), tp, p.fgMuted);
      drawBadgePct(c, Offset(cx, cy + r * 0.16), pct, vf * 0.86, p);
      return true;
    case 'theodolite_dial':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 2.2));
      for (var i = 0; i < 16; i++) {
        final a = -math.pi / 2 + i * (math.pi / 8);
        c.drawLine(Offset(cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)), Offset(cx + r * 0.94 * math.cos(a), cy + r * 0.94 * math.sin(a)), strokeP(p.fgMuted, 1.0));
      }
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.82), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 3.0));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf * 0.90, valFg);
      return true;
    case 'volcano_caldera':
      final mtn = polyPath([
        Offset(cx - r * 0.92, cy + r * 0.78),
        Offset(cx - r * 0.28, cy - r * 0.62),
        Offset(cx + r * 0.28, cy - r * 0.62),
        Offset(cx + r * 0.92, cy + r * 0.78),
      ]);
      drawClippedShapeVertical(c, mtn, cx - r, cx + r, cy - r * 0.62, cy + r * 0.78, pct == null ? 0 : f, col, tp, p.fgMuted);
      c.drawOval(Rect.fromCenter(center: Offset(cx, cy - r * 0.62), width: r * 0.56, height: r * 0.20), Paint()..color = pct != null ? col : p.track);
      drawBadgePct(c, Offset(cx, cy + r * 0.22), pct, vf * 0.86, p);
      return true;
    case 'river_delta':
      final branches = [
        [Offset(cx, cy - r * 0.86), Offset(cx, cy - r * 0.10), Offset(cx - r * 0.72, cy + r * 0.80)],
        [Offset(cx, cy - r * 0.86), Offset(cx, cy - r * 0.05), Offset(cx, cy + r * 0.84)],
        [Offset(cx, cy - r * 0.86), Offset(cx, cy - r * 0.10), Offset(cx + r * 0.72, cy + r * 0.80)],
      ];
      for (final b in branches) {
        c.drawPath(polyPath(b, close: false), strokeP(p.track, 2.2));
        if (pct != null && f > 0) c.drawPath(partialPoly(b, f), strokeP(col, 2.6));
      }
      drawBadgePct(c, Offset(cx, cy + r * 0.10), pct, vf * 0.86, p);
      return true;
    case 'benchmark_disc':
      c.drawCircle(Offset(cx, cy), r * 0.92, strokeP(p.track, 2.4));
      final tri = polyPath([Offset(cx, cy - r * 0.45), Offset(cx + r * 0.45, cy + r * 0.38), Offset(cx - r * 0.45, cy + r * 0.38)]);
      c.drawPath(tri, strokeP(pct != null ? col : p.track, 1.8));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.92), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.6));
      drawBadgePct(c, Offset(cx, cy + r * 0.08), pct, vf * 0.86, p);
      return true;

    // --- studio_synth side (12) ---
    case 'eurorack_knob':
      const start = 135.0;
      const sweep = 270.0;
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(start), d2r(sweep), false, strokeP(p.track, 2.6));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: r * 0.94), d2r(start), d2r(sweep * f), false, strokeP(col, 2.8));
      }
      c.drawCircle(Offset(cx, cy), r * 0.60, Paint()..color = p.bgControl);
      c.drawCircle(Offset(cx, cy), r * 0.60, strokeP(p.border, 1.2));
      final a = d2r(start + sweep * f);
      c.drawLine(Offset(cx + r * 0.16 * math.cos(a), cy + r * 0.16 * math.sin(a)), Offset(cx + r * 0.56 * math.cos(a), cy + r * 0.56 * math.sin(a)), strokeP(pct != null ? col : p.fgMuted, 2.2));
      drawGaugeText(c, valTxt, Offset(cx, cy + r * 0.82), vf * 0.82, valFg);
      return true;
    case 'adsr_envelope':
      final box = Rect.fromCenter(center: Offset(cx, cy), width: r * 1.9, height: r * 1.35);
      drawRRectStroke(c, box.left, box.top, box.width, box.height, 4.0, strokeP(p.track, 1.2));
      final env = [
        Offset(box.left + 2, box.bottom - 2),
        Offset(box.left + box.width * 0.24, box.top + 3),
        Offset(box.left + box.width * 0.45, box.top + box.height * 0.40),
        Offset(box.left + box.width * 0.74, box.top + box.height * 0.40),
        Offset(box.right - 2, box.bottom - 2),
      ];
      c.drawPath(polyPath(env, close: false), strokeP(p.track, 1.4));
      if (pct != null && f > 0) c.drawPath(partialPoly(env, f), strokeP(col, 2.2));
      drawBadgePct(c, Offset(cx, cy + r * 0.20), pct, vf * 0.86, p);
      return true;
    case 'osc_sine_scope':
      c.drawCircle(Offset(cx, cy), r * 0.94, strokeP(p.track, 1.6));
      final wave = Path();
      for (var i = 0; i <= 20; i++) {
        final t = i / 20;
        final x = cx - r * 0.75 + r * 1.50 * t;
        final y = cy - math.sin(t * math.pi * 2) * r * (0.20 + 0.42 * f);
        if (i == 0) {
          wave.moveTo(x, y);
        } else {
          wave.lineTo(x, y);
        }
      }
      c.drawPath(wave, strokeP(pct != null ? col : p.track, 2.0));
      drawBadgePct(c, Offset(cx, cy + r * 0.42), pct, vf * 0.86, p);
      return true;
    case 'osc_saw_scope':
      drawRRectStroke(c, cx - r * 0.92, cy - r * 0.70, r * 1.84, r * 1.40, 4.0, strokeP(p.track, 1.3));
      final saw = [
        Offset(cx - r * 0.74, cy + r * 0.35),
        Offset(cx - r * 0.22, cy - r * 0.38),
        Offset(cx - r * 0.22, cy + r * 0.35),
        Offset(cx + r * 0.30, cy - r * 0.38),
        Offset(cx + r * 0.30, cy + r * 0.35),
        Offset(cx + r * 0.74, cy - r * 0.28),
      ];
      c.drawPath(polyPath(saw, close: false), strokeP(p.track, 1.3));
      if (pct != null && f > 0) c.drawPath(partialPoly(saw, f), strokeP(col, 2.1));
      drawBadgePct(c, Offset(cx, cy + r * 0.34), pct, vf * 0.84, p);
      return true;
    case 'filter_cutoff':
      final box = Rect.fromCenter(center: Offset(cx, cy), width: r * 1.85, height: r * 1.35);
      drawRRectStroke(c, box.left, box.top, box.width, box.height, 4.0, strokeP(p.track, 1.2));
      final cutX = box.left + 4 + (box.width - 8) * f;
      final curve = Path()
        ..moveTo(box.left + 2, box.top + box.height * 0.48)
        ..lineTo(math.max(box.left + 2, cutX - 5), box.top + box.height * 0.48)
        ..quadraticBezierTo(cutX, box.top + 2, cutX + 4, box.bottom - 2);
      c.drawPath(curve, strokeP(pct != null ? col : p.track, 2.1));
      drawBadgePct(c, Offset(cx, cy + r * 0.26), pct, vf * 0.84, p);
      return true;
    case 'lfo_phase_wheel':
      c.drawCircle(Offset(cx, cy), r * 0.88, strokeP(p.track, 2.0));
      c.drawLine(Offset(cx - r * 0.88, cy), Offset(cx + r * 0.88, cy), strokeP(p.track, 0.9));
      if (pct != null) {
        final a = -math.pi / 2 + math.pi * 2 * f;
        final pt = Offset(cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a));
        c.drawLine(Offset(cx, cy), pt, strokeP(col, 1.8));
        c.drawCircle(pt, 3.0, cp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'turntable_platter':
      c.drawCircle(Offset(cx - r * 0.10, cy), r * 0.78, strokeP(p.track, 2.2));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx - r * 0.10, cy), radius: r * 0.78), -math.pi / 2, math.pi * 2 * f, false, strokeP(col, 2.6));
      }
      final pivot = Offset(cx + r * 0.82, cy - r * 0.65);
      c.drawCircle(pivot, 2.4, Paint()..color = p.fgMuted);
      c.drawLine(pivot, Offset(cx + r * 0.42, cy + r * (0.1 + 0.45 * f)), strokeP(pct != null ? col : p.fgMuted, 1.8));
      drawBadgePct(c, Offset(cx - r * 0.10, cy), pct, vf * 0.86, p);
      return true;
    case 'drum_pad_2x2':
      final s = r * 0.78;
      final lit = pct == null ? 0 : (f * 4).ceil();
      for (var i = 0; i < 4; i++) {
        final gx = (i % 2) == 0 ? cx - s - 1.5 : cx + 1.5;
        final gy = (i ~/ 2) == 0 ? cy - s - 1.5 : cy + 1.5;
        drawRRectFill(c, gx, gy, s, s, 3.0, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.86, p);
      return true;
    case 'tube_amp_glow':
      final bulb = RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(cx, cy - r * 0.08), width: r * 1.10, height: r * 1.55), Radius.circular(r * 0.55));
      drawClippedShapeVertical(c, Path()..addRRect(bulb), cx - r, cx + r, cy - r * 0.85, cy + r * 0.70, pct == null ? 0 : f, col.withValues(alpha: 0.75), tp, p.fgMuted);
      c.drawLine(Offset(cx - r * 0.25, cy + r * 0.72), Offset(cx - r * 0.25, cy + r * 0.94), strokeP(p.fgMuted, 1.6));
      c.drawLine(Offset(cx + r * 0.25, cy + r * 0.72), Offset(cx + r * 0.25, cy + r * 0.94), strokeP(p.fgMuted, 1.6));
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.88, p);
      return true;
    case 'pitch_wheel_v':
      drawRRectStroke(c, cx - r * 0.42, cy - r * 0.88, r * 0.84, r * 1.76, 5.0, strokeP(p.track, 1.4));
      final py = cy + r * 0.70 - r * 1.40 * f;
      drawRRectFill(c, cx - r * 0.34, py - 2.6, r * 0.68, 5.2, 2.0, pct != null ? cp : tp);
      drawBadgePct(c, Offset(cx, cy + r * 0.34), pct, vf * 0.84, p);
      return true;
    case 'patch_bay_hex':
      final lit = pct == null ? 0 : (f * 6).round();
      for (var i = 0; i < 6; i++) {
        final gx = cx + ((i % 3) - 1) * r * 0.68;
        final gy = cy + ((i ~/ 3) == 0 ? -r * 0.38 : r * 0.38);
        c.drawPath(hexPath(Offset(gx, gy), r * 0.26), strokeP(pct != null && i < lit ? col : p.track, 1.8));
        c.drawCircle(Offset(gx, gy), 1.8, pct != null && i < lit ? cp : tp);
      }
      drawBadgePct(c, Offset(cx, cy), pct, vf * 0.84, p);
      return true;
    case 'stroboscope_ring':
      const n = 16;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * (math.pi * 2 / n);
        c.drawCircle(Offset(cx + r * 0.88 * math.cos(a), cy + r * 0.88 * math.sin(a)), i.isEven ? 2.1 : 1.3, pct != null && i < lit ? cp : tp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf, valFg);
      return true;
  }
  return false;
}
