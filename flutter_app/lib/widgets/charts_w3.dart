import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 3 (49 estilos): editorial (12), architecture (12), audio (12), space (13).
bool paintWave3Row(Canvas c, Size sz, String style, double? pct, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final f = clampFrac(pct);
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    case 'swiss_rule':
      c.drawRect(Rect.fromLTWH(0, cy - 0.75, w, 1.5), tp);
      if (pct != null && f > 0) c.drawRect(Rect.fromLTWH(0, cy - 3.0, math.max(2.0, w * f), 6.0), cp);
      return true;
    case 'fraction_bar':
      final bh = math.min(h - 2.0, 8.5);
      final by = (h - bh) / 2;
      c.drawRect(Rect.fromLTWH(0, by, w, bh), tp);
      if (pct != null && f > 0) c.drawRect(Rect.fromLTWH(0, by, math.max(2.0, w * f), bh), cp);
      for (final q in [0.25, 0.50, 0.75]) {
        c.drawLine(Offset(w * q, by - 0.5), Offset(w * q, by + bh + 0.5), strokeP(p.bgCard, 1.6));
      }
      return true;
    case 'baseline_underscore':
      final bot = h - 2.0;
      c.drawRect(Rect.fromLTWH(0, bot - 1.0, w, 1.0), tp);
      if (pct != null && f > 0) c.drawRect(Rect.fromLTWH(0, bot - 4.5, math.max(3.0, w * f), 4.5), cp);
      return true;
    case 'ledger_dots':
      const n = 12;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final px = 2 + (w - 4) * (i / (n - 1));
        if (pct != null && i < lit) {
          c.drawRect(Rect.fromLTWH(px - 2.2, cy - 1.2, 4.4, 2.4), cp);
        } else {
          c.drawCircle(Offset(px, cy), 1.3, tp);
        }
      }
      return true;
    case 'tab_pill_index':
      const n = 5;
      const gap = 1.6;
      final tw = (w - gap * (n - 1)) / n;
      final bot = h - 2.0;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final on = pct != null && i < lit;
        final th = on ? 6.5 : 4.2;
        final ox = i * (tw + gap);
        c.drawPath(polyPath([Offset(ox, bot), Offset(ox, bot - th + 1.5), Offset(ox + 1.5, bot - th), Offset(ox + tw - 1.5, bot - th), Offset(ox + tw, bot - th + 1.5), Offset(ox + tw, bot)]), on ? cp : tp);
      }
      return true;
    case 'trapezoid_bar':
      final bh = math.min(h - 2.0, 9.5);
      final by = (h - bh) / 2;
      final shape = polyPath([Offset(0, by), Offset(w - 6, by), Offset(w, by + bh), Offset(0, by + bh)]);
      drawClippedShapeHorizontal(c, shape, 0, by, w, bh, pct == null ? 0 : f, col, tp, null);
      return true;
    case 'bridge_truss':
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      const n = 6;
      final sw = w / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final ox = i * sw;
        final sp = strokeP((pct != null && i < lit) ? col : p.track, 1.2);
        c.drawLine(Offset(ox, by), Offset(ox + sw, by), sp);
        c.drawLine(Offset(ox, by + bh), Offset(ox + sw, by + bh), sp);
        c.drawLine(Offset(ox, by), Offset(ox + sw, by + bh), sp);
        c.drawLine(Offset(ox + sw, by), Offset(ox, by + bh), sp);
      }
      return true;
    case 'ribbon_fold':
      final bh = math.min(h - 2.0, 8.5);
      final by = (h - bh) / 2;
      c.drawRect(Rect.fromLTWH(0, by, w, bh), tp);
      if (pct != null && f > 0) {
        final fx = math.max(3.0, w * f);
        c.drawRect(Rect.fromLTWH(0, by, fx, bh), cp);
        c.drawPath(polyPath([Offset(fx - 3, by), Offset(fx, by - 2.4), Offset(fx, by + bh), Offset(fx - 3, by + bh)]), Paint()..color = col.withValues(alpha: 0.55));
      }
      return true;
    case 'waveform_pos':
      const hs = [0.35, 0.65, 0.90, 0.50, 0.78, 1.0, 0.60, 0.85, 0.42, 0.95, 0.70, 0.55, 0.82, 0.40];
      final step = w / hs.length;
      final lit = pct == null ? 0 : (f * hs.length).round();
      for (var i = 0; i < hs.length; i++) {
        final bh = math.max(2.5, (h - 2.0) * hs[i]);
        drawRRectFill(c, i * step + 0.5, cy - bh / 2, math.max(1.5, step - 1.2), bh, 1, (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'mixer_fader_h':
      drawRRectFill(c, 0, cy - 1.8, w, 3.6, 1.8, tp);
      if (pct != null) {
        final kx = (w * f).clamp(3.5, math.max(3.5, w - 3.5)).toDouble();
        drawRRectFill(c, kx - 3.2, cy - 5.2, 6.4, 10.4, 1.6, cp);
        c.drawLine(Offset(kx, cy - 3.4), Offset(kx, cy + 3.4), strokeP(p.bgCard, 1));
      }
      return true;
    case 'tape_meter_dual':
      const bh = 3.4, gap = 2.0;
      for (final e in [(cy - bh - gap / 2, 1.0), (cy + gap / 2, 0.92)]) {
        drawRRectFill(c, 0, e.$1, w, bh, 1.2, tp);
        if (pct != null && f > 0) drawRRectFill(c, 0, e.$1, math.max(2.0, w * f * e.$2), bh, 1.2, cp);
      }
      return true;
    case 'pan_arc_bar':
      final bh = math.min(h - 2.0, 6.5);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 2, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, by, math.max(2.0, w * f), bh, 2, cp);
      c.drawLine(Offset(w / 2, by - 2), Offset(w / 2, by + bh + 2), strokeP(p.fg, 1.6));
      return true;
    case 'patch_jack':
      const bh = 5.6;
      c.drawPath(polyPath([Offset(0, cy), Offset(4, cy - 2.6), Offset(9, cy - 2.6), Offset(9, cy + 2.6), Offset(4, cy + 2.6)]), Paint()..color = pct == null ? p.fgSec : col);
      for (final dx in [5.0, 7.2]) {
        c.drawLine(Offset(dx, cy - 2.8), Offset(dx, cy + 2.8), strokeP(p.bgCard, 1.2));
      }
      const bx = 10.5;
      final bw = math.max(10.0, w - bx);
      drawRRectFill(c, bx, cy - bh / 2, bw, bh, 2, tp);
      if (pct != null && f > 0) drawRRectFill(c, bx, cy - bh / 2, math.max(2.0, bw * f), bh, 2, cp);
      return true;
    case 'peak_hold_bar':
      final bh = math.min(h - 2.0, 7.5);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 2, tp);
      if (pct != null && f > 0) {
        drawRRectFill(c, 0, by, math.max(2.0, w * f), bh, 2, cp);
        final hx = math.min(w - 1, w * (f + 0.08));
        c.drawLine(Offset(hx, by - 1.5), Offset(hx, by + bh + 1.5), strokeP(p.fg, 1.8));
      }
      return true;
    case 'constellation_bar':
      const ys = [-3.0, 2.5, -1.5, 3.0, -2.5, 1.5];
      const rs = [1.8, 2.6, 1.6, 2.8, 2.0, 2.4];
      final pts = List.generate(ys.length, (i) => Offset(4 + (w - 8) * (i / (ys.length - 1)), cy + ys[i]));
      final lit = pct == null ? 0 : (f * ys.length).round();
      for (var i = 0; i < ys.length - 1; i++) {
        c.drawLine(pts[i], pts[i + 1], strokeP(((pct != null && i + 1 < lit) ? col : p.fgMuted).withValues(alpha: 0.65), 1));
      }
      for (var i = 0; i < ys.length; i++) {
        c.drawCircle(pts[i], rs[i], (pct != null && i < lit) ? cp : Paint()..color = p.fgMuted.withValues(alpha: 0.4));
      }
      return true;
    case 'comet_tail':
      drawRRectFill(c, 0, cy - 1.5, w, 3.0, 1.5, Paint()..color = p.track.withValues(alpha: 0.7));
      if (pct != null) {
        final px = math.max(4.0, w * f);
        c.drawPath(polyPath([Offset(0, cy), Offset(px, cy - 3.6), Offset(px, cy + 3.6)]), Paint()..color = col.withValues(alpha: 0.55));
        c.drawCircle(Offset(px, cy), 3.4, cp);
      }
      return true;
    case 'lunar_lander_bar':
      final by = h * 0.72;
      drawRRectFill(c, 0, by - 1.5, w, 3.0, 1.5, tp);
      if (pct != null) {
        final px = (w * f).clamp(4.0, math.max(4.0, w - 4.0)).toDouble();
        drawRRectFill(c, 0, by - 1.5, math.max(2.0, px), 3.0, 1.5, cp);
        c.drawPath(polyPath([Offset(px - 3.6, by - 7), Offset(px + 3.6, by - 7), Offset(px, by - 1.8)]), cp);
      }
      return true;
    case 'astro_grid_bar':
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 1.5, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, by, math.max(2.0, w * f), bh, 1.5, cp);
      for (var i = 1; i < 5; i++) {
        final px = w * (i / 5);
        c.drawLine(Offset(px - 2, by + bh / 2), Offset(px + 2, by + bh / 2), strokeP(p.bgCard.withValues(alpha: 0.72), 0.9));
        c.drawLine(Offset(px, by + bh / 2 - 2), Offset(px, by + bh / 2 + 2), strokeP(p.bgCard.withValues(alpha: 0.72), 0.9));
      }
      return true;
  }
  return false;
}

bool paintWave3Side(Canvas c, Size sz, String style, double? pct, AgPalette p, bool compact) {
  final w = sz.width;
  final h = sz.height;
  final cx = w / 2;
  final cy = h / 2;
  final r = math.min(w, h) * 0.42;
  final f = clampFrac(pct);
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;
  final valTxt = fmtPctGauge(pct);
  final valFg = pct == null ? p.fgMuted : p.fg;
  final vf = compact ? 7.8 : 10.0;
  final topFs = compact ? 7.8 : 9.8;

  switch (style) {
    case 'bauhaus_quarter':
      final s = compact ? 26.0 : 35.0;
      final top = (h - s) / 2;
      final x0 = cx - s / 2;
      c.drawRect(Rect.fromLTWH(x0, top, s, s), Paint()..color = p.track.withValues(alpha: 0.65));
      if (pct != null && f > 0) {
        c.drawRect(Rect.fromLTWH(x0, top, s * math.min(1.0, f * 1.4), s * 0.55), Paint()..color = col.withValues(alpha: 0.85));
        if (f >= 0.45) c.drawCircle(Offset(x0 + s * 0.72, top + s * 0.72), s * 0.22, cp);
        c.drawRect(Rect.fromLTWH(x0, top + s * 0.62, s * f, s * 0.38), Paint()..color = col.withValues(alpha: 0.45));
      }
      drawBadgePct(c, Offset(cx, top + s / 2), pct, compact ? 7.0 : 9.2, p);
      return true;
    case 'poster_tab':
      final bw = compact ? 36.0 : 48.0;
      final bh = compact ? 24.0 : 32.0;
      final top = (h - bh) / 2;
      final x0 = cx - bw / 2;
      c.drawRect(Rect.fromLTWH(x0, top, bw, bh), tp);
      c.drawRect(Rect.fromLTWH(x0, top, bw, 2.5), Paint()..color = p.fg);
      if (pct != null && f > 0) {
        final fh = (bh - 2.5) * f;
        c.drawRect(Rect.fromLTWH(x0, top + bh - fh, bw * 0.26, fh), cp);
      }
      drawGaugeText(c, valTxt, Offset(cx + bw * 0.12, top + bh * 0.56), compact ? 8.6 : 11.0, valFg);
      return true;
    case 'corner_ticks_box':
      final s = compact ? 26.0 : 35.0;
      final top = (h - s) / 2;
      final x0 = cx - s / 2;
      const L = 5.5;
      final lp = strokeP(p.fg.withValues(alpha: 0.72), 1.4);
      for (final e in [(x0, top, L, L), (x0 + s, top, -L, L), (x0, top + s, L, -L), (x0 + s, top + s, -L, -L)]) {
        c.drawLine(Offset(e.$1 + e.$3, e.$2), Offset(e.$1, e.$2), lp);
        c.drawLine(Offset(e.$1, e.$2), Offset(e.$1, e.$2 + e.$4), lp);
      }
      if (pct != null && f > 0) {
        final fh = (s - 6) * f;
        c.drawRect(Rect.fromLTWH(x0 + 3, top + s - 3 - fh, s - 6, fh), Paint()..color = col.withValues(alpha: 0.75));
      }
      drawBadgePct(c, Offset(cx, top + s / 2), pct, compact ? 7.0 : 9.2, p);
      return true;
    case 'column_ratio':
      final bw = compact ? 36.0 : 48.0;
      final bh = compact ? 22.0 : 30.0;
      final top = (h - bh) / 2;
      final x0 = cx - bw / 2;
      c.drawRect(Rect.fromLTWH(x0, top, bw, bh), tp);
      if (pct != null && f > 0) {
        final fw = bw * f;
        c.drawRect(Rect.fromLTWH(x0, top, fw, bh), Paint()..color = col.withValues(alpha: 0.80));
        c.drawLine(Offset(x0 + fw, top), Offset(x0 + fw, top + bh), strokeP(p.fg, 1.4));
      }
      drawBadgePct(c, Offset(cx, top + bh / 2), pct, compact ? 7.2 : 9.4, p);
      return true;
    case 'typographic_arc':
      final pr = r + 1.0;
      final st = d2r(135), sp = d2r(270);
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      c.drawArc(rect, st, sp, false, strokeP(p.track, compact ? 1.8 : 2.2));
      if (pct != null) {
        final a = st + sp * f;
        c.drawArc(rect, st, sp * f, false, strokeP(col, compact ? 1.8 : 2.2));
        c.drawCircle(Offset(cx + pr * math.cos(a), cy + pr * math.sin(a)), 2.8, cp);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf + 0.5, valFg);
      return true;
    case 'duotone_split':
      final s = compact ? 26.0 : 35.0;
      final top = (h - s) / 2;
      final x0 = cx - s / 2;
      c.drawRect(Rect.fromLTWH(x0, top, s, s), tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(x0, top, s, s));
        final d = s * 2 * f;
        c.drawPath(polyPath([Offset(x0, top + s), Offset(x0, top + s - d), Offset(x0 + d, top + s)]), Paint()..color = col.withValues(alpha: 0.85));
        c.restore();
      }
      drawBadgePct(c, Offset(cx, top + s / 2), pct, compact ? 7.0 : 9.2, p);
      return true;
    case 'swiss_cross':
      final arm = r * 1.05;
      final t = arm * 0.38;
      final shape = polyPath([
        Offset(cx - t, cy - arm), Offset(cx + t, cy - arm), Offset(cx + t, cy - t), Offset(cx + arm, cy - t),
        Offset(cx + arm, cy + t), Offset(cx + t, cy + t), Offset(cx + t, cy + arm), Offset(cx - t, cy + arm),
        Offset(cx - t, cy + t), Offset(cx - arm, cy + t), Offset(cx - arm, cy - t), Offset(cx - t, cy - t),
      ]);
      drawClippedShapeVertical(c, shape, cx - arm, cx + arm, cy - arm, cy + arm, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.4 : 8.4, p);
      return true;
    case 'arch_vault':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 20.0 : 28.0;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      final ar = bw / 2;
      final shape = Path()
        ..moveTo(x0, bot)
        ..lineTo(x0, top + ar)
        ..arcToPoint(Offset(x0 + bw, top + ar), radius: Radius.circular(ar))
        ..lineTo(x0 + bw, bot)
        ..close();
      drawClippedShapeVertical(c, shape, x0, x0 + bw, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'blueprint_frame':
      final s = compact ? 22.0 : 30.0;
      final top = (h - s) / 2 + 1;
      final x0 = cx - s / 2;
      c.drawLine(Offset(x0, top - 3), Offset(x0 + s, top - 3), strokeP(p.fgMuted.withValues(alpha: 0.7), 0.8));
      c.drawLine(Offset(x0, top - 5), Offset(x0, top - 1), strokeP(p.fgMuted.withValues(alpha: 0.7), 0.8));
      c.drawLine(Offset(x0 + s, top - 5), Offset(x0 + s, top - 1), strokeP(p.fgMuted.withValues(alpha: 0.7), 0.8));
      c.drawRect(Rect.fromLTWH(x0, top, s, s), Paint()..color = p.track.withValues(alpha: 0.65));
      if (pct != null && f > 0) c.drawRect(Rect.fromLTWH(x0, top + s - s * f, s, s * f), Paint()..color = col.withValues(alpha: 0.72));
      c.drawRect(Rect.fromLTWH(x0, top, s, s), strokeP(pct == null ? p.fgSec : col, 1));
      drawBadgePct(c, Offset(cx, top + s / 2), pct, compact ? 6.5 : 8.6, p);
      return true;
    case 'isometric_cube':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final pr = r * 0.85;
      final pts = List.generate(6, (i) {
        final a = -math.pi / 2 + i * math.pi / 3;
        return Offset(cx + pr * math.cos(a), cy2 + pr * math.sin(a));
      });
      final faces = [
        ([pts[4], pts[3], pts[2], Offset(cx, cy2)], 0.75),
        ([pts[2], pts[1], pts[0], Offset(cx, cy2)], 0.92),
        ([pts[0], pts[5], pts[4], Offset(cx, cy2)], 1.0),
      ];
      for (var i = 0; i < 3; i++) {
        final fp = polyPath(faces[i].$1);
        c.drawPath(fp, Paint()..color = (pct != null && f >= (i + 0.3) / 3) ? col.withValues(alpha: faces[i].$2) : p.track.withValues(alpha: 0.45 + 0.25 * i));
        c.drawPath(fp, strokeP(p.bgCard.withValues(alpha: 0.8), 0.8));
      }
      return true;
    case 'octagon_frame':
      final pr = r + 1.0;
      final pts = List.generate(8, (i) {
        final a = -math.pi / 2 + math.pi / 8 + i * math.pi / 4;
        return Offset(cx + pr * math.cos(a), cy + pr * math.sin(a));
      });
      pts.add(pts.first);
      c.drawPath(polyPath(pts, close: false), strokeP(p.track, compact ? 2.8 : 3.8));
      if (pct != null && f > 0) c.drawPath(partialPoly(pts, f), strokeP(col, compact ? 2.8 : 3.8));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'stepped_pyramid':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      const n = 5;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final maxW = compact ? 28.0 : 40.0;
      const gap = 1.4;
      final sh = ((bot - top) - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final sw = maxW * (1 - 0.16 * i);
        drawRRectFill(c, cx - sw / 2, bot - (i + 1) * sh - i * gap, sw, sh, 1, (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'spiral_square':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final s = r * 0.80;
      final pts = [
        Offset(cx - s, cy2 - s), Offset(cx + s, cy2 - s), Offset(cx + s, cy2 + s), Offset(cx - s, cy2 + s),
        Offset(cx - s, cy2 - s * 0.45), Offset(cx + s * 0.45, cy2 - s * 0.45), Offset(cx + s * 0.45, cy2 + s * 0.45), Offset(cx - s * 0.3, cy2 + s * 0.45),
      ];
      c.drawPath(polyPath(pts, close: false), strokeP(p.track, compact ? 2.0 : 2.6));
      if (pct != null && f > 0) c.drawPath(partialPoly(pts, f), strokeP(col, compact ? 2.0 : 2.6));
      return true;
    case 'chevron_ring':
      final pr = r + 0.6;
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      final step = 2 * math.pi / n;
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      for (var i = 0; i < n; i++) {
        c.drawArc(rect, -math.pi / 2 + i * step + 0.09, step - 0.18, false, strokeP((pct != null && i < lit) ? col : p.track, compact ? 4.2 : 5.6, cap: StrokeCap.butt));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.5, valFg);
      return true;
    case 'columns_doric':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 26.0 : 36.0;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      drawRRectFill(c, x0 - 1.5, top, bw + 3, 2.2, 0.8, Paint()..color = p.fgMuted);
      drawRRectFill(c, x0 - 1.5, bot - 2.2, bw + 3, 2.2, 0.8, Paint()..color = p.fgMuted);
      const n = 5;
      final lit = pct == null ? 0 : (f * n).round();
      final step = bw / n;
      for (var i = 0; i < n; i++) {
        drawRRectFill(c, x0 + i * step + 1, top + 3.2, step - 2, bot - top - 6.4, 0.8, (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'cathedral_rose':
      final pr = r + 1.0;
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      final step = 2 * math.pi / n;
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      for (var i = 0; i < n; i++) {
        c.drawArc(rect, -math.pi / 2 + i * step + 0.06, step - 0.12, true, Paint()..color = (pct != null && i < lit) ? col.withValues(alpha: 0.82) : p.track.withValues(alpha: 0.6));
      }
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.fgMuted.withValues(alpha: 0.45), 1.1));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.4 : 8.4, p);
      return true;
    case 'mixer_fader_v':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      drawRRectFill(c, cx - 2, top, 4, bot - top, 2, tp);
      for (var i = 0; i < 5; i++) {
        final ty = top + (bot - top) * (i / 4);
        c.drawLine(Offset(cx - 8.5, ty), Offset(cx - 4.5, ty), strokeP(p.fgMuted, 0.8));
        c.drawLine(Offset(cx + 4.5, ty), Offset(cx + 8.5, ty), strokeP(p.fgMuted, 0.8));
      }
      final ky = bot - (bot - top) * f;
      drawRRectFill(c, cx - 7, ky - 2.6, 14, 5.2, 1.5, Paint()..color = pct == null ? p.fgSec : col);
      c.drawLine(Offset(cx - 5, ky), Offset(cx + 5, ky), strokeP(p.bgCard, 1));
      return true;
    case 'rotary_knob':
      final pr = r;
      final st = d2r(135), sp = d2r(270);
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr + 1.8);
      c.drawArc(rect, st, sp, false, strokeP(p.track, compact ? 2.0 : 2.8));
      c.drawCircle(Offset(cx, cy), pr - 1.2, tp);
      if (pct != null) {
        final a = st + sp * f;
        c.drawArc(rect, st, sp * f, false, strokeP(col, compact ? 2.0 : 2.8));
        c.drawLine(Offset(cx + (pr - 6) * math.cos(a), cy + (pr - 6) * math.sin(a)), Offset(cx + (pr - 1.5) * math.cos(a), cy + (pr - 1.5) * math.sin(a)), strokeP(col, 2));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.8, valFg);
      return true;
    case 'vinyl_grooves':
      final pr = r + 1.2;
      final lit = pct == null ? 0 : (f * 5).round();
      for (var i = 0; i < 5; i++) {
        c.drawCircle(Offset(cx, cy), pr - i * (compact ? 1.8 : 2.5), strokeP((pct != null && i < lit) ? col : p.track, compact ? 1.2 : 1.6));
      }
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.2 : 8.2, p);
      return true;
    case 'boom_bars_radial':
      final pr = r + 0.8;
      const n = 16;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final a = -math.pi / 2 + i * 2 * math.pi / n;
        final r0 = pr - (i.isEven ? 2.4 : 1.2);
        final r1 = pr + (i.isEven ? 1.6 : 0.6);
        c.drawLine(Offset(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), Offset(cx + r1 * math.cos(a), cy + r1 * math.sin(a)), strokeP((pct != null && i < lit) ? col : p.track, compact ? 1.6 : 2.1));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.6, valFg);
      return true;
    case 'speaker_cone':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.fgMuted.withValues(alpha: 0.45), 1.4));
      for (final a in [math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4]) {
        c.drawCircle(Offset(cx + (pr + 1) * math.cos(a), cy + (pr + 1) * math.sin(a)), 0.9, Paint()..color = p.fgMuted);
      }
      c.drawCircle(Offset(cx, cy), pr * (0.42 + 0.36 * f), Paint()..color = (pct == null ? p.fgMuted : col).withValues(alpha: 0.55));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.4 : 8.4, p);
      return true;
    case 'midi_pads':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final ps = compact ? 9.5 : 13.5;
      const gap = 2.0;
      final top = compact ? 12.5 : 16.0;
      final x0 = cx - ps - gap / 2;
      final tot = pct == null ? 0.0 : f * 4;
      for (var i = 0; i < 4; i++) {
        final ri = i ~/ 2, ci = i % 2;
        final px = x0 + ci * (ps + gap), py = top + ri * (ps + gap);
        final rr = RRect.fromRectAndRadius(Rect.fromLTWH(px, py, ps, ps), const Radius.circular(2));
        c.drawRRect(rr, tp);
        final part = (tot - i).clamp(0.0, 1.0);
        if (part > 0) {
          c.save();
          c.clipRRect(rr);
          c.drawRect(Rect.fromLTWH(px, py + ps - ps * part, ps, ps * part), cp);
          c.restore();
        }
        c.drawRRect(rr, strokeP(p.fgMuted.withValues(alpha: 0.4), 0.8));
      }
      return true;
    case 'eclipse_ring':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, Paint()..color = pct == null ? p.fgMuted : col);
      final shift = f * pr * 0.95;
      c.drawCircle(Offset(cx + shift, cy - shift * 0.25), pr * 0.88, Paint()..color = p.bgCard);
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.5 : 8.6, p);
      return true;
    case 'saturn_ring':
      final pr = r * 0.88;
      final ringRect = Rect.fromCenter(center: Offset.zero, width: pr * 3.1, height: pr * 0.84);
      c.save();
      c.translate(cx, cy);
      c.rotate(d2r(-22));
      c.drawArc(ringRect, math.pi, math.pi, false, strokeP((pct == null ? p.fgSec : col).withValues(alpha: 0.55), 2));
      c.restore();
      drawClippedShapeVertical(c, Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: pr)), cx - pr, cx + pr, cy - pr, cy + pr, pct == null ? 0 : f, col.withValues(alpha: 0.86), tp, Colors.transparent);
      c.save();
      c.translate(cx, cy);
      c.rotate(d2r(-22));
      c.drawArc(ringRect, 0, math.pi, false, strokeP(pct == null ? p.fgSec : col, 2.2));
      c.restore();
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.2 : 8.2, p);
      return true;
    case 'orbit_ellipse':
      final pr = r + 1.4;
      final rot = d2r(-25);
      final rect = Rect.fromCenter(center: Offset.zero, width: pr * 2, height: pr * 1.08);
      c.save();
      c.translate(cx, cy);
      c.rotate(rot);
      c.drawOval(rect, strokeP(p.track, 1.4));
      if (pct != null) {
        final a = -math.pi / 2 + 2 * math.pi * f;
        c.drawArc(rect, -math.pi / 2, 2 * math.pi * f, false, strokeP(col, 2));
        c.drawCircle(Offset(pr * math.cos(a), pr * 0.54 * math.sin(a)), 2.8, cp);
      }
      c.restore();
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.6, valFg);
      return true;
    case 'rocket_fuel_v':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.0 : 15.5;
      final bot = h - 1.5;
      final hw = compact ? 5.2 : 7.4;
      for (final sgn in [-1.0, 1.0]) {
        c.drawPath(polyPath([Offset(cx + sgn * hw, bot - 6), Offset(cx + sgn * (hw + 4), bot + 1), Offset(cx + sgn * hw, bot)]), Paint()..color = p.fgSec);
      }
      final body = polyPath([Offset(cx, top), Offset(cx + hw, top + 6), Offset(cx + hw, bot), Offset(cx - hw, bot), Offset(cx - hw, top + 6)]);
      drawClippedShapeVertical(c, body, cx - hw, cx + hw, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'telemetry_arc':
      final pr = r + 0.8;
      final st = d2r(160), sp = d2r(220);
      final rect = Rect.fromCircle(center: Offset(cx, cy), radius: pr);
      c.drawArc(rect, st, sp, false, strokeP(p.track, compact ? 1.8 : 2.6));
      if (pct != null && f > 0) c.drawArc(rect, st, sp * f, false, strokeP(col, compact ? 1.8 : 2.6));
      for (final sf in [0.25, 0.50, 0.75]) {
        final a = st + sp * sf;
        c.drawRect(Rect.fromCenter(center: Offset(cx + pr * math.cos(a), cy + pr * math.sin(a)), width: 4, height: 4), Paint()..color = (pct != null && f >= sf) ? col : p.fgMuted);
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + 4.5), vf - 0.5, valFg);
      return true;
    case 'black_hole_disk':
      final pr = r + 1.2;
      final rect = Rect.fromCenter(center: Offset.zero, width: pr * 2.3, height: pr * 0.90);
      c.save();
      c.translate(cx, cy);
      c.rotate(d2r(-14));
      c.drawOval(rect, strokeP(p.track, compact ? 3.4 : 4.8));
      if (pct != null && f > 0) c.drawArc(rect, -math.pi / 2, 2 * math.pi * f, false, strokeP(col, compact ? 3.4 : 4.8));
      c.restore();
      c.drawCircle(Offset(cx, cy), pr * 0.52, Paint()..color = p.bgCard);
      c.drawCircle(Offset(cx, cy), pr * 0.52, strokeP((pct == null ? p.fgSec : col).withValues(alpha: 0.8), 0.9));
      drawGaugeText(c, valTxt, Offset(cx, cy), compact ? 6.2 : 8.0, valFg);
      return true;
    case 'starburst_8':
      final pr = r + 1.4;
      final pts = List.generate(16, (i) {
        final a = -math.pi / 2 + i * math.pi / 8;
        final rad = i.isEven ? pr : pr * 0.44;
        return Offset(cx + rad * math.cos(a), cy + rad * math.sin(a));
      });
      drawClippedShapeVertical(c, polyPath(pts), cx - pr, cx + pr, cy - pr, cy + pr, pct == null ? 0 : f, col, tp, Colors.transparent);
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.0 : 8.0, p);
      return true;
    case 'signal_dish':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final dy = h - (compact ? 6 : 8);
      final dr = compact ? 8.0 : 11.5;
      c.drawArc(Rect.fromCircle(center: Offset(cx, dy - 3), radius: dr), d2r(20), d2r(140), false, strokeP(p.fgSec, 1.8));
      final lit = (pct != null && pct > 0) ? (f * 3).ceil() : 0;
      for (var i = 1; i <= 3; i++) {
        c.drawArc(Rect.fromCircle(center: Offset(cx, dy - 4), radius: dr * 0.50 * i), d2r(-135), d2r(90), false, strokeP(i <= lit ? col : p.track, 1.3));
      }
      return true;
    case 'nova_pulse':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final beam = (3 + 10 * f) * (compact ? 1.0 : 1.3);
      c.drawLine(Offset(cx, cy2 - beam), Offset(cx, cy2 + beam), strokeP(pct == null ? p.fgMuted : col, compact ? 2.4 : 3.2));
      c.drawCircle(Offset(cx, cy2), compact ? 3.6 : 4.8, Paint()..color = p.fg);
      return true;
  }
  return false;
}
