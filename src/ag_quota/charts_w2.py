"""Renderizadores Cairo — Onda 2 (50 estilos): energy, retro, nature, science."""

from __future__ import annotations

import math
from typing import Callable, Dict, Optional, Tuple

import cairo

_SideDrawFn = Callable[[cairo.Context, float, float, Optional[float], str, str, bool], None]
_RowDrawFn = Callable[[cairo.Context, float, float, float, float, Optional[float]], None]


def _make_renderers(h) -> Tuple[Dict[str, _SideDrawFn], Dict[str, _RowDrawFn]]:
    cf = h._clamp_frac
    qc = h.quota_color
    trk = h._set_track_source
    rr = h._rounded_rect
    dt = h._draw_centered_text
    fmt = h.fmt_pct
    sm = h._side_metrics
    sf = h._side_footer

    def _fg(): return h._COLOR_TEXT_STRONG
    def _sec(): return h._COLOR_TEXT_SEC
    def _muted(): return h._COLOR_TEXT_MUTED
    def _bg(): return h._COLOR_CARD_BG
    def _ok(): return h._COLOR_OK
    def _warn(): return h._COLOR_WARN
    def _crit(): return h._COLOR_CRIT
    def _txt_c(pct): return _fg() if pct is not None else _muted()

    def _arc(cr, cx, cy, r, a0, a1):
        cr.new_sub_path(); cr.arc(cx, cy, r, a0, a1)

    def _poly(cr, pts, close=True):
        cr.new_sub_path(); cr.move_to(*pts[0])
        for px, py in pts[1:]:
            cr.line_to(px, py)
        if close:
            cr.close_path()

    def _top_pct(cr, cx, pct, compact):
        dt(cr, cx, 5.5 if compact else 8.0, fmt(pct), 7.5 if compact else 10.0, _txt_c(pct), bold=True)

    def _badge_pct(cr, cx, cy, pct, fs, bg_col):
        t = fmt(pct); w_p = fs * (len(t) * 0.62 + 0.7); h_p = fs + 3.2
        rr(cr, cx - w_p / 2, cy - h_p / 2, w_p, h_p, h_p / 2)
        cr.set_source_rgba(*bg_col, 0.88); cr.fill()
        dt(cr, cx, cy, t, fs, _txt_c(pct), bold=True)

    # =========================================================================
    # 3.5 ENERGY (13)
    # =========================================================================

    def _bolt_fill(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot = (11.5, 32.5) if compact else (16.5, 50.0); sc = (bot - top) / 22.0
        pts = [(cx + 2*sc, top), (cx - 6*sc, top + 12*sc), (cx - 1*sc, top + 12*sc),
               (cx - 3*sc, bot), (cx + 6*sc, top + 9.5*sc), (cx + 0.5*sc, top + 9.5*sc)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - 10*sc, bot - fh, 20*sc, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.0); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _water_drop(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot = (12.0, 32.0) if compact else (17.0, 49.0); hw = 9.0 if compact else 13.5
        def _dp():
            cr.new_sub_path(); cr.move_to(cx, top)
            cr.curve_to(cx + hw * 1.4, top + (bot - top) * 0.55, cx + hw * 0.95, bot, cx, bot)
            cr.curve_to(cx - hw * 0.95, bot, cx - hw * 1.4, top + (bot - top) * 0.55, cx, top); cr.close_path()
        _dp(); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _dp(); cr.clip()
            ly = bot - (bot - top) * cf(pct)
            cr.new_sub_path(); cr.move_to(cx - hw*2, bot + 2); cr.line_to(cx - hw*2, ly)
            cr.curve_to(cx - hw*0.4, ly - 2.0, cx + hw*0.4, ly + 2.0, cx + hw*2, ly); cr.line_to(cx + hw*2, bot + 2); cr.close_path()
            cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _dp(); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _tank_sight_glass(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (18.0, 12.5, 31.5) if compact else (26.0, 17.5, 49.0); x0 = cx - bw / 2
        rr(cr, x0, top, bw, bot - top, 2.8); trk(cr, 0.85); cr.fill()
        vw = 6.5 if compact else 9.0; rr(cr, cx - vw/2, top + 2.5, vw, bot - top - 5.0, 2.0)
        cr.set_source_rgb(*_bg()); cr.fill()
        if pct is not None and pct > 0:
            ih = (bot - top - 6.0) * cf(pct)
            rr(cr, cx - vw/2 + 0.8, bot - 3.0 - ih, vw - 1.6, max(2.0, ih), 1.4); cr.set_source_rgb(*qc(pct)); cr.fill()
        cr.set_line_width(1.0); trk(cr, 1.9)
        for i in range(1, 5):
            ty = top + (bot - top) * (i / 5.0)
            cr.move_to(x0 + 1.5, ty); cr.line_to(x0 + 4.0, ty)
            cr.move_to(x0 + bw - 4.0, ty); cr.line_to(x0 + bw - 1.5, ty)
        cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _wave_pool(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, 2.5); trk(cr, 0.95); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); rr(cr, x, by, w, bh, 2.5); cr.clip()
            fx = x + w * f
            cr.new_sub_path(); cr.move_to(x, by); cr.line_to(fx, by)
            cr.curve_to(fx + 3.0, by + bh * 0.33, fx - 3.0, by + bh * 0.67, fx, by + bh)
            cr.line_to(x, by + bh); cr.close_path(); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        rr(cr, x, by, w, bh, 2.5); cr.set_line_width(0.9); trk(cr, 1.7); cr.stroke()

    def _solar_panel(cr, x, y, w, hh, pct):
        cols, rows = 5, 2; bh = min(hh - 2.0, 10.0); by = y + (hh - bh) / 2; sk = 3.0
        pts = [(x + sk, by), (x + w, by), (x + w - sk, by + bh), (x, by + bh)]
        _poly(cr, pts); trk(cr, 0.95); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            cr.rectangle(x, by, w * cf(pct), bh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        cr.set_line_width(0.9); cr.set_source_rgb(*_bg())
        for c in range(1, cols):
            t = c / cols; cr.move_to(x + sk + (w - sk)*t, by); cr.line_to(x + (w - sk)*t, by + bh)
        cr.move_to(x + sk/2, by + bh/2); cr.line_to(x + w - sk/2, by + bh/2); cr.stroke()

    def _turbine_fan(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 1.8)
        _top_pct(cr, cx, pct, compact); cy2 = cy + (3.0 if compact else 4.0)
        lit = int(round(cf(pct) * 4)) if pct is not None else 0; col = qc(pct)
        for i in range(4):
            a = -math.pi / 2 + i * math.pi / 2
            cr.save(); cr.translate(cx, cy2); cr.rotate(a)
            cr.new_sub_path(); cr.move_to(0, 0)
            cr.curve_to(pr * 0.45, -pr * 0.25, pr * 0.45, -pr * 0.72, 0, -pr * 0.85)
            cr.curve_to(-pr * 0.25, -pr * 0.55, -pr * 0.20, -pr * 0.22, 0, 0); cr.close_path()
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill(); cr.restore()
        _arc(cr, cx, cy2, 2.8, 0, 2 * math.pi); cr.set_source_rgb(*_fg()); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _capacitor_plates(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        pw, top, bot = (24.0, 13.0, 31.0) if compact else (36.0, 18.0, 48.0); x0 = cx - pw / 2
        cr.set_line_width(2.4); trk(cr, 2.1)
        cr.move_to(x0, top); cr.line_to(x0, bot); cr.move_to(x0 + pw, top); cr.line_to(x0 + pw, bot); cr.stroke()
        n = 5; lit = int(round(cf(pct) * n)) if pct is not None else 0; gap = 1.6
        sh = ((bot - top) - gap * (n - 1)) / n
        for i in range(n):
            yy = bot - (i + 1) * sh - i * gap
            rr(cr, x0 + 3.2, yy, pw - 6.4, sh, 1.0)
            cr.set_source_rgb(*qc(pct)) if (pct is not None and i < lit) else trk(cr, 0.9)
            cr.fill()
        sf(cr, cx, label, rst, compact)

    def _plug_charge_bar(cr, x, y, w, hh, pct):
        cy = y + hh / 2; pw = 7.0; bh = min(hh - 4.0, 7.6)
        # Pinos
        cr.set_line_width(1.3); trk(cr, 2.0)
        cr.move_to(x, cy - 2.0); cr.line_to(x + 3.0, cy - 2.0)
        cr.move_to(x, cy + 2.0); cr.line_to(x + 3.0, cy + 2.0); cr.stroke()
        rr(cr, x + 2.5, cy - 4.0, pw, 8.0, 1.8); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.fill()
        bx = x + pw + 4.0; bw = max(12.0, w - pw - 4.0)
        rr(cr, bx, cy - bh / 2, bw, bh, bh / 2); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, bx, cy - bh / 2, max(2.5, bw * cf(pct)), bh, bh / 2); cr.set_source_rgb(*qc(pct)); cr.fill()

    def _level_bubble(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.0); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, bh / 2); trk(cr, 0.85); cr.fill()
        if pct is not None:
            bw = 9.0; bx = x + (w - bw) * cf(pct)
            rr(cr, bx, by + 1.4, bw, bh - 2.8, (bh - 2.8) / 2); cr.set_source_rgb(*qc(pct)); cr.fill()
        cr.set_line_width(1.0); cr.set_source_rgba(*_fg(), 0.55)
        for off in (-6.0, 6.0):
            cr.move_to(x + w / 2 + off, by); cr.line_to(x + w / 2 + off, by + bh)
        cr.stroke()

    def _pipette_drop(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, hw = (12.0, 32.0, 5.0) if compact else (17.0, 49.0, 7.5)
        mid = bot - (bot - top) * 0.32
        pts = [(cx - hw, top), (cx + hw, top), (cx + hw, mid), (cx, bot), (cx - hw, mid)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - hw - 1, bot - fh, hw * 2 + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.0); trk(cr, 1.8); cr.stroke()
        for i in range(1, 4):
            ty = top + (mid - top) * (i / 4.0)
            cr.move_to(cx + hw * 0.25, ty); cr.line_to(cx + hw, ty)
        cr.set_line_width(0.8); cr.set_source_rgba(*_bg(), 0.7); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _lava_column(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (12.0, 12.0, 32.0) if compact else (18.0, 17.0, 49.0); x0 = cx - bw / 2
        rr(cr, x0, top, bw, bot - top, bw / 2); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); rr(cr, x0, top, bw, bot - top, bw / 2); cr.clip()
            ly = bot - (bot - top) * cf(pct)
            cr.new_sub_path(); cr.move_to(x0, bot); cr.line_to(x0, ly)
            cr.curve_to(cx - bw * 0.2, ly + 2.8, cx + bw * 0.2, ly + 2.8, x0 + bw, ly)
            cr.line_to(x0 + bw, bot); cr.close_path(); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.rectangle(x0 + 2.0, ly + 1.0, 2.0, bot - ly); cr.set_source_rgba(1, 1, 1, 0.22); cr.fill()
            cr.restore()
        sf(cr, cx, label, rst, compact)

    def _hydro_dam(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2
        wall = [(x + w * 0.80, by), (x + w, by), (x + w, by + bh), (x + w * 0.72, by + bh)]
        water_w = w * 0.78
        rr(cr, x, by + 1.0, water_w, bh - 1.0, 1.5); trk(cr, 0.85); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x, by + 1.0, max(2.0, water_w * cf(pct)), bh - 1.0, 1.5); cr.set_source_rgb(*qc(pct)); cr.fill()
        _poly(cr, wall); cr.set_source_rgba(*_sec(), 0.65); cr.fill()

    def _coil_spring(cr, x, y, w, hh, pct):
        peaks = 7; n = peaks * 2 + 1; cy = y + hh / 2; amp = min(hh / 2 - 2.0, 4.6)
        pts = [(x + w * (i / (n - 1)), cy + (0 if (i == 0 or i == n - 1) else (-amp if i % 2 == 1 else amp))) for i in range(n)]
        _poly(cr, pts, close=False); cr.set_line_width(1.6); cr.set_line_join(cairo.LINE_JOIN_ROUND); trk(cr, 1.1); cr.stroke()
        if pct is not None and pct > 0:
            cr.save(); cr.rectangle(x, y, max(2.0, w * cf(pct)), hh); cr.clip()
            _poly(cr, pts, close=False); cr.set_line_width(1.9); cr.set_source_rgb(*qc(pct)); cr.stroke(); cr.restore()

    # =========================================================================
    # 3.6 RETRO & CLI (13)
    # =========================================================================

    def _crt_scanbar(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.0); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, 1.5); trk(cr, 0.95); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x, by, max(2.5, w * cf(pct)), bh, 1.5); cr.set_source_rgb(*qc(pct)); cr.fill()
        cr.set_line_width(1.0); cr.set_source_rgb(*_bg())
        for frac_y in (0.33, 0.66):
            sy = by + bh * frac_y; cr.move_to(x, sy); cr.line_to(x + w, sy)
        cr.stroke()

    def _cassette_spools(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2; cy = by + bh / 2
        rr(cr, x, by, w, bh, 2.0); trk(cr, 0.85); cr.fill()
        rr(cr, x, by, w, bh, 2.0); cr.set_line_width(0.9); trk(cr, 1.8); cr.stroke()
        win_x, win_w = x + 10.0, max(10.0, w - 20.0)
        rr(cr, win_x, by + 2.5, win_w, bh - 5.0, 1.2); cr.set_source_rgb(*_bg()); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, win_x, by + 2.5, max(2.0, win_w * cf(pct)), bh - 5.0, 1.2); cr.set_source_rgb(*qc(pct)); cr.fill()
        for sx in (x + 5.0, x + w - 5.0):
            _arc(cr, sx, cy, 2.6, 0, 2 * math.pi); cr.set_source_rgba(*_fg(), 0.7); cr.fill()

    def _nixie_pill(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; bw, top, bot = (30.0, 8.0, 32.0) if compact else (44.0, 11.0, 48.0); x0 = cx - bw / 2
        rr(cr, x0, top, bw, bot - top - 3.0, bw * 0.34); trk(cr, 0.7); cr.fill()
        rr(cr, x0, top, bw, bot - top - 3.0, bw * 0.34); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        rr(cr, x0 + 2.0, bot - 4.0, bw - 4.0, 4.0, 1.0); trk(cr, 2.2); cr.fill()
        # Grade filamento
        cr.set_line_width(0.5); trk(cr, 0.8)
        for dx in (-6, 0, 6):
            cr.move_to(cx + dx, top + 3.0); cr.line_to(cx + dx, bot - 5.0)
        cr.stroke()
        dt(cr, cx, (top + bot - 3.0) / 2, fmt(pct), 8.2 if compact else 11.2, qc(pct) if pct is not None else _muted(), bold=True)
        sf(cr, cx, label, rst, compact)

    def _floppy_disk(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        sz, top = (20.0, 12.0) if compact else (30.0, 17.5); x0 = cx - sz / 2; c = 4.0
        pts = [(x0, top), (x0 + sz - c, top), (x0 + sz, top + c), (x0 + sz, top + sz), (x0, top + sz)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        # Obturador metalico superior
        rr(cr, x0 + sz * 0.22, top, sz * 0.50, sz * 0.34, 1.0); trk(cr, 1.8); cr.fill()
        # Etiqueta inferior preenchida
        lx, ly, lw, lh = x0 + 2.5, top + sz * 0.44, sz - 5.0, sz * 0.50
        rr(cr, lx, ly, lw, lh, 1.0); cr.set_source_rgb(*_bg()); cr.fill()
        if pct is not None and pct > 0:
            fh = lh * cf(pct); cr.rectangle(lx, ly + lh - fh, lw, fh); cr.set_source_rgb(*qc(pct)); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _ascii_hash_bar(cr, x, y, w, hh, pct):
        n = 12; gap = 1.0; sw = max(1.5, (w - gap * (n - 1)) / n); bh = min(hh - 3.0, 8.5); by = y + (hh - bh) / 2
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            cr.rectangle(x + i * (sw + gap), by, sw, bh)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 0.85)
            cr.fill()

    def _ansi_block_bar(cr, x, y, w, hh, pct):
        n = 8; gap = 1.5; sw = (w - gap * (n - 1)) / n; bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2
        tot = cf(pct) * n if pct is not None else 0.0; col = qc(pct)
        for i in range(n):
            ox = x + i * (sw + gap)
            part = tot - i
            if pct is not None and part >= 0.85:
                cr.rectangle(ox, by, sw, bh); cr.set_source_rgb(*col); cr.fill()
            elif pct is not None and part > 0.15:
                cr.rectangle(ox, by, sw, bh); trk(cr, 0.7); cr.fill()
                for dy in (1.5, bh - 2.5):
                    for dx in (1.2, sw - 2.2):
                        cr.rectangle(ox + dx, by + dy, 1.4, 1.4); cr.set_source_rgb(*col); cr.fill()
            else:
                cr.rectangle(ox, by, sw, bh); trk(cr, 0.85); cr.fill()

    def _tape_ticker(cr, x, y, w, hh, pct):
        n = 8; bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2; cy = by + bh / 2
        rr(cr, x, by, w, bh, 1.2); trk(cr, 0.65); cr.fill()
        step = w / n; r = min(step * 0.30, 2.3); lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            _arc(cr, x + step * (i + 0.5), cy, r, 0, 2 * math.pi)
            if pct is not None and i < lit:
                cr.set_source_rgb(*col); cr.fill()
            else:
                cr.set_source_rgb(*_bg()); cr.fill()
                _arc(cr, x + step * (i + 0.5), cy, r, 0, 2 * math.pi); cr.set_line_width(0.8); trk(cr, 1.5); cr.stroke()

    def _seven_seg_bar(cr, x, y, w, hh, pct):
        n = 10; gap = 1.4; sw = (w - gap * (n - 1) - 3.0) / n; bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2; sk = 2.6
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            ox = x + i * (sw + gap)
            _poly(cr, [(ox + sk, by), (ox + sw + sk, by), (ox + sw, by + bh), (ox, by + bh)])
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill()

    def _scope_grid_bar(cr, x, y, w, hh, pct):
        cy = y + hh / 2; cr.set_line_width(0.5); trk(cr, 1.0)
        for i in range(7):
            gx = x + w * (i / 6.0); cr.move_to(gx, y + 2); cr.line_to(gx, y + hh - 2)
        cr.move_to(x, cy); cr.line_to(x + w, cy); cr.stroke()
        if pct is not None:
            px = x + max(5.0, min(w - 3.0, w * cf(pct)))
            pts = [(x, cy), (max(x, px - 5.0), cy), (max(x, px - 2.5), y + 2.5), (px, cy + 2.5), (px + 1.5, cy)]
            _poly(cr, pts, close=False); cr.set_line_width(1.9); cr.set_source_rgb(*qc(pct)); cr.stroke()

    def _keycap_fill(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; sz = 25.0 if compact else 36.0; top = 7.0 if compact else 11.0; x0 = cx - sz / 2
        rr(cr, x0, top, sz, sz, 4.5); trk(cr, 1.0); cr.fill()
        rr(cr, x0 + 3.0, top + 2.0, sz - 6.0, sz - 8.5, 3.0); cr.set_source_rgb(*_bg()); cr.fill()
        rr(cr, x0 + 3.5, top + sz - 5.0, sz - 7.0, 2.8, 1.2); trk(cr, 1.5); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x0 + 3.5, top + sz - 5.0, max(2.0, (sz - 7.0) * cf(pct)), 2.8, 1.2); cr.set_source_rgb(*qc(pct)); cr.fill()
        dt(cr, cx, top + (sz - 4.5) / 2, fmt(pct), 7.6 if compact else 10.2, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _terminal_prompt(cr, x, y, w, hh, pct):
        cy = y + hh / 2
        _poly(cr, [(x, cy - 3.6), (x + 4.0, cy), (x, cy + 3.6)], close=False)
        cr.set_line_width(1.6); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        bx = x + 7.5; bw = max(12.0, w - 11.0)
        cr.set_line_width(2.6); cr.move_to(bx, cy + 2.0); cr.line_to(bx + bw, cy + 2.0); trk(cr, 1.0); cr.stroke()
        if pct is not None:
            px = bx + bw * cf(pct); col = qc(pct)
            cr.move_to(bx, cy + 2.0); cr.line_to(px, cy + 2.0); cr.set_source_rgb(*col); cr.stroke()
            cr.rectangle(px - 1.0, cy - 4.0, 3.6, 7.6); cr.set_source_rgb(*col); cr.fill()

    def _punch_card(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, bh, top = (26.0, 19.0, 12.5) if compact else (38.0, 28.0, 18.0); x0 = cx - bw / 2
        pts = [(x0 + 4.5, top), (x0 + bw, top), (x0 + bw, top + bh), (x0, top + bh), (x0, top + 4.5)]
        _poly(cr, pts); trk(cr, 0.85); cr.fill()
        cols, rows = 4, 3; lit = int(round(cf(pct) * cols * rows)) if pct is not None else 0
        gw = (bw - 6.0) / cols; gh = (bh - 5.0) / rows
        for idx in range(cols * rows):
            c_i, r_i = divmod(idx, rows)
            cr.rectangle(x0 + 3.0 + c_i * gw + 0.6, top + 2.5 + r_i * gh + 0.6, gw - 1.4, gh - 1.4)
            cr.set_source_rgb(*qc(pct)) if (pct is not None and idx < lit) else cr.set_source_rgb(*_bg())
            cr.fill()
        sf(cr, cx, label, rst, compact)

    def _vfd_bar_dual(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        n = 6; bw, top, bot, gap = (26.0, 12.5, 31.5, 1.4) if compact else (38.0, 17.5, 48.0, 2.0)
        sh = ((bot - top) - gap * (n - 1)) / n; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            yy = bot - (i + 1) * sh - i * gap
            for dx in (-bw / 2, 1.2):
                rr(cr, cx + dx, yy, bw / 2 - 1.2, sh, 0.8)
                cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
                cr.fill()
        sf(cr, cx, label, rst, compact)

    # =========================================================================
    # 3.7 NATURE (12)
    # =========================================================================

    def _leaf_fill(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot = (11.5, 32.0) if compact else (16.5, 49.0); hw = 9.0 if compact else 13.5
        def _lf():
            cr.new_sub_path(); cr.move_to(cx, bot)
            cr.curve_to(cx - hw * 1.1, bot - (bot-top)*0.4, cx - hw * 0.6, top + (bot-top)*0.2, cx + hw * 0.25, top)
            cr.curve_to(cx + hw * 1.2, top + (bot-top)*0.35, cx + hw * 0.9, bot - (bot-top)*0.2, cx, bot); cr.close_path()
        _lf(); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _lf(); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - hw*2, bot - fh, hw*4, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        cr.set_line_width(1.0); cr.set_source_rgba(*_bg(), 0.72)
        cr.move_to(cx, bot - 1.0); cr.line_to(cx + hw * 0.16, top + 3.0); cr.stroke()
        _lf(); cr.set_line_width(1.0); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _mountain_peak(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, hw = (12.0, 31.5, 16.0) if compact else (17.0, 49.0, 23.0)
        pts = [(cx - hw, bot), (cx - hw * 0.35, top + (bot - top) * 0.32), (cx, top + (bot - top) * 0.60),
               (cx + hw * 0.32, top), (cx + hw, bot)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - hw - 1, bot - fh, hw * 2 + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.0); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _moon_phase(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _arc(cr, cx, cy, pr - 0.5, 0, 2 * math.pi); cr.clip()
            f = cf(pct); off = (1.0 - f) * pr * 2.0
            cr.rectangle(cx - pr, cy - pr, 2 * pr - off, 2 * pr); cr.set_source_rgba(*qc(pct), 0.85); cr.fill(); cr.restore()
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.8 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _sun_rays(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0); rays = 12; lit = int(round(cf(pct) * rays)) if pct is not None else 0; col = qc(pct)
        cr.set_line_width(2.0 if compact else 2.8); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(rays):
            a = -math.pi / 2 + i * 2 * math.pi / rays
            cr.move_to(cx + (pr - 2.6) * math.cos(a), cy + (pr - 2.6) * math.sin(a))
            cr.line_to(cx + (pr + 1.2) * math.cos(a), cy + (pr + 1.2) * math.sin(a))
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.stroke()
        _arc(cr, cx, cy, pr - 4.0, 0, 2 * math.pi); cr.set_source_rgba(*(col if pct is not None else _sec()), 0.16); cr.fill()
        dt(cr, cx, cy, fmt(pct), vf - 0.6, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _bamboo_stalk(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        n = 5; bw, top, bot, gap = (10.0, 12.0, 32.0, 1.6) if compact else (14.0, 17.0, 49.0, 2.2)
        sh = ((bot - top) - gap * (n - 1)) / n; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            yy = bot - (i + 1) * sh - i * gap
            rr(cr, cx - bw / 2, yy, bw, sh, 1.4); cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0); cr.fill()
            rr(cr, cx - bw / 2 - 1.2, yy - 0.5, bw + 2.4, 1.4, 0.7); trk(cr, 1.7); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _petal_bloom(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.8 if compact else 1.8); lit = int(round(cf(pct) * 6)) if pct is not None else 0; col = qc(pct)
        for i in range(6):
            a = -math.pi / 2 + i * math.pi / 3
            cr.save(); cr.translate(cx + pr * 0.58 * math.cos(a), cy + pr * 0.58 * math.sin(a)); cr.rotate(a)
            cr.scale(pr * 0.42, pr * 0.25); _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 0.95)
            cr.fill()
        _badge_pct(cr, cx, cy, pct, 6.4 if compact else 8.6, _bg())
        sf(cr, cx, label, rst, compact)

    def _honeycomb_cluster(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        _top_pct(cr, cx, pct, compact); cy2 = cy + (3.0 if compact else 4.0)
        hr = 4.2 if compact else 6.0; dist = hr * 1.88
        centers = [(cx, cy2)] + [(cx + dist * math.cos(-math.pi/2 + i*math.pi/3), cy2 + dist * math.sin(-math.pi/2 + i*math.pi/3)) for i in range(6)]
        lit = int(round(cf(pct) * 7)) if pct is not None else 0; col = qc(pct)
        for i, (hx, hy) in enumerate(centers):
            h._hexagon_path(cr, hx, hy, hr)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill()
        sf(cr, cx, label, rst, compact)

    def _wave_crest(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 0.85); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _arc(cr, cx, cy, pr - 0.8, 0, 2 * math.pi); cr.clip()
            ly = cy + pr - 2 * pr * cf(pct)
            cr.new_sub_path(); cr.move_to(cx - pr - 2, cy + pr + 2); cr.line_to(cx - pr - 2, ly)
            cr.curve_to(cx - pr * 0.4, ly - 5.0, cx + pr * 0.2, ly + 4.0, cx + pr + 2, ly - 2.0)
            cr.line_to(cx + pr + 2, cy + pr + 2); cr.close_path(); cr.set_source_rgba(*qc(pct), 0.84); cr.fill(); cr.restore()
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.set_line_width(1.2); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.7 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _tree_rings(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0); lit = int(round(cf(pct) * 5)) if pct is not None else 0; col = qc(pct)
        cr.set_line_width(1.3 if compact else 1.8)
        for i in range(1, 6):
            _arc(cr, cx, cy, pr * (i / 5.0), 0, 2 * math.pi)
            cr.set_source_rgb(*col) if (pct is not None and i <= lit) else trk(cr, 0.9)
            cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.5 if compact else 8.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _feather_bar(cr, x, y, w, hh, pct):
        cy = y + hh / 2; n = 10; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        cr.set_line_width(1.2); trk(cr, 1.8); cr.move_to(x, cy); cr.line_to(x + w, cy); cr.stroke()
        for i in range(n):
            bx = x + 3.0 + (w - 6.0) * (i / (n - 1)); amp = min(hh / 2 - 1.5, 4.8) * (0.45 + 0.55 * math.sin(math.pi * (i + 0.5) / n))
            cr.set_line_width(1.4); cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.move_to(bx, cy); cr.line_to(bx + 2.8, cy - amp)
            cr.move_to(bx, cy); cr.line_to(bx + 2.8, cy + amp); cr.stroke()

    def _tide_steps(cr, x, y, w, hh, pct):
        bot = y + hh - 2.0; f = cf(pct); col = qc(pct)
        for idx, alpha in enumerate((0.35, 0.62, 1.0)):
            ah = (hh - 3.5) * (0.35 + 0.30 * idx)
            cr.new_sub_path(); cr.move_to(x, bot); cr.line_to(x, bot - ah * 0.7)
            cr.curve_to(x + w * 0.33, bot - ah * 1.15, x + w * 0.66, bot - ah * 0.35, x + w, bot - ah * 0.85)
            cr.line_to(x + w, bot); cr.close_path(); trk(cr, 0.45 * alpha); cr.fill()
            if pct is not None and f > 0:
                cr.save(); cr.rectangle(x, y, max(2.0, w * f), hh); cr.clip()
                cr.new_sub_path(); cr.move_to(x, bot); cr.line_to(x, bot - ah * 0.7)
                cr.curve_to(x + w * 0.33, bot - ah * 1.15, x + w * 0.66, bot - ah * 0.35, x + w, bot - ah * 0.85)
                cr.line_to(x + w, bot); cr.close_path(); cr.set_source_rgba(*col, alpha); cr.fill(); cr.restore()

    def _aurora_ribbon(cr, x, y, w, hh, pct):
        cy = y + hh / 2; amp = min(hh / 2 - 2.5, 3.6)
        def _sp():
            cr.new_sub_path(); cr.move_to(x, cy)
            cr.curve_to(x + w * 0.25, cy - amp * 2.0, x + w * 0.50, cy + amp * 2.0, x + w * 0.75, cy - amp * 1.2)
            cr.curve_to(x + w * 0.88, cy, x + w * 0.95, cy + amp * 0.5, x + w, cy)
        _sp(); cr.set_line_width(4.2); cr.set_line_cap(cairo.LINE_CAP_ROUND); trk(cr, 0.95); cr.stroke()
        if pct is not None and pct > 0:
            cr.save(); cr.rectangle(x, y, max(3.0, w * cf(pct)), hh); cr.clip()
            _sp(); cr.set_line_width(4.5); cr.set_source_rgba(*qc(pct), 0.88); cr.stroke(); cr.restore()

    # =========================================================================
    # 3.8 SCIENCE (12)
    # =========================================================================

    def _beaker_fill(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (19.0, 12.5, 31.5) if compact else (28.0, 17.5, 49.0); x0 = cx - bw / 2
        pts = [(x0 - 2.5, top), (x0 + bw, top), (x0 + bw, bot), (x0, bot), (x0, top + 2.5)]
        _poly(cr, pts); trk(cr, 0.85); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top - 2.0) * cf(pct); cr.rectangle(x0 - 3, bot - fh, bw + 6, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.1); trk(cr, 1.9); cr.stroke()
        cr.set_line_width(0.9); cr.set_source_rgba(*_bg(), 0.75)
        for i in range(1, 4):
            ty = bot - (bot - top) * (i / 4.0); cr.move_to(x0 + bw - 5.0, ty); cr.line_to(x0 + bw - 1.0, ty)
        cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _erlenmeyer(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, nw, bw = (12.0, 31.5, 4.0, 12.0) if compact else (17.0, 49.0, 5.8, 17.5)
        ny = top + (bot - top) * 0.34
        pts = [(cx - nw, top), (cx + nw, top), (cx + nw, ny), (cx + bw, bot), (cx - bw, bot), (cx - nw, ny)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - bw - 1, bot - fh, bw * 2 + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _test_tube_h(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.5); by = y + (hh - bh) / 2; r = bh / 2
        cr.new_sub_path(); cr.move_to(x, by); cr.line_to(x + w - r, by)
        cr.arc(x + w - r, by + r, r, -math.pi / 2, math.pi / 2); cr.line_to(x, by + bh); cr.close_path()
        trk(cr, 0.95); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); cr.new_sub_path(); cr.move_to(x, by); cr.line_to(x + w - r, by)
            cr.arc(x + w - r, by + r, r, -math.pi / 2, math.pi / 2); cr.line_to(x, by + bh); cr.close_path(); cr.clip()
            cr.rectangle(x, by, w * cf(pct), bh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        cr.set_line_width(1.0); cr.set_source_rgba(*_bg(), 0.72)
        for i in range(1, 5):
            tx = x + (w - r) * (i / 5.0); cr.move_to(tx, by); cr.line_to(tx, by + 3.2)
        cr.stroke()

    def _atom_orbit(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.4 if compact else 2.2); f = cf(pct); col = qc(pct)
        for rot in (math.radians(45), math.radians(-45)):
            cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(pr, pr * 0.42)
            _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
            cr.set_line_width(1.3); trk(cr, 1.2); cr.stroke()
            if pct is not None and f > 0:
                cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(pr, pr * 0.42)
                _arc(cr, 0, 0, 1.0, -math.pi / 2, -math.pi / 2 + 2 * math.pi * f); cr.restore()
                cr.set_line_width(1.8); cr.set_source_rgb(*col); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.6 if compact else 8.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _dna_helix(cr, x, y, w, hh, pct):
        cy = y + hh / 2; amp = min(hh / 2 - 2.0, 4.2); n = 8; f = cf(pct); col = qc(pct); lit = int(round(f * n)) if pct is not None else 0
        for i in range(n):
            bx = x + 3.0 + (w - 6.0) * (i / (n - 1)); s = math.sin(i * 1.1)
            cr.set_line_width(1.3); cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.move_to(bx, cy - s * amp); cr.line_to(bx, cy + s * amp); cr.stroke()
        for ph in (0.0, math.pi):
            pts = [(x + 3.0 + (w - 6.0) * (k / 20.0), cy + math.sin((k / 20.0) * (n - 1) * 1.1 + ph) * amp) for k in range(21)]
            _poly(cr, pts, close=False); cr.set_line_width(1.2); trk(cr, 1.5); cr.stroke()
            if pct is not None and f > 0:
                cr.save(); cr.rectangle(x, y, max(3.0, w * f), hh); cr.clip()
                _poly(cr, pts, close=False); cr.set_line_width(1.5); cr.set_source_rgb(*col); cr.stroke(); cr.restore()

    def _prism_beam(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, hw = (12.0, 31.5, 11.5) if compact else (17.0, 49.0, 17.5)
        pts = [(cx, top), (cx + hw, bot), (cx - hw, bot)]
        cr.set_line_width(1.3); cr.set_source_rgba(*_fg(), 0.45)
        cr.move_to(cx - hw - 5.0, (top + bot) / 2); cr.line_to(cx - hw * 0.45, (top + bot) / 2); cr.stroke()
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - hw - 1, bot - fh, hw * 2 + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _petri_dish(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.set_line_width(1.0); trk(cr, 1.8); cr.stroke()
        _arc(cr, cx, cy, pr - 2.4, 0, 2 * math.pi); trk(cr, 0.7); cr.fill()
        if pct is not None and pct > 0:
            cr.new_sub_path(); cr.move_to(cx, cy); cr.arc(cx, cy, pr - 2.6, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cf(pct))
            cr.close_path(); cr.set_source_rgba(*qc(pct), 0.78); cr.fill()
        _badge_pct(cr, cx, cy, pct, 6.7 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _molecule_chain(cr, x, y, w, hh, pct):
        cy = y + hh / 2; n = 5; pts = [(x + 4.0 + (w - 8.0) * (i / (n - 1)), cy + (-2.8 if i % 2 == 1 else 2.8)) for i in range(n)]
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n - 1):
            cr.set_line_width(1.4); cr.set_source_rgb(*col) if (pct is not None and i + 1 < lit) else trk(cr, 1.1)
            cr.move_to(*pts[i]); cr.line_to(*pts[i + 1]); cr.stroke()
        for i, (px, py) in enumerate(pts):
            _arc(cr, px, py, 2.8, 0, 2 * math.pi)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.4)
            cr.fill()

    def _barometer_u(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, hw = (12.0, 28.5, 8.5) if compact else (17.0, 44.0, 12.0)
        cr.set_line_width(4.2 if compact else 5.8); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.new_sub_path(); cr.move_to(cx - hw, top); cr.line_to(cx - hw, bot - 4.0)
        cr.arc(cx, bot - 4.0, hw, math.pi, 0); cr.line_to(cx + hw, top); trk(cr, 1.0); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct)
            ly = bot - 4.0 - (bot - 4.0 - top) * (1.0 - f * 0.7)
            ry = bot - 4.0 - (bot - 4.0 - top) * f
            cr.new_sub_path(); cr.move_to(cx - hw, ly); cr.line_to(cx - hw, bot - 4.0)
            cr.arc(cx, bot - 4.0, hw, math.pi, 0); cr.line_to(cx + hw, ry)
            cr.set_line_width(2.6 if compact else 3.6); cr.set_source_rgb(*col); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _micro_slide(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, 1.2); trk(cr, 0.7); cr.fill()
        rr(cr, x, by, w, bh, 1.2); cr.set_line_width(0.8); trk(cr, 1.5); cr.stroke()
        cx0, cw = x + w * 0.14, w * 0.72
        cr.rectangle(cx0, by + 1.5, cw, bh - 3.0); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.rectangle(cx0, by + 1.5, max(2.0, cw * cf(pct)), bh - 3.0); cr.set_source_rgb(*qc(pct)); cr.fill()

    def _geiger_arc(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 1.8); st, sp = math.radians(175), math.radians(190)
        for u in (0.0, 0.08, 0.18, 0.30, 0.45, 0.62, 0.80, 1.0):
            a = st + sp * u
            cr.set_line_width(1.2); cr.set_source_rgb(*(_crit() if u < 0.25 else (_warn() if u < 0.55 else _ok())))
            cr.move_to(cx + (pr - 3.0) * math.cos(a), cy + (pr - 3.0) * math.sin(a))
            cr.line_to(cx + pr * math.cos(a), cy + pr * math.sin(a)); cr.stroke()
        if pct is not None:
            a = st + sp * cf(pct)
            cr.set_line_width(1.6); cr.move_to(cx, cy); cr.line_to(cx + (pr - 1.5) * math.cos(a), cy + (pr - 1.5) * math.sin(a))
            cr.set_source_rgb(*_fg()); cr.stroke()
        dt(cr, cx, cy + (7.0 if compact else 10.0), fmt(pct), vf - 0.4, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _periodic_tile(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; sz = 25.0 if compact else 36.0; top = 6.5 if compact else 10.0; x0 = cx - sz / 2
        rr(cr, x0, top, sz, sz, 2.5); trk(cr, 0.75); cr.fill()
        rr(cr, x0, top, sz, sz, 2.5); cr.set_line_width(1.2); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        rr(cr, x0 + 2.0, top + sz - 4.8, sz - 4.0, 2.8, 1.0); trk(cr, 1.3); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x0 + 2.0, top + sz - 4.8, max(2.0, (sz - 4.0) * cf(pct)), 2.8, 1.0); cr.set_source_rgb(*qc(pct)); cr.fill()
        dt(cr, cx, top + sz * 0.42, fmt(pct), 8.2 if compact else 11.0, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    side = {
        "bolt_fill": _bolt_fill, "water_drop": _water_drop, "tank_sight_glass": _tank_sight_glass,
        "turbine_fan": _turbine_fan, "capacitor_plates": _capacitor_plates, "pipette_drop": _pipette_drop,
        "lava_column": _lava_column,
        "nixie_pill": _nixie_pill, "floppy_disk": _floppy_disk, "keycap_fill": _keycap_fill,
        "punch_card": _punch_card, "vfd_bar_dual": _vfd_bar_dual,
        "leaf_fill": _leaf_fill, "mountain_peak": _mountain_peak, "moon_phase": _moon_phase,
        "sun_rays": _sun_rays, "bamboo_stalk": _bamboo_stalk, "petal_bloom": _petal_bloom,
        "honeycomb_cluster": _honeycomb_cluster, "wave_crest": _wave_crest, "tree_rings": _tree_rings,
        "beaker_fill": _beaker_fill, "erlenmeyer": _erlenmeyer, "atom_orbit": _atom_orbit,
        "prism_beam": _prism_beam, "petri_dish": _petri_dish, "barometer_u": _barometer_u,
        "geiger_arc": _geiger_arc, "periodic_tile": _periodic_tile,
    }
    row = {
        "wave_pool": _wave_pool, "solar_panel": _solar_panel, "plug_charge_bar": _plug_charge_bar,
        "level_bubble": _level_bubble, "hydro_dam": _hydro_dam, "coil_spring": _coil_spring,
        "crt_scanbar": _crt_scanbar, "cassette_spools": _cassette_spools, "ascii_hash_bar": _ascii_hash_bar,
        "ansi_block_bar": _ansi_block_bar, "tape_ticker": _tape_ticker, "seven_seg_bar": _seven_seg_bar,
        "scope_grid_bar": _scope_grid_bar, "terminal_prompt": _terminal_prompt,
        "feather_bar": _feather_bar, "tide_steps": _tide_steps, "aurora_ribbon": _aurora_ribbon,
        "test_tube_h": _test_tube_h, "dna_helix": _dna_helix, "molecule_chain": _molecule_chain,
        "micro_slide": _micro_slide,
    }
    return side, row
