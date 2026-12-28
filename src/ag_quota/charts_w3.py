"""Renderizadores Cairo — Onda 3 (49 estilos): editorial, architecture, audio, space."""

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
    # 3.9 EDITORIAL & SWISS (12)
    # =========================================================================

    def _swiss_rule(cr, x, y, w, hh, pct):
        cy = y + hh / 2
        cr.rectangle(x, cy - 0.75, w, 1.5); trk(cr, 1.3); cr.fill()
        if pct is not None and pct > 0:
            cr.rectangle(x, cy - 3.0, max(2.0, w * cf(pct)), 6.0); cr.set_source_rgb(*qc(pct)); cr.fill()

    def _bauhaus_quarter(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; sz = 25.0 if compact else 36.0; top = 6.5 if compact else 10.0; x0 = cx - sz / 2
        f = cf(pct); col = qc(pct)
        cr.rectangle(x0, top, sz, sz); trk(cr, 0.75); cr.fill()
        if pct is not None and f > 0:
            cr.rectangle(x0, top, sz * min(1.0, f * 1.4), sz * 0.55); cr.set_source_rgba(*col, 0.85); cr.fill()
            if f >= 0.45:
                _arc(cr, x0 + sz * 0.72, top + sz * 0.72, sz * 0.22, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
            cr.rectangle(x0, top + sz * 0.62, sz * f, sz * 0.38); cr.set_source_rgba(*col, 0.45); cr.fill()
        _badge_pct(cr, cx, top + sz / 2, pct, 7.2 if compact else 9.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _poster_tab(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; bw, bh, top = (34.0, 23.0, 7.0) if compact else (50.0, 34.0, 10.0); x0 = cx - bw / 2
        cr.rectangle(x0, top, bw, bh); trk(cr, 0.85); cr.fill()
        cr.rectangle(x0, top, bw, 2.5); cr.set_source_rgb(*_fg()); cr.fill()
        if pct is not None and pct > 0:
            fh = (bh - 2.5) * cf(pct)
            cr.rectangle(x0, top + bh - fh, bw * 0.26, fh); cr.set_source_rgb(*qc(pct)); cr.fill()
        dt(cr, cx + bw * 0.12, top + bh * 0.56, fmt(pct), 8.6 if compact else 11.6, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _fraction_bar(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 8.5); by = y + (hh - bh) / 2
        cr.rectangle(x, by, w, bh); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            cr.rectangle(x, by, max(2.0, w * cf(pct)), bh); cr.set_source_rgb(*qc(pct)); cr.fill()
        cr.set_line_width(1.6); cr.set_source_rgb(*_bg())
        for q in (0.25, 0.50, 0.75):
            cr.move_to(x + w * q, by - 0.5); cr.line_to(x + w * q, by + bh + 0.5)
        cr.stroke()

    def _baseline_underscore(cr, x, y, w, hh, pct):
        bot = y + hh - 2.0
        cr.rectangle(x, bot - 1.0, w, 1.0); trk(cr, 1.4); cr.fill()
        if pct is not None and pct > 0:
            cr.rectangle(x, bot - 4.5, max(3.0, w * cf(pct)), 4.5); cr.set_source_rgb(*qc(pct)); cr.fill()

    def _corner_ticks_box(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; sz = 25.0 if compact else 36.0; top = 6.5 if compact else 10.0; x0 = cx - sz / 2; L = 5.5
        cr.set_line_width(1.4); cr.set_source_rgba(*_fg(), 0.72)
        for sx, sy, dx, dy in ((x0, top, L, L), (x0+sz, top, -L, L), (x0, top+sz, L, -L), (x0+sz, top+sz, -L, -L)):
            cr.move_to(sx + dx, sy); cr.line_to(sx, sy); cr.line_to(sx, sy + dy)
        cr.stroke()
        if pct is not None and pct > 0:
            fh = (sz - 6.0) * cf(pct)
            cr.rectangle(x0 + 3.0, top + sz - 3.0 - fh, sz - 6.0, fh); cr.set_source_rgba(*qc(pct), 0.75); cr.fill()
        _badge_pct(cr, cx, top + sz / 2, pct, 7.2 if compact else 9.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _column_ratio(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; bw, bh, top = (34.0, 22.0, 7.5) if compact else (50.0, 32.0, 11.0); x0 = cx - bw / 2
        cr.rectangle(x0, top, bw, bh); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            fw = bw * cf(pct)
            cr.rectangle(x0, top, fw, bh); cr.set_source_rgba(*qc(pct), 0.80); cr.fill()
            cr.set_line_width(1.4); cr.set_source_rgb(*_fg()); cr.move_to(x0 + fw, top); cr.line_to(x0 + fw, top + bh); cr.stroke()
        _badge_pct(cr, cx, top + bh / 2, pct, 7.4 if compact else 10.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _ledger_dots(cr, x, y, w, hh, pct):
        cy = y + hh / 2; n = 12; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            px = x + 2.0 + (w - 4.0) * (i / (n - 1))
            if pct is not None and i < lit:
                cr.rectangle(px - 2.2, cy - 1.2, 4.4, 2.4); cr.set_source_rgb(*col); cr.fill()
            else:
                _arc(cr, px, cy, 1.3, 0, 2 * math.pi); trk(cr, 1.5); cr.fill()

    def _tab_pill_index(cr, x, y, w, hh, pct):
        n = 5; gap = 1.6; tw = (w - gap * (n - 1)) / n; bot = y + hh - 2.0
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            th = 6.0 if (pct is not None and i < lit) else 4.0
            ox = x + i * (tw + gap)
            _poly(cr, [(ox, bot), (ox, bot - th + 1.5), (ox + 1.5, bot - th), (ox + tw - 1.5, bot - th), (ox + tw, bot - th + 1.5), (ox + tw, bot)])
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill()

    def _typographic_arc(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 2.0); st, sp = math.radians(135), math.radians(270)
        cr.set_line_width(1.6 if compact else 2.2); _arc(cr, cx, cy, pr, st, st + sp); trk(cr, 1.1); cr.stroke()
        if pct is not None:
            a = st + sp * cf(pct); col = qc(pct)
            _arc(cr, cx, cy, pr, st, a); cr.set_source_rgb(*col); cr.stroke()
            _arc(cr, cx + pr * math.cos(a), cy + pr * math.sin(a), 2.8, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
        dt(cr, cx, cy, fmt(pct), vf + 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _duotone_split(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; sz = 25.0 if compact else 36.0; top = 6.5 if compact else 10.0; x0 = cx - sz / 2
        cr.rectangle(x0, top, sz, sz); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); cr.rectangle(x0, top, sz, sz); cr.clip()
            d = sz * 2.0 * cf(pct)
            _poly(cr, [(x0, top + sz), (x0, top + sz - d), (x0 + d, top + sz)]); cr.set_source_rgba(*qc(pct), 0.85); cr.fill(); cr.restore()
        _badge_pct(cr, cx, top + sz / 2, pct, 7.2 if compact else 9.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _swiss_cross(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        arm = r * 1.05; t = arm * 0.38
        pts = [(cx - t, cy - arm), (cx + t, cy - arm), (cx + t, cy - t), (cx + arm, cy - t),
               (cx + arm, cy + t), (cx + t, cy + t), (cx + t, cy + arm), (cx - t, cy + arm),
               (cx - t, cy + t), (cx - arm, cy + t), (cx - arm, cy - t), (cx - t, cy - t)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = arm * 2 * cf(pct); cr.rectangle(cx - arm - 1, cy + arm - fh, arm * 2 + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _badge_pct(cr, cx, cy, pct, 6.6 if compact else 8.8, _bg())
        sf(cr, cx, label, rst, compact)

    # =========================================================================
    # 3.10 ARCHITECTURE (12)
    # =========================================================================

    def _arch_vault(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (20.0, 12.5, 32.0) if compact else (30.0, 17.5, 49.0); x0 = cx - bw / 2; r = bw / 2
        def _ap():
            cr.new_sub_path(); cr.move_to(x0, bot); cr.line_to(x0, top + r)
            cr.arc(cx, top + r, r, math.pi, 0); cr.line_to(x0 + bw, bot); cr.close_path()
        _ap(); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _ap(); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(x0, bot - fh, bw, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _ap(); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _blueprint_frame(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; sz = 21.0 if compact else 30.0; top = 8.5 if compact else 13.0; x0 = cx - sz / 2
        # Linhas de cota externas
        cr.set_line_width(0.8); cr.set_source_rgba(*_muted(), 0.7)
        cr.move_to(x0, top - 3.0); cr.line_to(x0 + sz, top - 3.0)
        cr.move_to(x0, top - 5.0); cr.line_to(x0, top - 1.0)
        cr.move_to(x0 + sz, top - 5.0); cr.line_to(x0 + sz, top - 1.0); cr.stroke()
        cr.rectangle(x0, top, sz, sz); trk(cr, 0.75); cr.fill()
        if pct is not None and pct > 0:
            cr.rectangle(x0, top + sz - sz * cf(pct), sz, sz * cf(pct)); cr.set_source_rgba(*qc(pct), 0.72); cr.fill()
        cr.rectangle(x0, top, sz, sz); cr.set_line_width(1.0); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        _badge_pct(cr, cx, top + sz / 2, pct, 6.7 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _isometric_cube(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        _top_pct(cr, cx, pct, compact); cy2 = cy + (3.2 if compact else 4.2); pr = r * 0.88
        pts = [(cx + pr * math.cos(-math.pi / 2 + i * math.pi / 3), cy2 + pr * math.sin(-math.pi / 2 + i * math.pi / 3)) for i in range(6)]
        faces = [([pts[4], pts[3], pts[2], (cx, cy2)], 0.75), ([pts[2], pts[1], pts[0], (cx, cy2)], 0.92), ([pts[0], pts[5], pts[4], (cx, cy2)], 1.0)]
        f = cf(pct); col = qc(pct)
        for idx, (fp, a) in enumerate(faces):
            _poly(cr, fp)
            if pct is not None and f >= (idx + 0.3) / 3.0:
                cr.set_source_rgba(*col, a)
            else:
                trk(cr, 0.5 + 0.3 * idx)
            cr.fill()
            _poly(cr, fp); cr.set_line_width(0.8); cr.set_source_rgba(*_bg(), 0.8); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _octagon_frame(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        pts = [(cx + pr * math.cos(-math.pi / 2 + math.pi / 8 + i * math.pi / 4),
                cy + pr * math.sin(-math.pi / 2 + math.pi / 8 + i * math.pi / 4)) for i in range(8)]
        pts.append(pts[0])
        _poly(cr, pts, close=False); cr.set_line_width(2.8 if compact else 4.0); cr.set_line_join(cairo.LINE_JOIN_ROUND); trk(cr, 1.0); cr.stroke()
        if pct is not None and pct > 0:
            h._polyline_partial(cr, pts, cf(pct))
            cr.set_source_rgb(*qc(pct)); cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _trapezoid_bar(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.5); by = y + (hh - bh) / 2
        pts = [(x, by), (x + w - 6.0, by), (x + w, by + bh), (x, by + bh)]
        _poly(cr, pts); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            cr.rectangle(x, by, w * cf(pct), bh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()

    def _stepped_pyramid(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        n = 5; top, bot, max_w, gap = (12.0, 31.5, 28.0, 1.4) if compact else (17.0, 49.0, 42.0, 2.0)
        sh = ((bot - top) - gap * (n - 1)) / n; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            sw = max_w * (1.0 - 0.16 * i); yy = bot - (i + 1) * sh - i * gap
            rr(cr, cx - sw / 2, yy, sw, sh, 1.0)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill()
        sf(cr, cx, label, rst, compact)

    def _bridge_truss(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2; n = 6; sw = w / n; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        cr.set_line_width(1.2)
        for i in range(n):
            ox = x + i * sw
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.1)
            cr.move_to(ox, by); cr.line_to(ox + sw, by)
            cr.move_to(ox, by + bh); cr.line_to(ox + sw, by + bh)
            cr.move_to(ox, by); cr.line_to(ox + sw, by + bh)
            cr.move_to(ox + sw, by); cr.line_to(ox, by + bh); cr.stroke()

    def _spiral_square(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        _top_pct(cr, cx, pct, compact); cy2 = cy + (3.2 if compact else 4.2); s = r * 0.85
        pts = [(cx-s, cy2-s), (cx+s, cy2-s), (cx+s, cy2+s), (cx-s, cy2+s),
               (cx-s, cy2-s*0.45), (cx+s*0.45, cy2-s*0.45), (cx+s*0.45, cy2+s*0.45), (cx-s*0.3, cy2+s*0.45)]
        cr.set_line_width(2.0 if compact else 2.8); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        _poly(cr, pts, close=False); trk(cr, 1.0); cr.stroke()
        if pct is not None and pct > 0:
            h._polyline_partial(cr, pts, cf(pct)); cr.set_source_rgb(*qc(pct)); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _chevron_ring(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.8 if compact else 1.6); n = 8; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        step = 2 * math.pi / n; cr.set_line_width(4.2 if compact else 6.0); cr.set_line_cap(cairo.LINE_CAP_BUTT)
        for i in range(n):
            a0 = -math.pi / 2 + i * step + 0.09
            _arc(cr, cx, cy, pr, a0, a0 + step - 0.18)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _columns_doric(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (26.0, 12.5, 31.5) if compact else (38.0, 17.5, 49.0); x0 = cx - bw / 2
        rr(cr, x0 - 1.5, top, bw + 3.0, 2.2, 0.8); trk(cr, 2.0); cr.fill()
        rr(cr, x0 - 1.5, bot - 2.2, bw + 3.0, 2.2, 0.8); trk(cr, 2.0); cr.fill()
        n = 5; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct); step = bw / n
        for i in range(n):
            rr(cr, x0 + i * step + 1.0, top + 3.2, step - 2.0, bot - top - 6.4, 0.8)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill()
        sf(cr, cx, label, rst, compact)

    def _ribbon_fold(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 8.5); by = y + (hh - bh) / 2
        cr.rectangle(x, by, w, bh); trk(cr, 0.95); cr.fill()
        if pct is not None and pct > 0:
            fx = x + max(3.0, w * cf(pct)); col = qc(pct)
            cr.rectangle(x, by, fx - x, bh); cr.set_source_rgb(*col); cr.fill()
            _poly(cr, [(fx - 3.0, by), (fx, by - 2.5), (fx, by + bh), (fx - 3.0, by + bh)])
            cr.set_source_rgba(*col, 0.55); cr.fill()

    def _cathedral_rose(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0); n = 8; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        step = 2 * math.pi / n
        for i in range(n):
            a0 = -math.pi / 2 + i * step + 0.06; a1 = a0 + step - 0.12
            cr.new_sub_path(); cr.move_to(cx, cy); cr.arc(cx, cy, pr, a0, a1); cr.close_path()
            cr.set_source_rgba(*col, 0.82) if (pct is not None and i < lit) else trk(cr, 0.75)
            cr.fill()
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.set_line_width(1.1); trk(cr, 1.9); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.4 if compact else 8.6, _bg())
        sf(cr, cx, label, rst, compact)

    # =========================================================================
    # 3.11 AUDIO (12)
    # =========================================================================

    def _waveform_pos(cr, x, y, w, hh, pct):
        hs = (0.35, 0.65, 0.90, 0.50, 0.78, 1.0, 0.60, 0.85, 0.42, 0.95, 0.70, 0.55, 0.82, 0.40)
        n = len(hs); step = w / n; cy = y + hh / 2; max_h = hh - 2.5
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i, hf in enumerate(hs):
            bh = max(2.5, max_h * hf)
            rr(cr, x + i * step + 0.5, cy - bh / 2, max(1.5, step - 1.2), bh, 1.0)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill()

    def _mixer_fader_v(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot = (12.0, 31.5) if compact else (17.0, 49.0)
        rr(cr, cx - 2.0, top, 4.0, bot - top, 2.0); trk(cr, 1.1); cr.fill()
        cr.set_line_width(0.8); trk(cr, 1.5)
        for i in range(5):
            ty = top + (bot - top) * (i / 4.0)
            cr.move_to(cx - 8.5, ty); cr.line_to(cx - 4.5, ty)
            cr.move_to(cx + 4.5, ty); cr.line_to(cx + 8.5, ty)
        cr.stroke()
        ky = bot - (bot - top) * cf(pct)
        rr(cr, cx - 7.0, ky - 2.8, 14.0, 5.6, 1.5); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.fill()
        cr.move_to(cx - 5.0, ky); cr.line_to(cx + 5.0, ky); cr.set_source_rgb(*_bg()); cr.set_line_width(1.0); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _mixer_fader_h(cr, x, y, w, hh, pct):
        cy = y + hh / 2
        rr(cr, x, cy - 1.8, w, 3.6, 1.8); trk(cr, 1.1); cr.fill()
        if pct is not None:
            kx = x + max(3.5, min(w - 3.5, w * cf(pct)))
            rr(cr, kx - 3.2, cy - 5.4, 6.4, 10.8, 1.6); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.move_to(kx, cy - 3.6); cr.line_to(kx, cy + 3.6); cr.set_source_rgb(*_bg()); cr.set_line_width(1.0); cr.stroke()

    def _rotary_knob(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.6 if compact else 1.4); st, sp = math.radians(135), math.radians(270)
        cr.set_line_width(2.0 if compact else 2.8); _arc(cr, cx, cy, pr + 2.0, st, st + sp); trk(cr, 1.0); cr.stroke()
        _arc(cr, cx, cy, pr - 1.2, 0, 2 * math.pi); trk(cr, 0.9); cr.fill()
        if pct is not None:
            a = st + sp * cf(pct); col = qc(pct)
            _arc(cr, cx, cy, pr + 2.0, st, a); cr.set_source_rgb(*col); cr.stroke()
            cr.set_line_width(2.0); cr.move_to(cx + (pr - 6.0) * math.cos(a), cy + (pr - 6.0) * math.sin(a))
            cr.line_to(cx + (pr - 1.5) * math.cos(a), cy + (pr - 1.5) * math.sin(a)); cr.set_source_rgb(*col); cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.8, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _vinyl_grooves(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.4 if compact else 2.2); lit = int(round(cf(pct) * 5)) if pct is not None else 0; col = qc(pct)
        cr.set_line_width(1.2 if compact else 1.6)
        for i in range(5):
            rr_i = pr - i * (1.8 if compact else 2.6)
            _arc(cr, cx, cy, rr_i, 0, 2 * math.pi)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.4 if compact else 8.4, _bg())
        sf(cr, cx, label, rst, compact)

    def _tape_meter_dual(cr, x, y, w, hh, pct):
        cy = y + hh / 2; bh = 3.4; gap = 2.0
        for yy, mult in ((cy - bh - gap/2, 1.0), (cy + gap/2, 0.92)):
            rr(cr, x, yy, w, bh, 1.2); trk(cr, 1.0); cr.fill()
            if pct is not None and pct > 0:
                rr(cr, x, yy, max(2.0, w * cf(pct) * mult), bh, 1.2); cr.set_source_rgb(*qc(pct)); cr.fill()

    def _boom_bars_radial(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 1.8); n = 16; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        cr.set_line_width(1.6 if compact else 2.2); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(n):
            a = -math.pi / 2 + i * 2 * math.pi / n
            r0 = pr - (2.4 if i % 2 == 0 else 1.2); r1 = pr + (1.6 if i % 2 == 0 else 0.6)
            cr.move_to(cx + r0 * math.cos(a), cy + r0 * math.sin(a))
            cr.line_to(cx + r1 * math.cos(a), cy + r1 * math.sin(a))
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _speaker_cone(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.set_line_width(1.4); trk(cr, 1.8); cr.stroke()
        for a in (math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4):
            _arc(cr, cx + (pr + 1.0)*math.cos(a), cy + (pr + 1.0)*math.sin(a), 0.9, 0, 2 * math.pi); trk(cr, 2.0); cr.fill()
        inner_r = pr * (0.42 + 0.36 * cf(pct))
        _arc(cr, cx, cy, inner_r, 0, 2 * math.pi); cr.set_source_rgba(*(qc(pct) if pct is not None else _muted()), 0.55); cr.fill()
        _badge_pct(cr, cx, cy, pct, 6.4 if compact else 8.6, _bg())
        sf(cr, cx, label, rst, compact)

    def _pan_arc_bar(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 6.5); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, 2.0); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x, by, max(2.0, w * cf(pct)), bh, 2.0); cr.set_source_rgb(*qc(pct)); cr.fill()
        mx = x + w / 2; cr.set_line_width(1.6); cr.set_source_rgb(*_fg())
        cr.move_to(mx, by - 2.0); cr.line_to(mx, by + bh + 2.0); cr.stroke()

    def _midi_pads(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        ps, gap, top = (9.5, 2.0, 12.0) if compact else (14.0, 3.0, 17.5)
        x0 = cx - ps - gap / 2; tot = cf(pct) * 4.0 if pct is not None else 0.0; col = qc(pct)
        for i in range(4):
            r_i, c_i = divmod(i, 2); px, py = x0 + c_i * (ps + gap), top + r_i * (ps + gap)
            rr(cr, px, py, ps, ps, 2.0); trk(cr, 0.9); cr.fill()
            part = max(0.0, min(1.0, tot - i))
            if part > 0:
                cr.save(); rr(cr, px, py, ps, ps, 2.0); cr.clip()
                fh = ps * part; cr.rectangle(px, py + ps - fh, ps, fh); cr.set_source_rgb(*col); cr.fill(); cr.restore()
            rr(cr, px, py, ps, ps, 2.0); cr.set_line_width(0.8); trk(cr, 1.7); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _patch_jack(cr, x, y, w, hh, pct):
        cy = y + hh / 2; bh = 5.6
        # Ponta P10 esquerda
        _poly(cr, [(x, cy), (x + 4.0, cy - 2.6), (x + 9.0, cy - 2.6), (x + 9.0, cy + 2.6), (x + 4.0, cy + 2.6)])
        cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.fill()
        cr.set_line_width(1.2); cr.set_source_rgb(*_bg())
        for dx in (5.0, 7.2):
            cr.move_to(x + dx, cy - 2.8); cr.line_to(x + dx, cy + 2.8)
        cr.stroke()
        bx = x + 10.5; bw = max(10.0, w - 10.5)
        rr(cr, bx, cy - bh / 2, bw, bh, 2.0); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, bx, cy - bh / 2, max(2.0, bw * cf(pct)), bh, 2.0); cr.set_source_rgb(*qc(pct)); cr.fill()

    def _peak_hold_bar(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 7.5); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, 2.0); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            f = cf(pct); col = qc(pct)
            rr(cr, x, by, max(2.0, w * f), bh, 2.0); cr.set_source_rgb(*col); cr.fill()
            hx = x + min(w - 1.0, w * (f + 0.08))
            cr.set_line_width(1.8); cr.set_source_rgb(*_fg()); cr.move_to(hx, by - 1.5); cr.line_to(hx, by + bh + 1.5); cr.stroke()

    # =========================================================================
    # 3.12 SPACE (13)
    # =========================================================================

    def _eclipse_ring(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0); col = qc(pct)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.set_source_rgb(*(col if pct is not None else _muted())); cr.fill()
        shift = cf(pct) * pr * 0.95
        _arc(cr, cx + shift, cy - shift * 0.25, pr * 0.88, 0, 2 * math.pi); cr.set_source_rgb(*_bg()); cr.fill()
        _badge_pct(cr, cx, cy, pct, 6.6 if compact else 8.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _saturn_ring(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r * 0.88; col = qc(pct)
        # Metade traseira do anel
        cr.save(); cr.translate(cx, cy); cr.rotate(math.radians(-22)); cr.scale(pr * 1.55, pr * 0.42)
        _arc(cr, 0, 0, 1.0, math.pi, 2 * math.pi); cr.restore()
        cr.set_line_width(2.0); cr.set_source_rgba(*(col if pct is not None else _sec()), 0.55); cr.stroke()
        # Esfera
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 0.95); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _arc(cr, cx, cy, pr, 0, 2 * math.pi); cr.clip()
            fh = 2 * pr * cf(pct); cr.rectangle(cx - pr, cy + pr - fh, 2 * pr, fh); cr.set_source_rgba(*col, 0.86); cr.fill(); cr.restore()
        # Metade frontal do anel
        cr.save(); cr.translate(cx, cy); cr.rotate(math.radians(-22)); cr.scale(pr * 1.55, pr * 0.42)
        _arc(cr, 0, 0, 1.0, 0, math.pi); cr.restore()
        cr.set_line_width(2.2); cr.set_source_rgb(*(col if pct is not None else _sec())); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.4 if compact else 8.5, _bg())
        sf(cr, cx, label, rst, compact)

    def _constellation_bar(cr, x, y, w, hh, pct):
        cy = y + hh / 2; ys = (-3.0, 2.5, -1.5, 3.0, -2.5, 1.5); rs = (1.8, 2.6, 1.6, 2.8, 2.0, 2.4)
        n = len(ys); pts = [(x + 4.0 + (w - 8.0) * (i / (n - 1)), cy + ys[i]) for i in range(n)]
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n - 1):
            cr.set_line_width(1.0); cr.set_source_rgba(*(col if (pct is not None and i + 1 < lit) else _muted()), 0.65)
            cr.move_to(*pts[i]); cr.line_to(*pts[i + 1]); cr.stroke()
        for i, (px, py) in enumerate(pts):
            _arc(cr, px, py, rs[i], 0, 2 * math.pi)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.3)
            cr.fill()

    def _comet_tail(cr, x, y, w, hh, pct):
        cy = y + hh / 2; trk(cr, 0.7); rr(cr, x, cy - 1.5, w, 3.0, 1.5); cr.fill()
        if pct is not None:
            px = x + max(4.0, w * cf(pct)); col = qc(pct)
            _poly(cr, [(x, cy), (px, cy - 3.6), (px, cy + 3.6)])
            cr.set_source_rgba(*col, 0.55); cr.fill()
            _arc(cr, px, cy, 3.4, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()

    def _orbit_ellipse(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.6 if compact else 2.4); rot = math.radians(-25)
        cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(pr, pr * 0.54)
        _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
        cr.set_line_width(1.4); trk(cr, 1.2); cr.stroke()
        if pct is not None:
            a = -math.pi / 2 + 2 * math.pi * cf(pct); col = qc(pct)
            cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(pr, pr * 0.54)
            _arc(cr, 0, 0, 1.0, -math.pi / 2, a); cr.restore()
            cr.set_line_width(2.0); cr.set_source_rgb(*col); cr.stroke()
            # Satelite
            sx, sy = pr * math.cos(a), pr * 0.54 * math.sin(a)
            rx = cx + sx * math.cos(rot) - sy * math.sin(rot)
            ry = cy + sx * math.sin(rot) + sy * math.cos(rot)
            _arc(cr, rx, ry, 2.8, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
        dt(cr, cx, cy, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _rocket_fuel_v(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, hw = (11.5, 31.5, 5.2) if compact else (16.5, 49.0, 7.6)
        body = [(cx, top), (cx + hw, top + 6.0), (cx + hw, bot), (cx - hw, bot), (cx - hw, top + 6.0)]
        # Aletas
        for sgn in (-1, 1):
            _poly(cr, [(cx + sgn*hw, bot - 6.0), (cx + sgn*(hw + 4.0), bot + 1.0), (cx + sgn*hw, bot)])
            trk(cr, 1.8); cr.fill()
        _poly(cr, body); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, body); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(cx - hw - 1, bot - fh, hw * 2 + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, body); cr.set_line_width(1.0); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _telemetry_arc(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 1.8); st, sp = math.radians(160), math.radians(220)
        cr.set_line_width(1.8 if compact else 2.6); _arc(cr, cx, cy, pr, st, st + sp); trk(cr, 1.1); cr.stroke()
        f = cf(pct); col = qc(pct)
        if pct is not None and f > 0:
            _arc(cr, cx, cy, pr, st, st + sp * f); cr.set_source_rgb(*col); cr.stroke()
        for st_f in (0.25, 0.50, 0.75):
            a = st + sp * st_f; sx, sy = cx + pr * math.cos(a), cy + pr * math.sin(a)
            cr.rectangle(sx - 2.0, sy - 2.0, 4.0, 4.0)
            cr.set_source_rgb(*col) if (pct is not None and f >= st_f) else trk(cr, 1.8)
            cr.fill()
        dt(cr, cx, cy + (4.0 if compact else 6.0), fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _black_hole_disk(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.4 if compact else 2.2); col = qc(pct)
        cr.save(); cr.translate(cx, cy); cr.rotate(math.radians(-14)); cr.scale(pr * 1.15, pr * 0.45)
        _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
        cr.set_line_width(3.6 if compact else 5.0); trk(cr, 1.0); cr.stroke()
        if pct is not None and pct > 0:
            cr.save(); cr.translate(cx, cy); cr.rotate(math.radians(-14)); cr.scale(pr * 1.15, pr * 0.45)
            _arc(cr, 0, 0, 1.0, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cf(pct)); cr.restore()
            cr.set_line_width(3.6 if compact else 5.0); cr.set_source_rgb(*col); cr.stroke()
        _arc(cr, cx, cy, pr * 0.52, 0, 2 * math.pi); cr.set_source_rgb(*_bg()); cr.fill()
        _arc(cr, cx, cy, pr * 0.52, 0, 2 * math.pi); cr.set_line_width(0.9); cr.set_source_rgba(*(col if pct is not None else _sec()), 0.8); cr.stroke()
        dt(cr, cx, cy, fmt(pct), 6.2 if compact else 8.2, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _starburst_8(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.6 if compact else 2.4)
        pts = [(cx + (pr if i % 2 == 0 else pr * 0.44) * math.cos(-math.pi / 2 + i * math.pi / 8),
                cy + (pr if i % 2 == 0 else pr * 0.44) * math.sin(-math.pi / 2 + i * math.pi / 8)) for i in range(16)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = 2 * pr * cf(pct); cr.rectangle(cx - pr - 1, cy + pr - fh, 2 * pr + 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _badge_pct(cr, cx, cy, pct, 6.0 if compact else 8.2, _bg())
        sf(cr, cx, label, rst, compact)

    def _lunar_lander_bar(cr, x, y, w, hh, pct):
        by = y + hh * 0.72
        rr(cr, x, by - 1.5, w, 3.0, 1.5); trk(cr, 1.0); cr.fill()
        if pct is not None:
            px = x + max(4.0, min(w - 4.0, w * cf(pct))); col = qc(pct)
            rr(cr, x, by - 1.5, max(2.0, px - x), 3.0, 1.5); cr.set_source_rgb(*col); cr.fill()
            _poly(cr, [(px - 3.6, by - 7.0), (px + 3.6, by - 7.0), (px, by - 1.8)])
            cr.set_source_rgb(*col); cr.fill()

    def _signal_dish(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        dy = 28.0 if compact else 44.0; r = 8.0 if compact else 12.0; col = qc(pct)
        _arc(cr, cx, dy - 3.0, r, math.radians(20), math.radians(160))
        cr.set_line_width(1.8); cr.set_source_rgb(*_sec()); cr.stroke()
        lit = int(math.ceil(cf(pct) * 3)) if (pct is not None and pct > 0) else 0
        for i in range(1, 4):
            _arc(cr, cx, dy - 4.0, r * 0.50 * i, math.radians(-135), math.radians(-45))
            cr.set_line_width(1.3); cr.set_source_rgb(*col) if i <= lit else trk(cr, 1.0); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _nova_pulse(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        _top_pct(cr, cx, pct, compact); cy2 = cy + (3.2 if compact else 4.2)
        beam = (3.0 + 10.0 * cf(pct)) * (1.0 if compact else 1.4); col = qc(pct)
        cr.set_line_width(2.4 if compact else 3.4); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(cx, cy2 - beam); cr.line_to(cx, cy2 + beam)
        cr.set_source_rgb(*(col if pct is not None else _muted())); cr.stroke()
        _arc(cr, cx, cy2, 3.6 if compact else 5.0, 0, 2 * math.pi)
        cr.set_source_rgb(*_fg()); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _astro_grid_bar(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2; cy = by + bh / 2
        rr(cr, x, by, w, bh, 1.5); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x, by, max(2.0, w * cf(pct)), bh, 1.5); cr.set_source_rgb(*qc(pct)); cr.fill()
        cr.set_line_width(0.9); cr.set_source_rgba(*_bg(), 0.72)
        for i in range(1, 5):
            px = x + w * (i / 5.0)
            cr.move_to(px - 2.0, cy); cr.line_to(px + 2.0, cy)
            cr.move_to(px, cy - 2.0); cr.line_to(px, cy + 2.0)
        cr.stroke()

    side = {
        "bauhaus_quarter": _bauhaus_quarter, "poster_tab": _poster_tab, "corner_ticks_box": _corner_ticks_box,
        "column_ratio": _column_ratio, "typographic_arc": _typographic_arc, "duotone_split": _duotone_split,
        "swiss_cross": _swiss_cross,
        "arch_vault": _arch_vault, "blueprint_frame": _blueprint_frame, "isometric_cube": _isometric_cube,
        "octagon_frame": _octagon_frame, "stepped_pyramid": _stepped_pyramid, "spiral_square": _spiral_square,
        "chevron_ring": _chevron_ring, "columns_doric": _columns_doric, "cathedral_rose": _cathedral_rose,
        "mixer_fader_v": _mixer_fader_v, "rotary_knob": _rotary_knob, "vinyl_grooves": _vinyl_grooves,
        "boom_bars_radial": _boom_bars_radial, "speaker_cone": _speaker_cone, "midi_pads": _midi_pads,
        "eclipse_ring": _eclipse_ring, "saturn_ring": _saturn_ring, "orbit_ellipse": _orbit_ellipse,
        "rocket_fuel_v": _rocket_fuel_v, "telemetry_arc": _telemetry_arc, "black_hole_disk": _black_hole_disk,
        "starburst_8": _starburst_8, "signal_dish": _signal_dish, "nova_pulse": _nova_pulse,
    }
    row = {
        "swiss_rule": _swiss_rule, "fraction_bar": _fraction_bar, "baseline_underscore": _baseline_underscore,
        "ledger_dots": _ledger_dots, "tab_pill_index": _tab_pill_index,
        "trapezoid_bar": _trapezoid_bar, "bridge_truss": _bridge_truss, "ribbon_fold": _ribbon_fold,
        "waveform_pos": _waveform_pos, "mixer_fader_h": _mixer_fader_h, "tape_meter_dual": _tape_meter_dual,
        "pan_arc_bar": _pan_arc_bar, "patch_jack": _patch_jack, "peak_hold_bar": _peak_hold_bar,
        "constellation_bar": _constellation_bar, "comet_tail": _comet_tail, "lunar_lander_bar": _lunar_lander_bar,
        "astro_grid_bar": _astro_grid_bar,
    }
    return side, row
