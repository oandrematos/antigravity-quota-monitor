import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 1 (51 estilos): aviation (13), automotive (12), time (13), rpg (13).
bool paintWave1Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    case 'airspeed_tape':
      final bh = math.min(h - 2.0, 9.5);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, by, math.max(2.0, w * f), bh, 2, cp);
      for (var i = 1; i < 10; i++) {
        final tx = w * (i / 10);
        c.drawLine(Offset(tx, by), Offset(tx, by + bh * (i == 5 ? 0.58 : 0.34)), strokeP(p.bgCard.withValues(alpha: 0.78), 1));
      }
      final mx = w / 2;
      c.drawPath(polyPath([Offset(mx - 2.6, by - 2), Offset(mx + 2.6, by - 2), Offset(mx, by + 1.4)]), Paint()..color = p.fg);
      return true;
    case 'runway_lights':
      const n = 6;
      final step = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final lw = math.max(3.0, step * (0.36 + 0.34 * (i / (n - 1))));
        final lh = math.max(3.5, math.min(h - 2.0, 4.0 + 5.0 * (i / (n - 1))));
        drawRRectFill(c, step * (i + 0.5) - lw / 2, cy - lh / 2, lw, lh, lh * 0.35, (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'mach_chevron':
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.track, 2.4));
      if (pct != null) {
        final px = math.max(5.0, w * f);
        c.drawLine(Offset(0, cy), Offset(px, cy), strokeP(col, 2.4));
        for (final off in [0.0, 4.2]) {
          final tx = math.max(3.0, px - off);
          c.drawPath(polyPath([Offset(tx - 4.2, cy - 4.2), Offset(tx, cy), Offset(tx - 4.2, cy + 4.2)], close: false), strokeP(col.withValues(alpha: off == 0 ? 1.0 : 0.55), 1.8));
        }
      }
      return true;
    case 'fuel_tank_wing':
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      final shape = polyPath([Offset(0, by), Offset(w, by + bh * 0.28), Offset(w, by + bh * 0.72), Offset(0, by + bh)]);
      drawClippedShapeHorizontal(c, shape, 0, by, w, bh, pct == null ? 0 : f, col, tp, p.fgMuted.withValues(alpha: 0.4));
      for (var i = 1; i <= 3; i++) {
        final rx = w * (i / 4);
        c.drawLine(Offset(rx, by), Offset(rx, by + bh), strokeP(p.bgCard.withValues(alpha: 0.72), 1));
      }
      return true;
    case 'flight_level_steps':
      final bot = h - 2.0;
      const top = 2.0;
      const n = 5;
      final sw = w / n;
      final pts = <Offset>[Offset(0, bot)];
      for (var i = 0; i < n; i++) {
        final yy = bot - (bot - top) * ((i + 1) / n);
        pts.add(Offset(i * sw, yy));
        pts.add(Offset((i + 1) * sw, yy));
      }
      pts.add(Offset(w, bot));
      drawClippedShapeHorizontal(c, polyPath(pts), 0, top, w, bot - top, pct == null ? 0 : f, col, tp, null);
      c.drawPath(polyPath(pts.sublist(1, pts.length - 1), close: false), strokeP(p.fg.withValues(alpha: 0.4), 1.2));
      return true;
    case 'compass_bar_h':
      final by = h * 0.65;
      const bh = 4.2;
      drawRRectFill(c, 0, by - bh / 2, w, bh, 2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, by - bh / 2, math.max(2.0, w * f), bh, 2, cp);
      for (var i = 0; i <= 8; i++) {
        final tx = w * (i / 8);
        c.drawLine(Offset(tx, by - bh / 2 - (i % 4 == 0 ? 4.8 : 2.6)), Offset(tx, by - bh / 2), strokeP(p.fgMuted.withValues(alpha: i % 4 == 0 ? 0.7 : 0.4), i % 4 == 0 ? 1.2 : 0.8));
      }
      if (pct != null) {
        final px = (w * f).clamp(3.0, math.max(3.0, w - 3.0)).toDouble();
        c.drawPath(polyPath([Offset(px - 3, by - bh / 2 - 4.2), Offset(px + 3, by - bh / 2 - 4.2), Offset(px, by - bh / 2)]), cp);
      }
      return true;
    case 'gear_shift_leds':
      const n = 8;
      final step = w / n;
      final r = math.min(step * 0.36, 3.6);
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final lx = step * (i + 0.5);
        final ly = cy - 1.6 * math.sin(math.pi * i / (n - 1));
        if (pct != null && i < lit) {
          c.drawCircle(Offset(lx, ly), r, Paint()..color = i >= 6 ? p.crit : (i >= 4 ? p.warn : p.ok));
        } else {
          c.drawCircle(Offset(lx, ly), r, tp);
          c.drawCircle(Offset(lx, ly), r, strokeP(p.fgMuted.withValues(alpha: 0.3), 0.8));
        }
      }
      return true;
    case 'odometer_drum':
      const n = 4;
      const gap = 2.0;
      final dw = (w - gap * (n - 1)) / n;
      final dh = math.min(h - 2.0, 10.5);
      final by = (h - dh) / 2;
      for (var i = 0; i < n; i++) {
        final ox = i * (dw + gap);
        drawRRectFill(c, ox, by, dw, dh, 1.8, tp);
        final part = (f * n - i).clamp(0.0, 1.0);
        if (pct != null && part > 0) {
          c.save();
          c.clipRRect(RRect.fromRectAndRadius(Rect.fromLTWH(ox, by, dw, dh), const Radius.circular(1.8)));
          c.drawRect(Rect.fromLTWH(ox, by + dh - dh * part, dw, dh * part), cp);
          c.restore();
        }
        drawRRectStroke(c, ox, by, dw, dh, 1.8, strokeP(p.fgMuted.withValues(alpha: 0.35), 0.8));
        c.drawLine(Offset(ox + 1, by + dh / 2), Offset(ox + dw - 1, by + dh / 2), strokeP(p.bgCard.withValues(alpha: 0.45), 0.8));
      }
      return true;
    case 'race_track_oval':
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      final r = bh / 2;
      drawRRectStroke(c, 1.5, by + 1.5, w - 3.0, bh - 3.0, r - 1.5, strokeP(p.track, 2.6));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, math.max(3.0, w * f), h));
        drawRRectStroke(c, 1.5, by + 1.5, w - 3.0, bh - 3.0, r - 1.5, strokeP(col, 2.8));
        c.restore();
      }
      c.drawLine(Offset(r + 1, by), Offset(r + 1, by + bh), strokeP(p.fg, 1.4));
      return true;
    case 'checkered_bar':
      const cols = 10, rows = 2;
      final cw = w / cols;
      final ch = math.min(h - 2.0, 9.6) / rows;
      final by = (h - ch * rows) / 2;
      final lit = pct == null ? 0 : (f * cols).round();
      for (var ci = 0; ci < cols; ci++) {
        for (var ri = 0; ri < rows; ri++) {
          final alt = (ci + ri).isEven;
          final pc = (pct != null && ci < lit)
              ? col.withValues(alpha: alt ? 1.0 : 0.45)
              : p.track.withValues(alpha: alt ? 0.9 : 0.35);
          c.drawRect(Rect.fromLTWH(ci * cw + 0.3, by + ri * ch + 0.3, cw - 0.6, ch - 0.6), Paint()..color = pc);
        }
      }
      return true;
    case 'rpm_curve_bar':
      final bot = h - 2.0;
      final shape = polyPath([Offset(0, bot - 3), Offset(w * 0.5, bot - 5.5), Offset(w, bot - math.min(h - 3.0, 10.5)), Offset(w, bot), Offset(0, bot)]);
      drawClippedShapeHorizontal(c, shape, 0, 0, w, h, pct == null ? 0 : f, col, tp, null);
      return true;
    case 'timeline_dots':
      const n = 5;
      c.drawLine(Offset(4, cy), Offset(w - 4, cy), strokeP(p.track, 1.6));
      if (pct != null && f > 0) c.drawLine(Offset(4, cy), Offset(4 + (w - 8) * f, cy), strokeP(col, 1.8));
      for (var i = 0; i < n; i++) {
        final px = 4 + (w - 8) * (i / (n - 1));
        final active = pct != null && f >= (i / (n - 1)) - 0.05;
        c.drawCircle(Offset(px, cy), active ? 3.0 : 2.4, Paint()..color = active ? col : p.bgCard);
        if (!active) c.drawCircle(Offset(px, cy), 2.4, strokeP(p.fgMuted.withValues(alpha: 0.45), 1.0));
      }
      return true;
    case 'sand_bar_h':
      final bh = math.min(h - 2.0, 9.5);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, bh / 2, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, w, bh), Radius.circular(bh / 2)));
        final fx = w * f;
        c.drawPath(polyPath([Offset(0, by), Offset(math.max(0.0, fx - 4), by), Offset(math.min(w, fx + 4), by + bh), Offset(0, by + bh)]), cp);
        c.restore();
      }
      return true;
    case 'sun_path_arc':
      final bot = h - 2.0;
      const top = 3.0;
      c.drawLine(Offset(0, bot), Offset(w, bot), strokeP(p.fgMuted.withValues(alpha: 0.45), 1));
      final curve = Path()
        ..moveTo(2, bot)
        ..cubicTo(w * 0.25, top, w * 0.75, top, w - 2, bot);
      c.drawPath(curve, strokeP(p.track, 1.6));
      if (pct != null) {
        Offset bz(double u) {
          final mu = 1.0 - u;
          final p0 = Offset(2, bot), p1 = Offset(w * 0.25, top), p2 = Offset(w * 0.75, top), p3 = Offset(w - 2, bot);
          return Offset(
            mu * mu * mu * p0.dx + 3 * mu * mu * u * p1.dx + 3 * mu * u * u * p2.dx + u * u * u * p3.dx,
            mu * mu * mu * p0.dy + 3 * mu * mu * u * p1.dy + 3 * mu * u * u * p2.dy + u * u * u * p3.dy,
          );
        }
        final pts = List.generate(17, (k) => bz(f * k / 16));
        c.drawPath(polyPath(pts, close: false), strokeP(col, 1.8));
        c.drawCircle(pts.last, 2.8, cp);
      }
      return true;
    case 'countdown_block':
      const ws = [12.0, 10.0, 8.0, 6.0, 5.0, 4.0];
      const tot = 45.0;
      const gap = 1.6;
      final avail = w - gap * (ws.length - 1);
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      final lit = pct == null ? 0 : (f * ws.length).round();
      var cur = 0.0;
      for (var i = 0; i < ws.length; i++) {
        final sw = avail * (ws[i] / tot);
        drawRRectFill(c, cur, by, sw, bh, 1.5, (pct != null && i < lit) ? cp : tp);
        cur += sw + gap;
      }
      return true;
    case 'hp_bevel_bar':
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      final shape = polyPath([const Offset(3.5, 0) + Offset(0, by), Offset(w, by), Offset(w - 3.5, by + bh), Offset(0, by + bh)]);
      c.drawPath(shape, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipPath(shape);
        final fw = math.max(3.0, w * f);
        c.drawRect(Rect.fromLTWH(0, by, fw, bh), cp);
        c.drawRect(Rect.fromLTWH(0, by, fw, bh * 0.36), Paint()..color = Colors.white.withValues(alpha: 0.25));
        c.restore();
      }
      c.drawPath(shape, strokeP(p.fg.withValues(alpha: 0.36), 1));
      return true;
    case 'hearts_row':
      const n = 5;
      final step = w / n;
      final s = math.min(math.min(step * 0.88, h - 1.0), 10.5);
      final tot = pct == null ? 0.0 : f * n;
      for (var i = 0; i < n; i++) {
        final hc = Offset(step * (i + 0.5), cy);
        final hp = heartPathAt(hc, s);
        c.drawPath(hp, tp);
        final part = (tot - i).clamp(0.0, 1.0);
        if (part > 0) {
          c.save();
          c.clipRect(Rect.fromLTWH(hc.dx - s * 0.65, hc.dy - s * 0.65, s * 1.3 * part, s * 1.3));
          c.drawPath(hp, cp);
          c.restore();
        }
      }
      return true;
    case 'xp_diamond_bar':
      c.drawLine(Offset(3, cy - 1.5), Offset(w - 3, cy - 1.5), strokeP(p.track, 1.2));
      c.drawLine(Offset(3, cy + 1.5), Offset(w - 3, cy + 1.5), strokeP(p.track, 1.2));
      for (final ex in [2.5, w - 2.5]) {
        c.drawPath(polyPath([Offset(ex, cy - 2.8), Offset(ex + 2.8, cy), Offset(ex, cy + 2.8), Offset(ex - 2.8, cy)]), Paint()..color = p.fgMuted.withValues(alpha: 0.5));
      }
      if (pct != null) {
        final px = 4.0 + (w - 8.0) * f;
        c.drawLine(Offset(3, cy), Offset(px, cy), strokeP(col, 2.2));
        c.drawPath(polyPath([Offset(px, cy - 4.8), Offset(px + 4.8, cy), Offset(px, cy + 4.8), Offset(px - 4.8, cy)]), cp);
      }
      return true;
    case 'energy_cells_3':
      const n = 3;
      const gap = 2.6;
      final cw = (w - gap * (n - 1)) / n;
      final bh = math.min(h - 2.0, 10.0);
      final by = (h - bh) / 2;
      final tot = pct == null ? 0.0 : f * n;
      for (var i = 0; i < n; i++) {
        final ox = i * (cw + gap);
        drawRRectFill(c, ox, by, cw, bh, 2.2, tp);
        final part = (tot - i).clamp(0.0, 1.0);
        if (part > 0) drawRRectFill(c, ox + 1, by + 1, math.max(2.0, (cw - 2) * part), bh - 2, 1.5, cp);
        drawRRectStroke(c, ox, by, cw, bh, 2.2, strokeP(p.fgMuted.withValues(alpha: 0.4), 1));
      }
      return true;
    case 'shield_pip_bar':
      const n = 5;
      final step = w / n;
      final sw = math.min(step * 0.78, 9.5);
      final sh = math.min(h - 1.0, 11.0);
      final tot = pct == null ? 0.0 : f * n;
      for (var i = 0; i < n; i++) {
        final sc = Offset(step * (i + 0.5), cy);
        final sp = shieldPathAt(sc, sw, sh);
        c.drawPath(sp, tp);
        final part = (tot - i).clamp(0.0, 1.0);
        if (part > 0) {
          c.save();
          c.clipRect(Rect.fromLTWH(sc.dx - sw, sc.dy - sh, sw * 2 * part, sh * 2));
          c.drawPath(sp, cp);
          c.restore();
        }
      }
      return true;
    case 'boss_bar_ornate':
      final bh = math.min(h - 3.0, 8.5);
      const tip = 4.5;
      final shape = polyPath([Offset(0, cy), Offset(tip, cy - bh / 2), Offset(w - tip, cy - bh / 2), Offset(w, cy), Offset(w - tip, cy + bh / 2), Offset(tip, cy + bh / 2)]);
      drawClippedShapeHorizontal(c, shape, 0, cy - bh / 2, w, bh, pct == null ? 0 : f, col, tp, p.fg.withValues(alpha: 0.45));
      return true;
    case 'ammo_mag':
      const n = 8;
      final step = w / n;
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final ox = i * step + 1.0;
        final bw = math.max(2.2, step - 2.2);
        c.drawPath(polyPath([Offset(ox + 1.4, by), Offset(ox + bw, by + 2), Offset(ox + bw - 1.4, by + bh), Offset(ox, by + bh)]), (pct != null && i < lit) ? cp : tp);
      }
      return true;
  }
  return false;
}

bool paintWave1Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
  final w = sz.width;
  final h = sz.height;
  final cx = w / 2;
  final cy = h / 2;
  final r = math.min(w, h) * 0.42;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;
  final valTxt = fmtPctGauge(pct);
  final valFg = pct == null ? p.fgMuted : p.fg;
  final vf = compact ? 7.8 : 10.0;
  final topFs = compact ? 7.8 : 9.8;

  switch (style) {
    case 'altimeter':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, Paint()..color = p.track.withValues(alpha: 0.55));
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.fgMuted.withValues(alpha: 0.4), 1.2));
      for (var i = 0; i < 10; i++) {
        final a = -math.pi / 2 + i * 2 * math.pi / 10;
        final r0 = pr - (i % 5 == 0 ? 3.8 : 2.2);
        c.drawLine(Offset(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), Offset(cx + (pr - 0.5) * math.cos(a), cy + (pr - 0.5) * math.sin(a)), strokeP(p.fgMuted, i % 5 == 0 ? 1.3 : 0.8));
      }
      if (pct != null) {
        final aT = -math.pi / 2 + 2 * math.pi * f;
        c.drawLine(Offset(cx, cy), Offset(cx + pr * 0.52 * math.cos(aT), cy + pr * 0.52 * math.sin(aT)), strokeP(col, compact ? 2.2 : 3.0));
        final aO = -math.pi / 2 + 2 * math.pi * ((f * 10) % 1);
        c.drawLine(Offset(cx, cy), Offset(cx + pr * 0.78 * math.cos(aO), cy + pr * 0.78 * math.sin(aO)), strokeP(p.fg, 1.2));
      }
      c.drawCircle(Offset(cx, cy), 1.8, Paint()..color = p.fg);
      drawBadgePct(c, Offset(cx, cy + pr * 0.42), pct, compact ? 6.6 : 8.5, p);
      return true;
    case 'attitude_horizon':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipPath(Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: pr - 0.8)));
        c.translate(cx, cy + pr - 2 * pr * f);
        c.rotate((f - 0.5) * 0.25);
        c.drawRect(Rect.fromLTWH(-pr * 2, 0, pr * 4, pr * 3), Paint()..color = col.withValues(alpha: 0.82));
        c.restore();
      }
      c.drawLine(Offset(cx - pr * 0.72, cy), Offset(cx - pr * 0.28, cy), strokeP(p.fg, 1.4));
      c.drawLine(Offset(cx + pr * 0.28, cy), Offset(cx + pr * 0.72, cy), strokeP(p.fg, 1.4));
      c.drawCircle(Offset(cx, cy), pr, strokeP(pct == null ? p.fgSec : col, 1.2));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.8 : 8.8, p);
      return true;
    case 'heading_bug':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.track, compact ? 2.2 : 3.0));
      if (pct != null) {
        final a = -math.pi / 2 + 2 * math.pi * f;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr), -math.pi / 2, 2 * math.pi * f, false, strokeP(col, compact ? 2.4 : 3.2));
        final b = Offset(cx + (pr + 2) * math.cos(a), cy + (pr + 2) * math.sin(a));
        final p1 = Offset(cx + (pr - 2) * math.cos(a), cy + (pr - 2) * math.sin(a));
        final perp = a + math.pi / 2;
        c.drawPath(polyPath([p1, Offset(b.dx + 2.8 * math.cos(perp), b.dy + 2.8 * math.sin(perp)), Offset(b.dx - 2.8 * math.cos(perp), b.dy - 2.8 * math.sin(perp))]), cp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'vario_needle':
      final pc = Offset(cx - r * 0.35, cy);
      final pr = r * 1.15;
      final a0 = d2r(-70), a1 = d2r(70);
      c.drawArc(Rect.fromCircle(center: pc, radius: pr), a0, a1 - a0, false, strokeP(p.track, compact ? 2.8 : 3.8));
      if (pct != null) {
        final ang = a1 - (a1 - a0) * f;
        c.drawArc(Rect.fromCircle(center: pc, radius: pr), ang, a1 - ang, false, strokeP(col, compact ? 2.8 : 3.8));
        c.drawLine(pc, Offset(pc.dx + pr * 0.92 * math.cos(ang), pc.dy + pr * 0.92 * math.sin(ang)), strokeP(p.fg, 1.6));
      }
      drawBadgePct(c, Offset(cx - 2, cy), pct, compact ? 6.6 : 8.6, p);
      return true;
    case 'prop_blade':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, Paint()..color = p.track.withValues(alpha: 0.45));
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr), -math.pi / 2, 2 * math.pi * f, false, strokeP(col, compact ? 2.2 : 3.0));
      }
      for (var i = 0; i < 3; i++) {
        c.save();
        c.translate(cx, cy);
        c.rotate(-math.pi / 2 + i * 2 * math.pi / 3);
        drawRRectFill(c, -2, -pr * 0.9, 4, pr * 0.72, 2, Paint()..color = (pct != null && f >= (i + 0.5) / 3 ? col : p.fgSec).withValues(alpha: 0.72));
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.5 : 8.6, p);
      return true;
    case 'glide_slope':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final pr = r * 0.95;
      c.drawLine(Offset(cx - pr, cy2), Offset(cx + pr, cy2), strokeP(p.fgMuted.withValues(alpha: 0.4), 1));
      c.drawLine(Offset(cx, cy2 - pr * 0.7), Offset(cx, cy2 + pr * 0.7), strokeP(p.fgMuted.withValues(alpha: 0.4), 1));
      for (final i in [-2, -1, 1, 2]) {
        c.drawCircle(Offset(cx, cy2 + i * pr * 0.28), 1.3, Paint()..color = p.fgMuted.withValues(alpha: 0.5));
      }
      if (pct != null) {
        final dy = cy2 + pr * 0.58 * (1 - 2 * f);
        final d = compact ? 4.2 : 5.4;
        c.drawPath(polyPath([Offset(cx, dy - d), Offset(cx + d, dy), Offset(cx, dy + d), Offset(cx - d, dy)]), cp);
      }
      return true;
    case 'beacon_strobe':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final pr = r * 0.85;
      final lit = (pct != null && pct > 0) ? (f * 4).ceil() : 0;
      for (var i = 1; i <= 4; i++) {
        c.drawCircle(Offset(cx, cy2), pr * (i / 4), strokeP(i <= lit ? col.withValues(alpha: 1.0 - 0.16 * i) : p.track, 1.2));
      }
      c.drawCircle(Offset(cx, cy2), 2.0, Paint()..color = pct == null ? p.fgMuted : col);
      return true;
    case 'tacho_redline':
      final pr = r + 0.5;
      final st = d2r(150), sp = d2r(240);
      final lw = compact ? 4.0 : 5.4;
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      c.drawArc(rect, st, sp, false, strokeP(p.track, lw, cap: StrokeCap.butt));
      c.drawArc(rect, st, sp * 0.20, false, strokeP(p.crit.withValues(alpha: 0.55), lw, cap: StrokeCap.butt));
      if (pct != null) {
        final a = st + sp * f;
        c.drawArc(rect, st, sp * f, false, strokeP(col, lw, cap: StrokeCap.butt));
        c.drawLine(Offset(cx, cy), Offset(cx + (pr - 2) * math.cos(a), cy + (pr - 2) * math.sin(a)), strokeP(p.fg, 1.5));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + (compact ? 6.5 : 9.5)), vf - 0.3, valFg);
      return true;
    case 'speedo_digital':
      final pr = r + 0.6;
      const segs = 9;
      final st = d2r(145), sp = d2r(250);
      final step = sp / segs;
      final gap = step * 0.22;
      final lit = pct == null ? 0 : (f * segs).round();
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      for (var i = 0; i < segs; i++) {
        final lw = (2.2 + 2.4 * (i / (segs - 1))) * (compact ? 1.0 : 1.3);
        c.drawArc(rect, st + i * step + gap / 2, step - gap, false, strokeP((pct != null && i < lit) ? col : p.track, lw, cap: StrokeCap.butt));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + 2), vf + 0.4, valFg);
      return true;
    case 'boost_turbo':
      final pr = r + 0.6;
      final st = d2r(165), sp = d2r(210);
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      c.drawArc(rect, st, sp, false, strokeP(p.track, compact ? 2.4 : 3.4));
      if (pct != null) {
        final a = st + sp * f;
        c.drawArc(rect, st, sp * f, false, strokeP(col, compact ? 2.4 : 3.4));
        c.drawLine(Offset(cx, cy), Offset(cx + (pr - 1) * math.cos(a), cy + (pr - 1) * math.sin(a)), strokeP(p.fg, 1.6));
        c.drawCircle(Offset(cx, cy), 2.2, cp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + (compact ? 7.5 : 10.5)), vf - 0.3, valFg);
      return true;
    case 'fuel_pump_dial':
      final pc = Offset(cx, h * 0.72);
      final pr = r * 1.05;
      final st = d2r(200), sp = d2r(140);
      final rect = Rect.fromCircle(center: pc, radius: pr);
      c.drawArc(rect, st, sp, false, strokeP(p.track, compact ? 2.6 : 3.6));
      if (pct != null) {
        final a = st + sp * f;
        c.drawArc(rect, st, sp * f, false, strokeP(col, compact ? 2.6 : 3.6));
        c.drawLine(pc, Offset(pc.dx + (pr - 1.5) * math.cos(a), pc.dy + (pr - 1.5) * math.sin(a)), strokeP(p.fg, 1.5));
      }
      drawGaugeText(c, 'E', Offset(cx - pr * 0.85, pc.dy - 2), compact ? 6.0 : 7.6, p.crit);
      drawGaugeText(c, 'F', Offset(cx + pr * 0.85, pc.dy - 2), compact ? 6.0 : 7.6, p.ok);
      drawGaugeText(c, valTxt, Offset(cx, pc.dy + 4.5), compact ? 7.4 : 9.4, valFg);
      return true;
    case 'nitro_bottle':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 13.0 : 18.0;
      final top = compact ? 15.0 : 19.0;
      final bot = h - 1;
      final bx = cx - bw / 2;
      c.drawLine(Offset(cx, top - 3.5), Offset(cx, top), strokeP(p.fgSec, 1.4));
      c.drawLine(Offset(cx - 4, top - 3.5), Offset(cx + 4, top - 3.5), strokeP(p.fgSec, 1.4));
      drawClippedShapeVertical(c, Path()..addRRect(RRect.fromRectAndRadius(Rect.fromLTWH(bx, top, bw, bot - top), Radius.circular(bw * 0.42))), bx, bx + bw, top, bot, pct == null ? 0 : f, col, tp, p.fgSec.withValues(alpha: 0.6));
      return true;
    case 'brake_caliper':
      final pr = r + 0.5;
      final lw = compact ? 4.4 : 6.0;
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.track, lw, cap: StrokeCap.butt));
      if (pct != null && f > 0) c.drawArc(rect, -math.pi / 2, 2 * math.pi * f, false, strokeP(col, lw, cap: StrokeCap.butt));
      for (var i = 0; i < 6; i++) {
        final a = i * math.pi / 3;
        c.drawCircle(Offset(cx + pr * math.cos(a), cy + pr * math.sin(a)), 0.9, Paint()..color = p.bgCard);
      }
      c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr + 0.5), -0.55, 1.1, false, strokeP(p.fg.withValues(alpha: 0.35), lw + 2.2, cap: StrokeCap.butt));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'pit_lane_board':
      final bw = compact ? 38.0 : 50.0;
      final bh = compact ? 24.0 : 32.0;
      final top = (h - bh) / 2;
      final x0 = cx - bw / 2;
      final shape = polyPath([Offset(x0 + 5, top), Offset(x0 + bw - 5, top), Offset(x0 + bw, top + 5), Offset(x0 + bw, top + bh), Offset(x0, top + bh), Offset(x0, top + 5)]);
      c.drawPath(shape, tp);
      c.drawPath(shape, strokeP(p.fgSec.withValues(alpha: 0.5), 1.1));
      drawRRectFill(c, x0 + 3, top + bh - 6, bw - 6, 3.6, 1.8, tp);
      if (pct != null && f > 0) drawRRectFill(c, x0 + 3, top + bh - 6, math.max(3.0, (bw - 6) * f), 3.6, 1.8, cp);
      drawGaugeText(c, valTxt, Offset(cx, top + bh * 0.42), compact ? 9.2 : 11.4, valFg);
      return true;
    case 'clock_analog':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, Paint()..color = p.track.withValues(alpha: 0.6));
      for (var i = 0; i < 12; i++) {
        final a = -math.pi / 2 + i * math.pi / 6;
        c.drawLine(Offset(cx + (pr - 2.6) * math.cos(a), cy + (pr - 2.6) * math.sin(a)), Offset(cx + (pr - 0.4) * math.cos(a), cy + (pr - 0.4) * math.sin(a)), strokeP(p.fgMuted, i % 3 == 0 ? 1.3 : 0.7));
      }
      if (pct != null && f > 0) {
        final a = -math.pi / 2 + 2 * math.pi * f;
        c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr - 0.8), -math.pi / 2, 2 * math.pi * f, true, Paint()..color = col.withValues(alpha: 0.35));
        c.drawLine(Offset(cx, cy), Offset(cx + pr * 0.75 * math.cos(a), cy + pr * 0.75 * math.sin(a)), strokeP(p.fg, 1.5));
      }
      drawBadgePct(c, Offset(cx, cy + pr * 0.35), pct, compact ? 6.5 : 8.4, p);
      return true;
    case 'stopwatch_crown':
      final pr = r;
      final cy2 = cy + 2;
      c.drawLine(Offset(cx, cy2 - pr), Offset(cx, cy2 - pr - 3), strokeP(p.fgSec, 1.8));
      c.drawLine(Offset(cx - 3.2, cy2 - pr - 3), Offset(cx + 3.2, cy2 - pr - 3), strokeP(p.fgSec, 1.8));
      c.drawCircle(Offset(cx, cy2), pr, strokeP(p.track, compact ? 2.8 : 3.8));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy2), radius: pr), -math.pi / 2, 2 * math.pi * f, false, strokeP(col, compact ? 2.8 : 3.8));
      drawGaugeText(c, valTxt, Offset(cx, cy2), vf - 0.6, valFg);
      return true;
    case 'sundial':
      final by = h * 0.74;
      final pr = r;
      c.drawArc(Rect.fromCircle(center: Offset(cx, by), radius: pr), math.pi, math.pi, true, tp);
      if (pct != null && f > 0) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, by), radius: pr), math.pi, math.pi * f, true, Paint()..color = col.withValues(alpha: 0.78));
        final a = math.pi + math.pi * f;
        c.drawLine(Offset(cx, by), Offset(cx + pr * 0.9 * math.cos(a), by + pr * 0.9 * math.sin(a)), strokeP(p.fg, 1.5));
      }
      c.drawLine(Offset(cx - pr - 2, by), Offset(cx + pr + 2, by), strokeP(p.fgSec, 1.4));
      drawGaugeText(c, valTxt, Offset(cx, by + 5.5), compact ? 7.2 : 9.2, valFg);
      return true;
    case 'flip_clock':
      final bw = compact ? 38.0 : 50.0;
      final bh = compact ? 24.0 : 32.0;
      final top = (h - bh) / 2;
      final x0 = cx - bw / 2;
      drawRRectFill(c, x0, top, bw, bh, 4, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipRRect(RRect.fromRectAndRadius(Rect.fromLTWH(x0, top, bw, bh), const Radius.circular(4)));
        c.drawRect(Rect.fromLTWH(x0, top, bw * f, bh), cp);
        c.drawRect(Rect.fromLTWH(x0, top, bw * f, bh / 2), Paint()..color = Colors.white.withValues(alpha: 0.14));
        c.restore();
      }
      c.drawLine(Offset(x0, top + bh / 2), Offset(x0 + bw, top + bh / 2), strokeP(p.bgCard, 1.6));
      drawBadgePct(c, Offset(cx, top + bh / 2), pct, compact ? 7.8 : 10.2, p);
      return true;
    case 'calendar_grid':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 30.0 : 40.0;
      final top = compact ? 12.0 : 15.0;
      final bh = h - top - 1;
      final x0 = cx - bw / 2;
      drawRRectFill(c, x0, top, bw, bh, 2.5, tp);
      drawRRectFill(c, x0, top, bw, compact ? 5.0 : 6.5, 2.0, Paint()..color = pct == null ? p.fgMuted : col);
      const cols = 5, rows = 3;
      final lit = pct == null ? 0 : (f * cols * rows).round();
      final gw = (bw - 4) / cols;
      final gh = (bh - (compact ? 7.0 : 8.5) - 2) / rows;
      final gy0 = top + (compact ? 6.5 : 8.0);
      final inactive = Paint()..color = p.bgCard.withValues(alpha: 0.65);
      for (var idx = 0; idx < cols * rows; idx++) {
        final ri = idx ~/ cols;
        final ci = idx % cols;
        c.drawRect(Rect.fromLTWH(x0 + 2 + ci * gw + 0.5, gy0 + ri * gh + 0.5, gw - 1, gh - 1), (pct != null && idx < lit) ? cp : inactive);
      }
      return true;
    case 'metronome':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.0 : 15.0;
      final bot = h - 1;
      final hwt = compact ? 5.5 : 7.5;
      final hwb = compact ? 12.0 : 16.0;
      final shape = polyPath([Offset(cx - hwt, top), Offset(cx + hwt, top), Offset(cx + hwb, bot), Offset(cx - hwb, bot)]);
      c.drawPath(shape, tp);
      c.drawPath(shape, strokeP(p.fgSec.withValues(alpha: 0.55), 1.1));
      final ang = d2r(-90 + (f - 0.5) * 70);
      final hl = (bot - top) * 0.9;
      c.drawLine(Offset(cx, bot - 2), Offset(cx + hl * math.cos(ang), bot - 2 + hl * math.sin(ang)), strokeP(pct == null ? p.fgMuted : col, 1.8));
      c.drawCircle(Offset(cx + hl * 0.65 * math.cos(ang), bot - 2 + hl * 0.65 * math.sin(ang)), 2.4, Paint()..color = p.fg);
      return true;
    case 'pocket_watch':
      final pr = r - 0.5;
      final cy2 = cy + 2;
      c.drawCircle(Offset(cx, cy2 - pr - 3.6), 2.8, strokeP(p.fgSec, 1.2));
      c.drawCircle(Offset(cx, cy2), pr + 1.5, strokeP(p.track, 1.3));
      c.drawCircle(Offset(cx, cy2), pr - 1.5, strokeP(p.track, compact ? 2.4 : 3.2));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy2), radius: pr - 1.5), -math.pi / 2, 2 * math.pi * f, false, strokeP(col, compact ? 2.4 : 3.2));
      drawGaugeText(c, valTxt, Offset(cx, cy2), vf - 0.7, valFg);
      return true;
    case 'ring_sectors_4':
      final pr = r + 0.6;
      final lw = compact ? 4.2 : 5.6;
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      final sp = d2r(78);
      for (var i = 0; i < 4; i++) {
        final a0 = -math.pi / 2 + i * (math.pi / 2) + d2r(6);
        c.drawArc(rect, a0, sp, false, strokeP(p.track, lw, cap: StrokeCap.butt));
        final part = (f * 4 - i).clamp(0.0, 1.0);
        if (pct != null && part > 0) c.drawArc(rect, a0, sp * part, false, strokeP(col, lw, cap: StrokeCap.butt));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'film_reel':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final pr = r * 0.86;
      c.drawCircle(Offset(cx, cy2), pr, tp);
      final lit = pct == null ? 0 : (f * 5).round();
      final inactive = Paint()..color = p.bgCard;
      for (var i = 0; i < 5; i++) {
        final a = -math.pi / 2 + i * 2 * math.pi / 5;
        c.drawCircle(Offset(cx + pr * 0.54 * math.cos(a), cy2 + pr * 0.54 * math.sin(a)), pr * 0.24, (pct != null && i < lit) ? cp : inactive);
      }
      c.drawCircle(Offset(cx, cy2), pr * 0.16, Paint()..color = p.fg);
      return true;
    case 'mana_flask':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final pr = compact ? 8.8 : 12.2;
      final bcy = h - pr - 1.5;
      drawRRectFill(c, cx - 3, bcy - pr - 4, 6, 3, 1, Paint()..color = p.fgSec);
      drawClippedShapeVertical(c, Path()..addOval(Rect.fromCircle(center: Offset(cx, bcy), radius: pr)), cx - pr, cx + pr, bcy - pr, bcy + pr, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'stamina_ring':
      final pr = r + 0.5;
      final lw = compact ? 4.8 : 6.6;
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.track, lw, cap: StrokeCap.butt));
      c.drawCircle(Offset(cx, cy), pr + lw / 2 + 1.2, strokeP(p.track, 1.0));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr), -math.pi / 2, 2 * math.pi * f, false, strokeP(col, lw, cap: StrokeCap.butt));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'dice_d20_outline':
      final pr = r + 1.0;
      final pts = List.generate(6, (i) {
        final a = -math.pi / 2 + i * math.pi / 3;
        return Offset(cx + pr * math.cos(a), cy + pr * math.sin(a));
      });
      drawClippedShapeVertical(c, polyPath(pts), cx - pr, cx + pr, cy - pr, cy + pr, pct == null ? 0 : f, col.withValues(alpha: 0.8), tp, pct == null ? p.fgSec : col);
      final inner = List.generate(3, (i) {
        final a = -math.pi / 2 + i * 2 * math.pi / 3;
        return Offset(cx + pr * 0.52 * math.cos(a), cy + pr * 0.52 * math.sin(a));
      });
      c.drawPath(polyPath(inner), strokeP(p.fg.withValues(alpha: 0.22), 0.8));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.6 : 8.6, p);
      return true;
    case 'quest_banner':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 18.0 : 25.0;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      c.drawLine(Offset(x0 - 2, top), Offset(x0 + bw + 2, top), strokeP(p.fgSec, 1.6));
      drawClippedShapeVertical(c, polyPath([Offset(x0, top), Offset(x0 + bw, top), Offset(x0 + bw, bot), Offset(cx, bot - 5), Offset(x0, bot)]), x0, x0 + bw, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'crosshair_hud':
      final pr = r + 0.8;
      final lw = compact ? 2.6 : 3.4;
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      for (var i = 0; i < 4; i++) {
        final a0 = -math.pi / 4 + i * math.pi / 2 - 0.42;
        c.drawArc(rect, a0, 0.84, false, strokeP(p.track, lw));
        final part = (f * 4 - i).clamp(0.0, 1.0);
        if (pct != null && part > 0) c.drawArc(rect, a0, 0.84 * part, false, strokeP(col, lw));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'coin_stack':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      const n = 6;
      final rx = compact ? 10.0 : 13.5;
      final ry = compact ? 2.6 : 3.4;
      final bot = h - 3.5;
      final dy = compact ? 3.0 : 4.4;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final rect = Rect.fromCenter(center: Offset(cx, bot - i * dy), width: rx * 2, height: ry * 2);
        c.drawOval(rect, (pct != null && i < lit) ? cp : tp);
        c.drawOval(rect, strokeP(p.bgCard.withValues(alpha: 0.7), 0.8));
      }
      return true;
  }
  return false;
}
