import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/ag_themes.dart';
import 'charts_common.dart';

/// Onda 2 (50 estilos): energy (13), retro (13), nature (12), science (12).
bool paintWave2Row(Canvas c, Size sz, String style, double? pct, double f, AgPalette p) {
  final w = sz.width;
  final h = sz.height;
  final cy = h / 2;
  final col = p.quotaColor(pct);
  final tp = Paint()..color = p.track;
  final cp = Paint()..color = col;

  switch (style) {
    case 'wave_pool':
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 2.5, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, by, w, bh), const Radius.circular(2.5)));
        final fx = w * f;
        final wp = Path()
          ..moveTo(0, by)
          ..lineTo(fx, by)
          ..cubicTo(fx + 3, by + bh * 0.33, fx - 3, by + bh * 0.67, fx, by + bh)
          ..lineTo(0, by + bh)
          ..close();
        c.drawPath(wp, cp);
        c.restore();
      }
      drawRRectStroke(c, 0, by, w, bh, 2.5, strokeP(p.fgMuted.withValues(alpha: 0.35), 0.9));
      return true;
    case 'solar_panel':
      final bh = math.min(h - 2.0, 10.0);
      final by = (h - bh) / 2;
      const sk = 3.0;
      final shape = polyPath([Offset(sk, by), Offset(w, by), Offset(w - sk, by + bh), Offset(0, by + bh)]);
      drawClippedShapeHorizontal(c, shape, 0, by, w, bh, pct == null ? 0 : f, col, tp, null);
      for (var ci = 1; ci < 5; ci++) {
        final t = ci / 5;
        c.drawLine(Offset(sk + (w - sk) * t, by), Offset((w - sk) * t, by + bh), strokeP(p.bgCard, 0.9));
      }
      c.drawLine(Offset(sk / 2, by + bh / 2), Offset(w - sk / 2, by + bh / 2), strokeP(p.bgCard, 0.9));
      return true;
    case 'plug_charge_bar':
      const pw = 7.0;
      final bh = math.min(h - 3.0, 7.6);
      c.drawLine(Offset(0, cy - 2), Offset(3, cy - 2), strokeP(p.fgSec, 1.3));
      c.drawLine(Offset(0, cy + 2), Offset(3, cy + 2), strokeP(p.fgSec, 1.3));
      drawRRectFill(c, 2.5, cy - 4, pw, 8, 1.8, Paint()..color = pct == null ? p.fgSec : col);
      final bx = pw + 4.0;
      final bw = math.max(12.0, w - bx);
      drawRRectFill(c, bx, cy - bh / 2, bw, bh, bh / 2, tp);
      if (pct != null && f > 0) drawRRectFill(c, bx, cy - bh / 2, math.max(2.5, bw * f), bh, bh / 2, cp);
      return true;
    case 'level_bubble':
      final bh = math.min(h - 2.0, 10.0);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, bh / 2, tp);
      if (pct != null) {
        const bw = 9.0;
        drawRRectFill(c, (w - bw) * f, by + 1.4, bw, bh - 2.8, (bh - 2.8) / 2, cp);
      }
      for (final off in [-6.0, 6.0]) {
        c.drawLine(Offset(w / 2 + off, by), Offset(w / 2 + off, by + bh), strokeP(p.fg.withValues(alpha: 0.55), 1));
      }
      return true;
    case 'hydro_dam':
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      final waterW = w * 0.78;
      drawRRectFill(c, 0, by + 1, waterW, bh - 1, 1.5, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, by + 1, math.max(2.0, waterW * f), bh - 1, 1.5, cp);
      c.drawPath(polyPath([Offset(w * 0.80, by), Offset(w, by), Offset(w, by + bh), Offset(w * 0.72, by + bh)]), Paint()..color = p.fgSec.withValues(alpha: 0.65));
      return true;
    case 'coil_spring':
      const n = 15;
      final amp = math.min(h / 2 - 2.0, 4.6);
      final pts = List.generate(n, (i) => Offset(w * (i / (n - 1)), cy + ((i == 0 || i == n - 1) ? 0 : (i.isOdd ? -amp : amp))));
      c.drawPath(polyPath(pts, close: false), strokeP(p.track, 1.6));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, math.max(2.0, w * f), h));
        c.drawPath(polyPath(pts, close: false), strokeP(col, 1.9));
        c.restore();
      }
      return true;
    case 'crt_scanbar':
      final bh = math.min(h - 2.0, 10.0);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 1.5, tp);
      if (pct != null && f > 0) drawRRectFill(c, 0, by, math.max(2.5, w * f), bh, 1.5, cp);
      for (final fy in [0.33, 0.66]) {
        c.drawLine(Offset(0, by + bh * fy), Offset(w, by + bh * fy), strokeP(p.bgCard, 1));
      }
      return true;
    case 'cassette_spools':
      final bh = math.min(h - 2.0, 10.5);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 2, tp);
      drawRRectStroke(c, 0, by, w, bh, 2, strokeP(p.fgMuted.withValues(alpha: 0.4), 0.9));
      final winW = math.max(10.0, w - 20.0);
      drawRRectFill(c, 10, by + 2.5, winW, bh - 5, 1.2, Paint()..color = p.bgCard);
      if (pct != null && f > 0) drawRRectFill(c, 10, by + 2.5, math.max(2.0, winW * f), bh - 5, 1.2, cp);
      for (final sx in [5.0, w - 5.0]) {
        c.drawCircle(Offset(sx, by + bh / 2), 2.5, Paint()..color = p.fg.withValues(alpha: 0.7));
      }
      return true;
    case 'ascii_hash_bar':
      const n = 12;
      const gap = 1.0;
      final sw = math.max(1.5, (w - gap * (n - 1)) / n);
      final bh = math.min(h - 2.0, 8.5);
      final by = (h - bh) / 2;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        c.drawRect(Rect.fromLTWH(i * (sw + gap), by, sw, bh), (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'ansi_block_bar':
      const n = 8;
      const gap = 1.5;
      final sw = (w - gap * (n - 1)) / n;
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      final tot = pct == null ? 0.0 : f * n;
      for (var i = 0; i < n; i++) {
        final ox = i * (sw + gap);
        final part = tot - i;
        if (pct != null && part >= 0.85) {
          c.drawRect(Rect.fromLTWH(ox, by, sw, bh), cp);
        } else if (pct != null && part > 0.15) {
          c.drawRect(Rect.fromLTWH(ox, by, sw, bh), Paint()..color = p.track.withValues(alpha: 0.6));
          for (final dy in [1.5, bh - 2.5]) {
            for (final dx in [1.2, sw - 2.2]) {
              c.drawRect(Rect.fromLTWH(ox + dx, by + dy, 1.4, 1.4), cp);
            }
          }
        } else {
          c.drawRect(Rect.fromLTWH(ox, by, sw, bh), tp);
        }
      }
      return true;
    case 'tape_ticker':
      const n = 8;
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 1.2, Paint()..color = p.track.withValues(alpha: 0.65));
      final step = w / n;
      final r = math.min(step * 0.30, 2.3);
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final oc = Offset(step * (i + 0.5), by + bh / 2);
        if (pct != null && i < lit) {
          c.drawCircle(oc, r, cp);
        } else {
          c.drawCircle(oc, r, Paint()..color = p.bgCard);
          c.drawCircle(oc, r, strokeP(p.fgMuted.withValues(alpha: 0.4), 0.8));
        }
      }
      return true;
    case 'seven_seg_bar':
      const n = 10;
      const gap = 1.4;
      const sk = 2.6;
      final sw = (w - gap * (n - 1) - 3.0) / n;
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final ox = i * (sw + gap);
        c.drawPath(polyPath([Offset(ox + sk, by), Offset(ox + sw + sk, by), Offset(ox + sw, by + bh), Offset(ox, by + bh)]), (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'scope_grid_bar':
      for (var i = 0; i <= 6; i++) {
        final gx = w * (i / 6);
        c.drawLine(Offset(gx, 2), Offset(gx, h - 2), strokeP(p.track, 0.7));
      }
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.track, 0.8));
      if (pct != null) {
        final px = (w * f).clamp(5.0, math.max(5.0, w - 3.0)).toDouble();
        c.drawPath(polyPath([Offset(0, cy), Offset(math.max(0.0, px - 5), cy), Offset(math.max(0.0, px - 2.5), 2.5), Offset(px, cy + 2.5), Offset(px + 1.5, cy)], close: false), strokeP(col, 1.9));
      }
      return true;
    case 'terminal_prompt':
      c.drawPath(polyPath([Offset(0, cy - 3.6), Offset(4, cy), Offset(0, cy + 3.6)], close: false), strokeP(pct == null ? p.fgSec : col, 1.6));
      const bx = 7.5;
      final bw = math.max(12.0, w - 11.0);
      c.drawLine(Offset(bx, cy + 2), Offset(bx + bw, cy + 2), strokeP(p.track, 2.6));
      if (pct != null) {
        final px = bx + bw * f;
        c.drawLine(Offset(bx, cy + 2), Offset(px, cy + 2), strokeP(col, 2.6));
        c.drawRect(Rect.fromLTWH(px - 1, cy - 4, 3.6, 7.6), cp);
      }
      return true;
    case 'feather_bar':
      const n = 10;
      final lit = pct == null ? 0 : (f * n).round();
      c.drawLine(Offset(0, cy), Offset(w, cy), strokeP(p.fgSec.withValues(alpha: 0.6), 1.2));
      for (var i = 0; i < n; i++) {
        final bx = 3 + (w - 6) * (i / (n - 1));
        final amp = math.min(h / 2 - 1.5, 4.8) * (0.45 + 0.55 * math.sin(math.pi * (i + 0.5) / n));
        final pC = strokeP((pct != null && i < lit) ? col : p.track, 1.4);
        c.drawLine(Offset(bx, cy), Offset(bx + 2.8, cy - amp), pC);
        c.drawLine(Offset(bx, cy), Offset(bx + 2.8, cy + amp), pC);
      }
      return true;
    case 'tide_steps':
      final bot = h - 2.0;
      const alphas = [0.35, 0.62, 1.0];
      for (var idx = 0; idx < 3; idx++) {
        final ah = (h - 3.5) * (0.35 + 0.30 * idx);
        final wp = Path()
          ..moveTo(0, bot)
          ..lineTo(0, bot - ah * 0.7)
          ..cubicTo(w * 0.33, bot - ah * 1.15, w * 0.66, bot - ah * 0.35, w, bot - ah * 0.85)
          ..lineTo(w, bot)
          ..close();
        c.drawPath(wp, Paint()..color = p.track.withValues(alpha: 0.45 * alphas[idx]));
        if (pct != null && f > 0) {
          c.save();
          c.clipRect(Rect.fromLTWH(0, 0, math.max(2.0, w * f), h));
          c.drawPath(wp, Paint()..color = col.withValues(alpha: alphas[idx]));
          c.restore();
        }
      }
      return true;
    case 'aurora_ribbon':
      final amp = math.min(h / 2 - 2.5, 3.6);
      final sp = Path()
        ..moveTo(0, cy)
        ..cubicTo(w * 0.25, cy - amp * 2, w * 0.50, cy + amp * 2, w * 0.75, cy - amp * 1.2)
        ..cubicTo(w * 0.88, cy, w * 0.95, cy + amp * 0.5, w, cy);
      c.drawPath(sp, strokeP(p.track, 4.2));
      if (pct != null && f > 0) {
        c.save();
        c.clipRect(Rect.fromLTWH(0, 0, math.max(3.0, w * f), h));
        c.drawPath(sp, strokeP(col.withValues(alpha: 0.88), 4.5));
        c.restore();
      }
      return true;
    case 'test_tube_h':
      final bh = math.min(h - 2.0, 9.5);
      final by = (h - bh) / 2;
      final r = bh / 2;
      final shape = Path()
        ..moveTo(0, by)
        ..lineTo(w - r, by)
        ..arcToPoint(Offset(w - r, by + bh), radius: Radius.circular(r))
        ..lineTo(0, by + bh)
        ..close();
      drawClippedShapeHorizontal(c, shape, 0, by, w, bh, pct == null ? 0 : f, col, tp, null);
      for (var i = 1; i <= 4; i++) {
        final tx = (w - r) * (i / 5);
        c.drawLine(Offset(tx, by), Offset(tx, by + 3.2), strokeP(p.bgCard.withValues(alpha: 0.72), 1));
      }
      return true;
    case 'dna_helix':
      final amp = math.min(h / 2 - 2.0, 4.2);
      const n = 8;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final bx = 3 + (w - 6) * (i / (n - 1));
        final s = math.sin(i * 1.1);
        c.drawLine(Offset(bx, cy - s * amp), Offset(bx, cy + s * amp), strokeP((pct != null && i < lit) ? col : p.track, 1.3));
      }
      for (final ph in [0.0, math.pi]) {
        final pts = List.generate(21, (k) => Offset(3 + (w - 6) * (k / 20), cy + math.sin((k / 20) * (n - 1) * 1.1 + ph) * amp));
        final pth = polyPath(pts, close: false);
        c.drawPath(pth, strokeP(p.track, 1.2));
        if (pct != null && f > 0) {
          c.save();
          c.clipRect(Rect.fromLTWH(0, 0, math.max(3.0, w * f), h));
          c.drawPath(pth, strokeP(col, 1.5));
          c.restore();
        }
      }
      return true;
    case 'molecule_chain':
      const n = 5;
      final pts = List.generate(n, (i) => Offset(4 + (w - 8) * (i / (n - 1)), cy + (i.isOdd ? -2.8 : 2.8)));
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n - 1; i++) {
        c.drawLine(pts[i], pts[i + 1], strokeP((pct != null && i + 1 < lit) ? col : p.track, 1.4));
      }
      final inactive = Paint()..color = p.fgMuted.withValues(alpha: 0.4);
      for (var i = 0; i < n; i++) {
        c.drawCircle(pts[i], 2.8, (pct != null && i < lit) ? cp : inactive);
      }
      return true;
    case 'micro_slide':
      final bh = math.min(h - 2.0, 9.0);
      final by = (h - bh) / 2;
      drawRRectFill(c, 0, by, w, bh, 1.2, Paint()..color = p.track.withValues(alpha: 0.65));
      drawRRectStroke(c, 0, by, w, bh, 1.2, strokeP(p.fgMuted.withValues(alpha: 0.35), 0.8));
      final cx0 = w * 0.14;
      final cw = w * 0.72;
      c.drawRect(Rect.fromLTWH(cx0, by + 1.5, cw, bh - 3), tp);
      if (pct != null && f > 0) c.drawRect(Rect.fromLTWH(cx0, by + 1.5, math.max(2.0, cw * f), bh - 3), cp);
      return true;
  }
  return false;
}

bool paintWave2Side(Canvas c, Size sz, String style, double? pct, double f, AgPalette p, bool compact) {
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
    case 'bolt_fill':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.0 : 15.0;
      final bot = h - 1;
      final sc = (bot - top) / 22;
      final shape = polyPath([
        Offset(cx + 2 * sc, top), Offset(cx - 6 * sc, top + 12 * sc), Offset(cx - 1 * sc, top + 12 * sc),
        Offset(cx - 3 * sc, bot), Offset(cx + 6 * sc, top + 9.5 * sc), Offset(cx + 0.5 * sc, top + 9.5 * sc),
      ]);
      drawClippedShapeVertical(c, shape, cx - 8 * sc, cx + 8 * sc, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'water_drop':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.5 : 15.5;
      final bot = h - 1;
      final hw = compact ? 9.0 : 12.5;
      final dp = Path()
        ..moveTo(cx, top)
        ..cubicTo(cx + hw * 1.4, top + (bot - top) * 0.55, cx + hw * 0.95, bot, cx, bot)
        ..cubicTo(cx - hw * 0.95, bot, cx - hw * 1.4, top + (bot - top) * 0.55, cx, top)
        ..close();
      drawClippedShapeVertical(c, dp, cx - hw * 1.5, cx + hw * 1.5, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'tank_sight_glass':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 18.0 : 25.0;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      drawRRectFill(c, x0, top, bw, bot - top, 2.8, tp);
      final vw = compact ? 6.5 : 9.0;
      drawRRectFill(c, cx - vw / 2, top + 2.5, vw, bot - top - 5, 2, Paint()..color = p.bgCard);
      if (pct != null && f > 0) {
        final ih = (bot - top - 6) * f;
        drawRRectFill(c, cx - vw / 2 + 0.8, bot - 3 - ih, vw - 1.6, math.max(2.0, ih), 1.4, cp);
      }
      for (var i = 1; i < 5; i++) {
        final ty = top + (bot - top) * (i / 5);
        c.drawLine(Offset(x0 + 1.5, ty), Offset(x0 + 4, ty), strokeP(p.fgMuted, 1));
        c.drawLine(Offset(x0 + bw - 4, ty), Offset(x0 + bw - 1.5, ty), strokeP(p.fgMuted, 1));
      }
      return true;
    case 'turbine_fan':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final pr = r * 0.85;
      final lit = pct == null ? 0 : (f * 4).round();
      for (var i = 0; i < 4; i++) {
        c.save();
        c.translate(cx, cy2);
        c.rotate(-math.pi / 2 + i * math.pi / 2);
        final bp = Path()
          ..moveTo(0, 0)
          ..cubicTo(pr * 0.45, -pr * 0.25, pr * 0.45, -pr * 0.72, 0, -pr * 0.9)
          ..cubicTo(-pr * 0.25, -pr * 0.55, -pr * 0.20, -pr * 0.22, 0, 0)
          ..close();
        c.drawPath(bp, (pct != null && i < lit) ? cp : tp);
        c.restore();
      }
      c.drawCircle(Offset(cx, cy2), 2.8, Paint()..color = p.fg);
      return true;
    case 'capacitor_plates':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final pw = compact ? 24.0 : 34.0;
      final top = compact ? 13.0 : 16.5;
      final bot = h - 1;
      final x0 = cx - pw / 2;
      c.drawLine(Offset(x0, top), Offset(x0, bot), strokeP(p.fgSec, 2.4));
      c.drawLine(Offset(x0 + pw, top), Offset(x0 + pw, bot), strokeP(p.fgSec, 2.4));
      const n = 5;
      const gap = 1.6;
      final sh = ((bot - top) - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        drawRRectFill(c, x0 + 3.2, bot - (i + 1) * sh - i * gap, pw - 6.4, sh, 1, (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'pipette_drop':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.0 : 15.5;
      final bot = h - 1;
      final hw = compact ? 5.2 : 7.2;
      final mid = bot - (bot - top) * 0.32;
      final shape = polyPath([Offset(cx - hw, top), Offset(cx + hw, top), Offset(cx + hw, mid), Offset(cx, bot), Offset(cx - hw, mid)]);
      drawClippedShapeVertical(c, shape, cx - hw, cx + hw, top, bot, pct == null ? 0 : f, col, tp, p.fgSec.withValues(alpha: 0.6));
      return true;
    case 'lava_column':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 12.5 : 17.5;
      final top = compact ? 12.0 : 15.5;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      final rr = RRect.fromRectAndRadius(Rect.fromLTWH(x0, top, bw, bot - top), Radius.circular(bw / 2));
      c.drawRRect(rr, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipRRect(rr);
        final ly = bot - (bot - top) * f;
        final lp = Path()
          ..moveTo(x0, bot)
          ..lineTo(x0, ly)
          ..cubicTo(cx - bw * 0.2, ly + 2.8, cx + bw * 0.2, ly + 2.8, x0 + bw, ly)
          ..lineTo(x0 + bw, bot)
          ..close();
        c.drawPath(lp, cp);
        c.drawRect(Rect.fromLTWH(x0 + 2, ly + 1, 2, bot - ly), Paint()..color = Colors.white.withValues(alpha: 0.22));
        c.restore();
      }
      return true;
    case 'nixie_pill':
      final bw = compact ? 32.0 : 42.0;
      final top = compact ? 5.0 : 7.0;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      drawRRectFill(c, x0, top, bw, bot - top - 3, bw * 0.34, Paint()..color = p.track.withValues(alpha: 0.6));
      drawRRectStroke(c, x0, top, bw, bot - top - 3, bw * 0.34, strokeP(pct == null ? p.fgSec : col, 1.2));
      drawRRectFill(c, x0 + 2, bot - 4, bw - 4, 4, 1, Paint()..color = p.fgMuted);
      if (f > 0) drawRRectFill(c, x0 + 2, bot - 4, (bw - 4) * f, 4, 1, cp);
      drawGaugeText(c, valTxt, Offset(cx, (top + bot - 3) / 2), compact ? 8.2 : 10.6, pct == null ? p.fgMuted : col);
      return true;
    case 'floppy_disk':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final s = compact ? 21.0 : 29.0;
      final top = compact ? 12.5 : 16.0;
      final x0 = cx - s / 2;
      c.drawPath(polyPath([Offset(x0, top), Offset(x0 + s - 4, top), Offset(x0 + s, top + 4), Offset(x0 + s, top + s), Offset(x0, top + s)]), tp);
      drawRRectFill(c, x0 + s * 0.22, top, s * 0.50, s * 0.34, 1, Paint()..color = p.fgMuted.withValues(alpha: 0.6));
      final lx = x0 + 2.5, ly = top + s * 0.44, lw = s - 5, lh = s * 0.50;
      drawRRectFill(c, lx, ly, lw, lh, 1, Paint()..color = p.bgCard);
      if (pct != null && f > 0) c.drawRect(Rect.fromLTWH(lx, ly + lh - lh * f, lw, lh * f), cp);
      return true;
    case 'keycap_fill':
      final s = compact ? 26.0 : 35.0;
      final top = (h - s) / 2;
      final x0 = cx - s / 2;
      drawRRectFill(c, x0, top, s, s, 4.5, tp);
      drawRRectFill(c, x0 + 3, top + 2, s - 6, s - 8.5, 3, Paint()..color = p.bgCard);
      drawRRectFill(c, x0 + 3.5, top + s - 5, s - 7, 2.8, 1.2, tp);
      if (pct != null && f > 0) drawRRectFill(c, x0 + 3.5, top + s - 5, math.max(2.0, (s - 7) * f), 2.8, 1.2, cp);
      drawGaugeText(c, valTxt, Offset(cx, top + (s - 4.5) / 2), compact ? 7.6 : 9.8, valFg);
      return true;
    case 'punch_card':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 26.0 : 36.0;
      final bh = compact ? 20.0 : 27.0;
      final top = compact ? 13.0 : 17.0;
      final x0 = cx - bw / 2;
      c.drawPath(polyPath([Offset(x0 + 4.5, top), Offset(x0 + bw, top), Offset(x0 + bw, top + bh), Offset(x0, top + bh), Offset(x0, top + 4.5)]), tp);
      const cols = 4, rows = 3;
      final lit = pct == null ? 0 : (f * cols * rows).round();
      final gw = (bw - 6) / cols;
      final gh = (bh - 5) / rows;
      final inactive = Paint()..color = p.bgCard;
      for (var idx = 0; idx < cols * rows; idx++) {
        final ci = idx ~/ rows;
        final ri = idx % rows;
        c.drawRect(Rect.fromLTWH(x0 + 3 + ci * gw + 0.6, top + 2.5 + ri * gh + 0.6, gw - 1.4, gh - 1.4), (pct != null && idx < lit) ? cp : inactive);
      }
      return true;
    case 'vfd_bar_dual':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      const n = 6;
      final bw = compact ? 26.0 : 36.0;
      final top = compact ? 13.0 : 16.5;
      final bot = h - 1;
      const gap = 1.4;
      final sh = ((bot - top) - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final yy = bot - (i + 1) * sh - i * gap;
        for (final dx in [-bw / 2, 1.2]) {
          drawRRectFill(c, cx + dx, yy, bw / 2 - 1.2, sh, 0.8, (pct != null && i < lit) ? cp : tp);
        }
      }
      return true;
    case 'leaf_fill':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.0 : 15.5;
      final bot = h - 1;
      final hw = compact ? 9.0 : 12.5;
      final lf = Path()
        ..moveTo(cx, bot)
        ..cubicTo(cx - hw * 1.1, bot - (bot - top) * 0.4, cx - hw * 0.6, top + (bot - top) * 0.2, cx + hw * 0.25, top)
        ..cubicTo(cx + hw * 1.2, top + (bot - top) * 0.35, cx + hw * 0.9, bot - (bot - top) * 0.2, cx, bot)
        ..close();
      drawClippedShapeVertical(c, lf, cx - hw * 1.5, cx + hw * 1.5, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      c.drawLine(Offset(cx, bot - 1), Offset(cx + hw * 0.16, top + 3), strokeP(p.bgCard.withValues(alpha: 0.72), 1));
      return true;
    case 'mountain_peak':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final hw = compact ? 16.0 : 21.0;
      final shape = polyPath([Offset(cx - hw, bot), Offset(cx - hw * 0.35, top + (bot - top) * 0.32), Offset(cx, top + (bot - top) * 0.60), Offset(cx + hw * 0.32, top), Offset(cx + hw, bot)]);
      drawClippedShapeVertical(c, shape, cx - hw, cx + hw, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'moon_phase':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipPath(Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: pr - 0.5)));
        c.drawRect(Rect.fromLTWH(cx - pr, cy - pr, 2 * pr * f, 2 * pr), Paint()..color = col.withValues(alpha: 0.85));
        c.restore();
      }
      c.drawCircle(Offset(cx, cy), pr, strokeP(pct == null ? p.fgSec : col, 1.1));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.6 : 8.6, p);
      return true;
    case 'sun_rays':
      final pr = r + 1.0;
      const rays = 12;
      final lit = pct == null ? 0 : (f * rays).round();
      for (var i = 0; i < rays; i++) {
        final a = -math.pi / 2 + i * 2 * math.pi / rays;
        c.drawLine(Offset(cx + (pr - 2.6) * math.cos(a), cy + (pr - 2.6) * math.sin(a)), Offset(cx + (pr + 1.2) * math.cos(a), cy + (pr + 1.2) * math.sin(a)), strokeP((pct != null && i < lit) ? col : p.track, compact ? 2.0 : 2.6));
      }
      c.drawCircle(Offset(cx, cy), pr - 4, Paint()..color = (pct == null ? p.fgSec : col).withValues(alpha: 0.16));
      drawGaugeText(c, valTxt, Offset(cx, cy), vf - 0.6, valFg);
      return true;
    case 'bamboo_stalk':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      const n = 5;
      final bw = compact ? 10.0 : 14.0;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      const gap = 1.6;
      final sh = ((bot - top) - gap * (n - 1)) / n;
      final lit = pct == null ? 0 : (f * n).round();
      for (var i = 0; i < n; i++) {
        final yy = bot - (i + 1) * sh - i * gap;
        drawRRectFill(c, cx - bw / 2, yy, bw, sh, 1.4, (pct != null && i < lit) ? cp : tp);
        drawRRectFill(c, cx - bw / 2 - 1.2, yy - 0.5, bw + 2.4, 1.4, 0.7, Paint()..color = p.fgMuted.withValues(alpha: 0.5));
      }
      return true;
    case 'petal_bloom':
      final pr = r + 0.8;
      final lit = pct == null ? 0 : (f * 6).round();
      for (var i = 0; i < 6; i++) {
        final a = -math.pi / 2 + i * math.pi / 3;
        c.save();
        c.translate(cx + pr * 0.58 * math.cos(a), cy + pr * 0.58 * math.sin(a));
        c.rotate(a);
        c.drawOval(Rect.fromCenter(center: Offset.zero, width: pr * 0.84, height: pr * 0.50), (pct != null && i < lit) ? cp : tp);
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.4 : 8.4, p);
      return true;
    case 'honeycomb_cluster':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final cy2 = cy + (compact ? 4 : 5);
      final hr = compact ? 4.2 : 5.6;
      final dist = hr * 1.88;
      final cs = <Offset>[Offset(cx, cy2), ...List.generate(6, (i) => Offset(cx + dist * math.cos(-math.pi / 2 + i * math.pi / 3), cy2 + dist * math.sin(-math.pi / 2 + i * math.pi / 3)))];
      final lit = pct == null ? 0 : (f * 7).round();
      for (var i = 0; i < cs.length; i++) {
        c.drawPath(hexPath(cs[i], hr), (pct != null && i < lit) ? cp : tp);
      }
      return true;
    case 'wave_crest':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, tp);
      if (pct != null && f > 0) {
        c.save();
        c.clipPath(Path()..addOval(Rect.fromCircle(center: Offset(cx, cy), radius: pr - 0.8)));
        final ly = cy + pr - 2 * pr * f;
        final wp = Path()
          ..moveTo(cx - pr - 2, cy + pr + 2)
          ..lineTo(cx - pr - 2, ly)
          ..cubicTo(cx - pr * 0.4, ly - 5, cx + pr * 0.2, ly + 4, cx + pr + 2, ly - 2)
          ..lineTo(cx + pr + 2, cy + pr + 2)
          ..close();
        c.drawPath(wp, Paint()..color = col.withValues(alpha: 0.84));
        c.restore();
      }
      c.drawCircle(Offset(cx, cy), pr, strokeP(pct == null ? p.fgSec : col, 1.2));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.6 : 8.6, p);
      return true;
    case 'tree_rings':
      final pr = r + 1.0;
      final lit = pct == null ? 0 : (f * 5).round();
      for (var i = 1; i <= 5; i++) {
        c.drawCircle(Offset(cx, cy), pr * (i / 5), strokeP((pct != null && i <= lit) ? col : p.track, compact ? 1.3 : 1.8));
      }
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.4 : 8.4, p);
      return true;
    case 'beaker_fill':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final bw = compact ? 19.0 : 27.0;
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final x0 = cx - bw / 2;
      final shape = polyPath([Offset(x0 - 2.5, top), Offset(x0 + bw, top), Offset(x0 + bw, bot), Offset(x0, bot), Offset(x0, top + 2.5)]);
      drawClippedShapeVertical(c, shape, x0 - 3, x0 + bw, top, bot, pct == null ? 0 : f, col, tp, p.fgSec.withValues(alpha: 0.6));
      for (var i = 1; i < 4; i++) {
        final ty = bot - (bot - top) * (i / 4);
        c.drawLine(Offset(x0 + bw - 5, ty), Offset(x0 + bw - 1, ty), strokeP(p.bgCard.withValues(alpha: 0.72), 0.9));
      }
      return true;
    case 'erlenmeyer':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final nw = compact ? 4.0 : 5.5;
      final bw = compact ? 12.0 : 16.5;
      final ny = top + (bot - top) * 0.34;
      final shape = polyPath([Offset(cx - nw, top), Offset(cx + nw, top), Offset(cx + nw, ny), Offset(cx + bw, bot), Offset(cx - bw, bot), Offset(cx - nw, ny)]);
      drawClippedShapeVertical(c, shape, cx - bw, cx + bw, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'atom_orbit':
      final pr = r + 1.0;
      for (final rot in [d2r(45), d2r(-45)]) {
        c.save();
        c.translate(cx, cy);
        c.rotate(rot);
        final rect = Rect.fromCenter(center: Offset.zero, width: pr * 2, height: pr * 0.84);
        c.drawOval(rect, strokeP(p.track, 1.3));
        if (pct != null && f > 0) c.drawArc(rect, -math.pi / 2, 2 * math.pi * f, false, strokeP(col, 1.8));
        c.restore();
      }
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.5 : 8.5, p);
      return true;
    case 'prism_beam':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.5 : 16.0;
      final bot = h - 1;
      final hw = compact ? 11.5 : 16.5;
      c.drawLine(Offset(cx - hw - 5, (top + bot) / 2), Offset(cx - hw * 0.45, (top + bot) / 2), strokeP(p.fg.withValues(alpha: 0.45), 1.3));
      drawClippedShapeVertical(c, polyPath([Offset(cx, top), Offset(cx + hw, bot), Offset(cx - hw, bot)]), cx - hw, cx + hw, top, bot, pct == null ? 0 : f, col, tp, pct == null ? p.fgSec : col);
      return true;
    case 'petri_dish':
      final pr = r + 1.0;
      c.drawCircle(Offset(cx, cy), pr, strokeP(p.fgMuted.withValues(alpha: 0.45), 1));
      c.drawCircle(Offset(cx, cy), pr - 2.4, Paint()..color = p.track.withValues(alpha: 0.65));
      if (pct != null && f > 0) c.drawArc(Rect.fromCircle(center: Offset(cx, cy), radius: pr - 2.6), -math.pi / 2, 2 * math.pi * f, true, Paint()..color = col.withValues(alpha: 0.78));
      drawBadgePct(c, Offset(cx, cy), pct, compact ? 6.5 : 8.6, p);
      return true;
    case 'barometer_u':
      drawGaugeText(c, valTxt, Offset(cx, compact ? 5 : 6.5), topFs, valFg);
      final top = compact ? 12.5 : 16.0;
      final hw = compact ? 8.5 : 11.5;
      final bot = h - hw - 2;
      final uPath = Path()
        ..moveTo(cx - hw, top)
        ..lineTo(cx - hw, bot)
        ..arcToPoint(Offset(cx + hw, bot), radius: Radius.circular(hw), clockwise: false)
        ..lineTo(cx + hw, top);
      c.drawPath(uPath, strokeP(p.track, compact ? 4.2 : 5.4));
      if (pct != null) {
        final ly = bot - (bot - top) * (1.0 - f * 0.7);
        final ry = bot - (bot - top) * f;
        final fillP = Path()
          ..moveTo(cx - hw, ly)
          ..lineTo(cx - hw, bot)
          ..arcToPoint(Offset(cx + hw, bot), radius: Radius.circular(hw), clockwise: false)
          ..lineTo(cx + hw, ry);
        c.drawPath(fillP, strokeP(col, compact ? 2.6 : 3.4));
      }
      return true;
    case 'geiger_arc':
      final pr = r + 0.8;
      final st = d2r(175), sp = d2r(190);
      for (final u in [0.0, 0.08, 0.18, 0.30, 0.45, 0.62, 0.80, 1.0]) {
        final a = st + sp * u;
        c.drawLine(Offset(cx + (pr - 3) * math.cos(a), cy + (pr - 3) * math.sin(a)), Offset(cx + pr * math.cos(a), cy + pr * math.sin(a)), strokeP(u < 0.25 ? p.crit : (u < 0.55 ? p.warn : p.ok), 1.2));
      }
      if (pct != null) {
        final a = st + sp * f;
        c.drawLine(Offset(cx, cy), Offset(cx + (pr - 1.5) * math.cos(a), cy + (pr - 1.5) * math.sin(a)), strokeP(p.fg, 1.6));
      }
      drawGaugeText(c, valTxt, Offset(cx, cy + (compact ? 7 : 9.5)), vf - 0.5, valFg);
      return true;
    case 'periodic_tile':
      final s = compact ? 26.0 : 35.0;
      final top = (h - s) / 2;
      final x0 = cx - s / 2;
      drawRRectFill(c, x0, top, s, s, 2.5, Paint()..color = p.track.withValues(alpha: 0.6));
      drawRRectStroke(c, x0, top, s, s, 2.5, strokeP(pct == null ? p.fgSec : col, 1.2));
      drawRRectFill(c, x0 + 2, top + s - 4.8, s - 4, 2.8, 1, tp);
      if (pct != null && f > 0) drawRRectFill(c, x0 + 2, top + s - 4.8, math.max(2.0, (s - 4) * f), 2.8, 1, cp);
      drawGaugeText(c, valTxt, Offset(cx, top + s * 0.42), compact ? 8.2 : 10.6, valFg);
      return true;
  }
  return false;
}
