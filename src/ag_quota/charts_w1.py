"""Renderizadores Cairo — Onda 1 (51 estilos): aviation, automotive, time, rpg."""

from __future__ import annotations

import math
from typing import Callable, Dict, Optional, Tuple

import cairo

_SideDrawFn = Callable[[cairo.Context, float, float, Optional[float], str, str, bool], None]
_RowDrawFn = Callable[[cairo.Context, float, float, float, float, Optional[float]], None]


def _make_renderers(h) -> Tuple[Dict[str, _SideDrawFn], Dict[str, _RowDrawFn]]:
    """Constroi os dicionarios SIDE e ROW usando os helpers dinamicos de charts.py."""
    cf = h._clamp_frac
    qc = h.quota_color
    trk = h._set_track_source
    rr = h._rounded_rect
    dt = h._draw_centered_text
    fmt = h.fmt_pct
    sm = h._side_metrics
    sf = h._side_footer
    cfg = h._contrast_fg

    def _fg() -> Tuple[float, float, float]:
        return h._COLOR_TEXT_STRONG

    def _sec() -> Tuple[float, float, float]:
        return h._COLOR_TEXT_SEC

    def _muted() -> Tuple[float, float, float]:
        return h._COLOR_TEXT_MUTED

    def _bg() -> Tuple[float, float, float]:
        return h._COLOR_CARD_BG

    def _ok() -> Tuple[float, float, float]:
        return h._COLOR_OK

    def _warn() -> Tuple[float, float, float]:
        return h._COLOR_WARN

    def _crit() -> Tuple[float, float, float]:
        return h._COLOR_CRIT

    def _txt_c(pct: Optional[float]) -> Tuple[float, float, float]:
        return _fg() if pct is not None else _muted()

    def _arc(cr: cairo.Context, cx: float, cy: float, r: float, a0: float, a1: float) -> None:
        cr.new_sub_path()
        cr.arc(cx, cy, r, a0, a1)

    def _poly(cr: cairo.Context, pts, close: bool = True) -> None:
        cr.new_sub_path()
        cr.move_to(*pts[0])
        for px, py in pts[1:]:
            cr.line_to(px, py)
        if close:
            cr.close_path()

    def _heart(cr: cairo.Context, cx: float, cy: float, sz: float) -> None:
        cr.new_sub_path()
        cr.move_to(cx, cy + sz * 0.48)
        cr.curve_to(cx - sz * 0.62, cy + sz * 0.05, cx - sz * 0.56, cy - sz * 0.52, cx, cy - sz * 0.16)
        cr.curve_to(cx + sz * 0.56, cy - sz * 0.52, cx + sz * 0.62, cy + sz * 0.05, cx, cy + sz * 0.48)
        cr.close_path()

    def _badge_pct(cr: cairo.Context, cx: float, cy: float, pct: Optional[float], fs: float, bg_col: Tuple[float, float, float]) -> None:
        t = fmt(pct)
        w_p = fs * (len(t) * 0.62 + 0.7)
        h_p = fs + 3.2
        rr(cr, cx - w_p / 2, cy - h_p / 2, w_p, h_p, h_p / 2)
        cr.set_source_rgba(*bg_col, 0.88)
        cr.fill()
        dt(cr, cx, cy, t, fs, _txt_c(pct), bold=True)

    def _top_pct(cr: cairo.Context, cx: float, pct: Optional[float], compact: bool) -> None:
        dt(cr, cx, 5.5 if compact else 8.0, fmt(pct), 7.5 if compact else 10.0, _txt_c(pct), bold=True)

    # =========================================================================
    # 3.1 AVIATION (13)
    # =========================================================================

    def _altimeter(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.4 if compact else 2.2)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi)
        trk(cr, 0.75); cr.fill()
        _arc(cr, cx, cy, pr, 0, 2 * math.pi)
        cr.set_line_width(1.2); trk(cr, 1.8); cr.stroke()
        for i in range(10):
            a = -math.pi / 2 + i * 2 * math.pi / 10
            cr.set_line_width(1.3 if i % 5 == 0 else 0.9)
            r0 = pr - (3.8 if i % 5 == 0 else 2.4)
            cr.move_to(cx + r0 * math.cos(a), cy + r0 * math.sin(a))
            cr.line_to(cx + (pr - 0.5) * math.cos(a), cy + (pr - 0.5) * math.sin(a))
            trk(cr, 2.1); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct)
            # Ponteiro dezena (curto/largo)
            a_tens = -math.pi / 2 + 2 * math.pi * f
            cr.set_line_width(2.2 if compact else 3.0); cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(cx, cy); cr.line_to(cx + pr * 0.52 * math.cos(a_tens), cy + pr * 0.52 * math.sin(a_tens))
            cr.set_source_rgb(*col); cr.stroke()
            # Ponteiro unidade (longo/fino)
            a_ones = -math.pi / 2 + 2 * math.pi * ((pct % 10.0) / 10.0)
            cr.set_line_width(1.1 if compact else 1.5)
            cr.move_to(cx, cy); cr.line_to(cx + pr * 0.80 * math.cos(a_ones), cy + pr * 0.80 * math.sin(a_ones))
            cr.set_source_rgb(*_fg()); cr.stroke()
        _arc(cr, cx, cy, 1.8, 0, 2 * math.pi); cr.set_source_rgb(*_fg()); cr.fill()
        _badge_pct(cr, cx, cy + pr * 0.44, pct, 6.6 if compact else 8.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _attitude_horizon(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.4 if compact else 2.2)
        f = cf(pct)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 0.85); cr.fill()
        if pct is not None and f > 0:
            col = qc(pct)
            cr.save()
            _arc(cr, cx, cy, pr - 0.8, 0, 2 * math.pi); cr.clip()
            tilt = (f - 0.5) * 0.25
            cr.translate(cx, cy + pr - 2 * pr * f)
            cr.rotate(tilt)
            cr.rectangle(-pr * 2, 0, pr * 4, pr * 3)
            cr.set_source_rgba(*col, 0.82); cr.fill()
            cr.restore()
        # Linha de asa fixa
        cr.set_line_width(1.4); cr.set_source_rgb(*_fg())
        cr.move_to(cx - pr * 0.72, cy); cr.line_to(cx - pr * 0.28, cy)
        cr.move_to(cx + pr * 0.28, cy); cr.line_to(cx + pr * 0.72, cy)
        cr.stroke()
        _arc(cr, cx, cy, pr, 0, 2 * math.pi)
        cr.set_line_width(1.2); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.9 if compact else 9.2, _bg())
        sf(cr, cx, label, rst, compact)

    def _airspeed_tape(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.5); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, 2.0); trk(cr, 0.9); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            rr(cr, x, by, max(2.0, w * f), bh, 2.0); cr.set_source_rgb(*qc(pct)); cr.fill()
        cr.set_line_width(1.0)
        for i in range(1, 10):
            tx = x + w * (i / 10.0)
            th = bh * (0.55 if i == 5 else 0.32)
            cr.move_to(tx, by); cr.line_to(tx, by + th)
            cr.set_source_rgba(*_bg(), 0.75); cr.stroke()
        mx = x + w * 0.5
        _poly(cr, [(mx - 2.6, by - 2.0), (mx + 2.6, by - 2.0), (mx, by + 1.2)])
        cr.set_source_rgb(*_fg()); cr.fill()

    def _heading_bug(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        cr.set_line_width(2.0 if compact else 2.8)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 1.0); cr.stroke()
        for i in range(8):
            a = -math.pi / 2 + i * math.pi / 4
            cr.set_line_width(1.4 if i % 2 == 0 else 0.9)
            r0 = pr - (3.2 if i % 2 == 0 else 2.0)
            cr.move_to(cx + r0 * math.cos(a), cy + r0 * math.sin(a))
            cr.line_to(cx + (pr - 0.5) * math.cos(a), cy + (pr - 0.5) * math.sin(a))
            trk(cr, 1.9); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct); a = -math.pi / 2 + 2 * math.pi * f
            cr.set_line_width(2.2 if compact else 3.2)
            _arc(cr, cx, cy, pr, -math.pi / 2, a); cr.set_source_rgb(*col); cr.stroke()
            # Bug triangular na ponta
            bx, by = cx + (pr + 2.2) * math.cos(a), cy + (pr + 2.2) * math.sin(a)
            p1 = (cx + (pr - 2.2) * math.cos(a), cy + (pr - 2.2) * math.sin(a))
            perp = a + math.pi / 2
            p2 = (bx + 2.8 * math.cos(perp), by + 2.8 * math.sin(perp))
            p3 = (bx - 2.8 * math.cos(perp), by - 2.8 * math.sin(perp))
            _poly(cr, [p1, p2, p3]); cr.set_source_rgb(*col); cr.fill()
        dt(cr, cx, cy, fmt(pct), vf - 0.4, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _vario_needle(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 2.0)
        pcx = cx - pr * 0.35
        a0, a1 = math.radians(-70), math.radians(70)
        cr.set_line_width(2.8 if compact else 4.0); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        _arc(cr, pcx, cy, pr * 1.18, a0, a1); trk(cr, 1.0); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct)
            ang = a1 - (a1 - a0) * f
            _arc(cr, pcx, cy, pr * 1.18, ang, a1); cr.set_source_rgb(*col); cr.stroke()
            cr.set_line_width(1.6 if compact else 2.2)
            cr.move_to(pcx, cy); cr.line_to(pcx + pr * 1.06 * math.cos(ang), cy + pr * 1.06 * math.sin(ang))
            cr.set_source_rgb(*_fg()); cr.stroke()
            _arc(cr, pcx, cy, 2.0, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
        _badge_pct(cr, cx - 2.0, cy, pct, 6.8 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _prop_blade(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 0.55); cr.fill()
        col = qc(pct); f = cf(pct)
        if pct is not None and f > 0:
            _arc(cr, cx, cy, pr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * f)
            cr.set_line_width(2.4 if compact else 3.2); cr.set_source_rgba(*col, 0.85); cr.stroke()
        for i in range(3):
            a = -math.pi / 2 + i * (2 * math.pi / 3)
            cr.save(); cr.translate(cx, cy); cr.rotate(a)
            rr(cr, -2.0, -pr * 0.9, 4.0, pr * 0.72, 2.0)
            cr.set_source_rgba(*(col if (pct is not None and f >= (i + 0.5) / 3.0) else _sec()), 0.72)
            cr.fill(); cr.restore()
        _badge_pct(cr, cx, cy, pct, 6.7 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _runway_lights(cr, x, y, w, hh, pct):
        n = 6; cy = y + hh / 2; f = cf(pct); col = qc(pct); lit = int(round(f * n)) if pct is not None else 0
        step = w / n
        for i in range(n):
            lw = max(3.0, step * (0.36 + 0.34 * (i / (n - 1))))
            lh = max(3.5, min(hh - 3.0, 4.0 + 4.8 * (i / (n - 1))))
            px = x + step * (i + 0.5) - lw / 2
            rr(cr, px, cy - lh / 2, lw, lh, lh * 0.35)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.1)
            cr.fill()

    def _glide_slope(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 1.8)
        _top_pct(cr, cx, pct, compact)
        cy2 = cy + (3.0 if compact else 4.0)
        cr.set_line_width(1.0); trk(cr, 1.8)
        cr.move_to(cx - pr, cy2); cr.line_to(cx + pr, cy2)
        cr.move_to(cx, cy2 - pr * 0.72); cr.line_to(cx, cy2 + pr * 0.72); cr.stroke()
        for i in range(-2, 3):
            if i == 0:
                continue
            _arc(cr, cx, cy2 + i * (pr * 0.30), 1.3, 0, 2 * math.pi); trk(cr, 1.9); cr.fill()
        if pct is not None:
            dy = cy2 + pr * 0.62 * (1.0 - 2.0 * cf(pct))
            d = 4.2 if compact else 5.8
            _poly(cr, [(cx, dy - d), (cx + d, dy), (cx, dy + d), (cx - d, dy)])
            cr.set_source_rgb(*qc(pct)); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _mach_chevron(cr, x, y, w, hh, pct):
        cy = y + hh / 2
        cr.set_line_width(2.4); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(x, cy); cr.line_to(x + w, cy); trk(cr, 1.1); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct); px = x + max(5.0, w * f)
            cr.move_to(x, cy); cr.line_to(px, cy); cr.set_source_rgb(*col); cr.stroke()
            cr.set_line_width(1.8)
            for off in (0.0, 4.2):
                tx = max(x + 3.0, px - off)
                _poly(cr, [(tx - 4.2, cy - 4.2), (tx, cy), (tx - 4.2, cy + 4.2)], close=False)
                cr.set_source_rgba(*col, 1.0 if off == 0 else 0.55); cr.stroke()

    def _fuel_tank_wing(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2
        pts = [(x, by), (x + w, by + bh * 0.28), (x + w, by + bh * 0.72), (x, by + bh)]
        _poly(cr, pts); trk(cr, 1.0); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            cr.rectangle(x, by - 1, max(2.0, w * f), bh + 2); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.restore()
        cr.set_line_width(1.0); cr.set_source_rgba(*_bg(), 0.75)
        for i in (1, 2, 3):
            rx = x + w * (i / 4.0)
            cr.move_to(rx, by); cr.line_to(rx, by + bh); cr.stroke()
        _poly(cr, pts); cr.set_line_width(1.0); trk(cr, 1.8); cr.stroke()

    def _beacon_strobe(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _top_pct(cr, cx, pct, compact)
        cy2 = cy + (3.0 if compact else 4.0)
        f = cf(pct); col = qc(pct)
        lit = int(math.ceil(f * 4)) if (pct is not None and pct > 0) else 0
        for i in range(1, 5):
            _arc(cr, cx, cy2, pr * 0.75 * (i / 4.0), 0, 2 * math.pi)
            cr.set_line_width(1.2)
            cr.set_source_rgba(*col, 1.0 - 0.16 * i) if i <= lit else trk(cr, 1.1)
            cr.stroke()
        cr.set_line_width(1.0); trk(cr, 1.5)
        cr.move_to(cx - pr * 0.85, cy2); cr.line_to(cx + pr * 0.85, cy2)
        cr.move_to(cx, cy2 - pr * 0.65); cr.line_to(cx, cy2 + pr * 0.65); cr.stroke()
        _arc(cr, cx, cy2, 2.0, 0, 2 * math.pi); cr.set_source_rgb(*(col if pct is not None else _muted())); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _flight_level_steps(cr, x, y, w, hh, pct):
        bot = y + hh - 2.0; top = y + 2.0; n = 5; sw = w / n
        pts = [(x, bot)]
        for i in range(n):
            yy = bot - (bot - top) * ((i + 1) / n)
            pts.append((x + i * sw, yy)); pts.append((x + (i + 1) * sw, yy))
        pts.append((x + w, bot))
        _poly(cr, pts); trk(cr, 0.85); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            cr.rectangle(x, top - 1, max(2.0, w * f), bot - top + 2); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.restore()
        _poly(cr, pts[1:-1], close=False); cr.set_line_width(1.2); cr.set_source_rgba(*_fg(), 0.45); cr.stroke()

    def _compass_bar_h(cr, x, y, w, hh, pct):
        by = y + hh * 0.62; bh = 4.2
        rr(cr, x, by - bh / 2, w, bh, 2.0); trk(cr, 1.0); cr.fill()
        f = cf(pct); col = qc(pct)
        if pct is not None and f > 0:
            rr(cr, x, by - bh / 2, max(2.0, w * f), bh, 2.0); cr.set_source_rgb(*col); cr.fill()
        for i in range(9):
            tx = x + w * (i / 8.0); th = 4.6 if i % 4 == 0 else 2.6
            cr.set_line_width(1.2 if i % 4 == 0 else 0.8)
            cr.move_to(tx, by - bh / 2 - th); cr.line_to(tx, by - bh / 2); trk(cr, 1.9); cr.stroke()
        if pct is not None:
            px = x + max(3.0, min(w - 3.0, w * f))
            _poly(cr, [(px - 3.0, by - bh / 2 - 4.2), (px + 3.0, by - bh / 2 - 4.2), (px, by - bh / 2)])
            cr.set_source_rgb(*col); cr.fill()

    # =========================================================================
    # 3.2 AUTOMOTIVE (12)
    # =========================================================================

    def _tacho_redline(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.6 if compact else 1.4)
        st, sp = math.radians(150), math.radians(240)
        lw = 4.0 if compact else 5.6
        cr.set_line_width(lw); cr.set_line_cap(cairo.LINE_CAP_BUTT)
        _arc(cr, cx, cy, pr, st, st + sp); trk(cr, 1.0); cr.stroke()
        _arc(cr, cx, cy, pr, st, st + sp * 0.20); cr.set_source_rgba(*_crit(), 0.55); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct); ang = st + sp * f
            _arc(cr, cx, cy, pr, st, ang); cr.set_source_rgb(*col); cr.stroke()
            cr.set_line_width(1.5); cr.move_to(cx, cy); cr.line_to(cx + (pr - 2.0) * math.cos(ang), cy + (pr - 2.0) * math.sin(ang))
            cr.set_source_rgb(*_fg()); cr.stroke()
        dt(cr, cx, cy + (6.5 if compact else 10.0), fmt(pct), vf - 0.3, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _speedo_digital(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.8 if compact else 1.6)
        segs = 9; st, sp = math.radians(145), math.radians(250); step = sp / segs; gap = step * 0.22
        lit = int(round(cf(pct) * segs)) if pct is not None else 0; col = qc(pct)
        for i in range(segs):
            lw = (2.2 + 2.4 * (i / (segs - 1))) * (1.0 if compact else 1.35)
            cr.set_line_width(lw); cr.set_line_cap(cairo.LINE_CAP_BUTT)
            _arc(cr, cx, cy, pr, st + i * step + gap / 2, st + (i + 1) * step - gap / 2)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.stroke()
        dt(cr, cx, cy + (2.0 if compact else 3.0), fmt(pct), vf + 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _gear_shift_leds(cr, x, y, w, hh, pct):
        n = 8; step = w / n; cy = y + hh / 2; r = min(step * 0.36, 3.6); lit = int(round(cf(pct) * n)) if pct is not None else 0
        for i in range(n):
            lx = x + step * (i + 0.5)
            ly = cy - 1.6 * math.sin(math.pi * i / (n - 1))
            _arc(cr, lx, ly, r, 0, 2 * math.pi)
            if pct is not None and i < lit:
                c = _crit() if i >= 6 else (_warn() if i >= 4 else _ok())
                cr.set_source_rgb(*c); cr.fill()
            else:
                trk(cr, 0.9); cr.fill()
                _arc(cr, lx, ly, r, 0, 2 * math.pi); cr.set_line_width(0.8); trk(cr, 1.6); cr.stroke()

    def _boost_turbo(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.8 if compact else 1.6)
        st, sp = math.radians(165), math.radians(210)
        cr.set_line_width(2.4 if compact else 3.4); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        _arc(cr, cx, cy, pr, st, st + sp); trk(cr, 1.0); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct); ang = st + sp * f
            _arc(cr, cx, cy, pr, st, ang); cr.set_source_rgb(*col); cr.stroke()
            cr.set_line_width(1.6); cr.move_to(cx, cy); cr.line_to(cx + (pr - 1.0) * math.cos(ang), cy + (pr - 1.0) * math.sin(ang))
            cr.set_source_rgb(*_fg()); cr.stroke()
            _arc(cr, cx, cy, 2.2, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
        dt(cr, cx, cy + (7.5 if compact else 11.0), fmt(pct), vf - 0.3, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _odometer_drum(cr, x, y, w, hh, pct):
        n = 4; gap = 2.0; dw = (w - gap * (n - 1)) / n; dh = min(hh - 2.0, 10.5); by = y + (hh - dh) / 2
        f = cf(pct); col = qc(pct)
        for i in range(n):
            ox = x + i * (dw + gap)
            rr(cr, ox, by, dw, dh, 1.8); trk(cr, 0.9); cr.fill()
            part = max(0.0, min(1.0, f * n - i))
            if pct is not None and part > 0:
                cr.save(); rr(cr, ox, by, dw, dh, 1.8); cr.clip()
                fh = dh * part
                cr.rectangle(ox, by + dh - fh, dw, fh); cr.set_source_rgb(*col); cr.fill()
                cr.restore()
            rr(cr, ox, by, dw, dh, 1.8); cr.set_line_width(0.8); trk(cr, 1.7); cr.stroke()
            cr.move_to(ox + 1.0, by + dh / 2); cr.line_to(ox + dw - 1.0, by + dh / 2)
            cr.set_source_rgba(*_bg(), 0.45); cr.set_line_width(0.8); cr.stroke()

    def _fuel_pump_dial(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; cy = 24.0 if compact else 36.0; pr = 15.5 if compact else 23.0
        st, sp = math.radians(200), math.radians(140)
        cr.set_line_width(2.6 if compact else 3.8); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        _arc(cr, cx, cy, pr, st, st + sp); trk(cr, 1.0); cr.stroke()
        if pct is not None:
            f = cf(pct); col = qc(pct); ang = st + sp * f
            _arc(cr, cx, cy, pr, st, ang); cr.set_source_rgb(*col); cr.stroke()
            cr.set_line_width(1.6); cr.move_to(cx, cy); cr.line_to(cx + (pr - 1.5) * math.cos(ang), cy + (pr - 1.5) * math.sin(ang))
            cr.set_source_rgb(*_fg()); cr.stroke()
            _arc(cr, cx, cy, 1.9, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()
        dt(cr, cx - pr * 0.85, cy - 2.0, "E", 6.2 if compact else 8.0, _crit(), bold=True)
        dt(cr, cx + pr * 0.85, cy - 2.0, "F", 6.2 if compact else 8.0, _ok(), bold=True)
        dt(cr, cx, cy + (4.5 if compact else 7.0), fmt(pct), 7.6 if compact else 10.2, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _nitro_bottle(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (12.0, 14.0, 32.0) if compact else (18.0, 20.0, 49.0)
        bx = cx - bw / 2
        # Valvula em T
        cr.set_line_width(1.4); trk(cr, 2.0)
        cr.move_to(cx, top - 3.5); cr.line_to(cx, top); cr.move_to(cx - 4.0, top - 3.5); cr.line_to(cx + 4.0, top - 3.5); cr.stroke()
        rr(cr, bx, top, bw, bot - top, bw * 0.42); trk(cr, 0.9); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); rr(cr, bx + 1.0, top + 1.0, bw - 2.0, bot - top - 2.0, bw * 0.36); cr.clip()
            fh = (bot - top - 2.0) * f
            cr.rectangle(bx, bot - 1.0 - fh, bw, fh); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.restore()
        rr(cr, bx, top, bw, bot - top, bw * 0.42); cr.set_line_width(1.1); cr.set_source_rgba(*_sec(), 0.65); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _race_track_oval(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2; r = bh / 2
        rr(cr, x + 1.5, by + 1.5, w - 3.0, bh - 3.0, r - 1.5)
        cr.set_line_width(2.6); trk(cr, 1.0); cr.stroke()
        f = cf(pct)
        if pct is not None and f > 0:
            # Preenchimento por clip horizontal sobre o perimetro oval
            cr.save(); cr.rectangle(x, y, max(3.0, w * f), hh); cr.clip()
            rr(cr, x + 1.5, by + 1.5, w - 3.0, bh - 3.0, r - 1.5)
            cr.set_line_width(2.8); cr.set_source_rgb(*qc(pct)); cr.stroke(); cr.restore()
        # Linha de largada
        cr.set_line_width(1.4); cr.set_source_rgb(*_fg())
        cr.move_to(x + r + 1.0, by); cr.line_to(x + r + 1.0, by + bh); cr.stroke()

    def _brake_caliper(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.6 if compact else 1.4); lw = 4.4 if compact else 6.4
        cr.set_line_width(lw); _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 1.0); cr.stroke()
        if pct is not None and pct > 0:
            _arc(cr, cx, cy, pr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cf(pct))
            cr.set_source_rgb(*qc(pct)); cr.stroke()
        for i in range(6):
            a = i * math.pi / 3
            _arc(cr, cx + pr * math.cos(a), cy + pr * math.sin(a), 0.9, 0, 2 * math.pi)
            cr.set_source_rgb(*_bg()); cr.fill()
        # Pinca lateral direita
        _arc(cr, cx, cy, pr + 0.5, -0.55, 0.55)
        cr.set_line_width(lw + 2.4); cr.set_source_rgba(*_fg(), 0.35); cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.3, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _checkered_bar(cr, x, y, w, hh, pct):
        cols, rows = 10, 2; cw = w / cols; ch = min(hh - 2.0, 9.6) / rows; by = y + (hh - ch * rows) / 2
        f = cf(pct); col = qc(pct); lit = int(round(f * cols)) if pct is not None else 0
        for c in range(cols):
            for r_i in range(rows):
                cr.rectangle(x + c * cw + 0.3, by + r_i * ch + 0.3, cw - 0.6, ch - 0.6)
                alt = (c + r_i) % 2 == 0
                if pct is not None and c < lit:
                    cr.set_source_rgba(*col, 1.0 if alt else 0.45)
                else:
                    trk(cr, 1.2 if alt else 0.45)
                cr.fill()

    def _rpm_curve_bar(cr, x, y, w, hh, pct):
        bot = y + hh - 2.0
        pts = [(x, bot - 3.0), (x + w * 0.5, bot - 5.5), (x + w, bot - min(hh - 3.0, 10.5)), (x + w, bot), (x, bot)]
        _poly(cr, pts); trk(cr, 1.0); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            cr.rectangle(x, y, max(2.0, w * f), hh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()

    def _pit_lane_board(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; bw, bh, top = (36.0, 24.0, 7.0) if compact else (54.0, 36.0, 10.0)
        x0 = cx - bw / 2; cut = 5.0
        pts = [(x0 + cut, top), (x0 + bw - cut, top), (x0 + bw, top + cut), (x0 + bw, top + bh), (x0, top + bh), (x0, top + cut)]
        _poly(cr, pts); trk(cr, 0.85); cr.fill()
        _poly(cr, pts); cr.set_line_width(1.1); cr.set_source_rgba(*_sec(), 0.55); cr.stroke()
        bar_y, bar_h = top + bh - 6.0, 3.8
        rr(cr, x0 + 3.0, bar_y, bw - 6.0, bar_h, 1.8); trk(cr, 1.2); cr.fill()
        if pct is not None and pct > 0:
            rr(cr, x0 + 3.0, bar_y, max(3.0, (bw - 6.0) * cf(pct)), bar_h, 1.8); cr.set_source_rgb(*qc(pct)); cr.fill()
        dt(cr, cx, top + bh * 0.42, fmt(pct), 9.0 if compact else 12.2, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    # =========================================================================
    # 3.3 TIME (13)
    # =========================================================================

    def _clock_analog(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.4 if compact else 2.2)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 0.75); cr.fill()
        for i in range(12):
            a = -math.pi / 2 + i * math.pi / 6
            cr.set_line_width(1.3 if i % 3 == 0 else 0.7)
            cr.move_to(cx + (pr - 2.6) * math.cos(a), cy + (pr - 2.6) * math.sin(a))
            cr.line_to(cx + (pr - 0.4) * math.cos(a), cy + (pr - 0.4) * math.sin(a))
            trk(cr, 2.0); cr.stroke()
        if pct is not None and pct > 0:
            f = cf(pct); col = qc(pct); a = -math.pi / 2 + 2 * math.pi * f
            cr.new_sub_path(); cr.move_to(cx, cy); cr.arc(cx, cy, pr - 0.8, -math.pi / 2, a); cr.close_path()
            cr.set_source_rgba(*col, 0.35); cr.fill()
            cr.set_line_width(1.5); cr.move_to(cx, cy); cr.line_to(cx + pr * 0.76 * math.cos(a), cy + pr * 0.76 * math.sin(a))
            cr.set_source_rgb(*_fg()); cr.stroke()
        _badge_pct(cr, cx, cy + pr * 0.34, pct, 6.6 if compact else 8.8, _bg())
        sf(cr, cx, label, rst, compact)

    def _stopwatch_crown(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        cy2 = cy + 1.5; pr = r + (0.2 if compact else 1.0)
        # Coroa superior + botoes 45 graus
        cr.set_line_width(1.8); trk(cr, 2.2)
        cr.move_to(cx, cy2 - pr); cr.line_to(cx, cy2 - pr - 3.0)
        cr.move_to(cx - 3.2, cy2 - pr - 3.0); cr.line_to(cx + 3.2, cy2 - pr - 3.0); cr.stroke()
        for sgn in (-1, 1):
            a = -math.pi / 2 + sgn * 0.75
            cr.set_line_width(1.4)
            cr.move_to(cx + pr * math.cos(a), cy2 + pr * math.sin(a))
            cr.line_to(cx + (pr + 2.8) * math.cos(a), cy2 + (pr + 2.8) * math.sin(a)); cr.stroke()
        cr.set_line_width(2.8 if compact else 4.0)
        _arc(cr, cx, cy2, pr, 0, 2 * math.pi); trk(cr, 1.0); cr.stroke()
        if pct is not None and pct > 0:
            _arc(cr, cx, cy2, pr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cf(pct))
            cr.set_source_rgb(*qc(pct)); cr.stroke()
        dt(cr, cx, cy2, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _sundial(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; by = 27.0 if compact else 41.0; pr = 15.0 if compact else 22.0
        _arc(cr, cx, by, pr, math.pi, 2 * math.pi); trk(cr, 0.85); cr.fill()
        if pct is not None and pct > 0:
            f = cf(pct); ang = math.pi + math.pi * f
            cr.new_sub_path(); cr.move_to(cx, by); cr.arc(cx, by, pr, math.pi, ang); cr.close_path()
            cr.set_source_rgba(*qc(pct), 0.78); cr.fill()
            cr.set_line_width(1.6); cr.move_to(cx, by); cr.line_to(cx + pr * 0.92 * math.cos(ang), by + pr * 0.92 * math.sin(ang))
            cr.set_source_rgb(*_fg()); cr.stroke()
        cr.set_line_width(1.4); trk(cr, 2.0); cr.move_to(cx - pr - 2.0, by); cr.line_to(cx + pr + 2.0, by); cr.stroke()
        dt(cr, cx, by + (6.0 if compact else 8.0), fmt(pct), 7.6 if compact else 10.0, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _flip_clock(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; bw, bh, top = (36.0, 24.0, 6.5) if compact else (54.0, 36.0, 10.0)
        x0 = cx - bw / 2; f = cf(pct); col = qc(pct)
        rr(cr, x0, top, bw, bh, 4.0); trk(cr, 0.9); cr.fill()
        if pct is not None and f > 0:
            cr.save(); rr(cr, x0, top, bw, bh, 4.0); cr.clip()
            fw = bw * f
            cr.rectangle(x0, top, fw, bh); cr.set_source_rgb(*col); cr.fill()
            cr.rectangle(x0, top, fw, bh / 2); cr.set_source_rgba(1, 1, 1, 0.14); cr.fill()
            cr.restore()
        # Vinco horizontal central
        cr.set_line_width(1.6); cr.set_source_rgb(*_bg())
        cr.move_to(x0, top + bh / 2); cr.line_to(x0 + bw, top + bh / 2); cr.stroke()
        _badge_pct(cr, cx, top + bh / 2, pct, 8.2 if compact else 11.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _calendar_grid(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bh = (28.0, 12.0, 20.0) if compact else (42.0, 17.0, 30.0)
        x0 = cx - bw / 2; rr(cr, x0, top, bw, bh, 2.5); trk(cr, 0.85); cr.fill()
        rr(cr, x0, top, bw, 5.0 if compact else 7.0, 2.0); cr.set_source_rgb(*(qc(pct) if pct is not None else _muted())); cr.fill()
        cols, rows = 5, 3; lit = int(round(cf(pct) * cols * rows)) if pct is not None else 0
        gw = (bw - 4.0) / cols; gh = (bh - (7.0 if compact else 9.0) - 2.0) / rows
        gy0 = top + (6.5 if compact else 8.5)
        for idx in range(cols * rows):
            r_i, c_i = divmod(idx, cols)
            cr.rectangle(x0 + 2.0 + c_i * gw + 0.5, gy0 + r_i * gh + 0.5, gw - 1.0, gh - 1.0)
            cr.set_source_rgb(*qc(pct)) if (pct is not None and idx < lit) else trk(cr, 1.3)
            cr.fill()
        sf(cr, cx, label, rst, compact)

    def _timeline_dots(cr, x, y, w, hh, pct):
        cy = y + hh / 2; n = 5; f = cf(pct); col = qc(pct)
        cr.set_line_width(1.6); cr.move_to(x + 4.0, cy); cr.line_to(x + w - 4.0, cy); trk(cr, 1.1); cr.stroke()
        if pct is not None and f > 0:
            cr.move_to(x + 4.0, cy); cr.line_to(x + 4.0 + (w - 8.0) * f, cy); cr.set_source_rgb(*col); cr.stroke()
        for i in range(n):
            px = x + 4.0 + (w - 8.0) * (i / (n - 1))
            active = pct is not None and f >= (i / (n - 1)) - 0.05
            _arc(cr, px, cy, 3.0 if active else 2.4, 0, 2 * math.pi)
            cr.set_source_rgb(*col) if active else cr.set_source_rgb(*_bg()); cr.fill()
            if not active:
                _arc(cr, px, cy, 2.4, 0, 2 * math.pi); cr.set_line_width(1.0); trk(cr, 1.9); cr.stroke()

    def _metronome(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        top, bot, hw_t, hw_b = (12.0, 31.5, 5.5, 12.0) if compact else (17.0, 49.0, 8.0, 17.5)
        pts = [(cx - hw_t, top), (cx + hw_t, top), (cx + hw_b, bot), (cx - hw_b, bot)]
        _poly(cr, pts); trk(cr, 0.85); cr.fill()
        _poly(cr, pts); cr.set_line_width(1.1); trk(cr, 1.8); cr.stroke()
        ang = math.radians(-90 + (cf(pct) - 0.5) * 70)
        hl = (bot - top) * 0.92; col = qc(pct)
        cr.set_line_width(1.8); cr.move_to(cx, bot - 2.0)
        cr.line_to(cx + hl * math.cos(ang), bot - 2.0 + hl * math.sin(ang))
        cr.set_source_rgb(*(col if pct is not None else _muted())); cr.stroke()
        _arc(cr, cx + hl * 0.65 * math.cos(ang), bot - 2.0 + hl * 0.65 * math.sin(ang), 2.4, 0, 2 * math.pi)
        cr.set_source_rgb(*_fg()); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _pocket_watch(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        cy2 = cy + 2.0; pr = r + (0.0 if compact else 0.8)
        _arc(cr, cx, cy2 - pr - 3.6, 2.8, 0, 2 * math.pi); cr.set_line_width(1.2); trk(cr, 2.1); cr.stroke()
        cr.set_line_width(1.3); _arc(cr, cx, cy2, pr + 1.6, 0, 2 * math.pi); trk(cr, 1.3); cr.stroke()
        cr.set_line_width(2.4 if compact else 3.2); _arc(cr, cx, cy2, pr - 1.4, 0, 2 * math.pi); trk(cr, 0.8); cr.stroke()
        if pct is not None and pct > 0:
            _arc(cr, cx, cy2, pr - 1.4, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cf(pct))
            cr.set_source_rgb(*qc(pct)); cr.stroke()
        dt(cr, cx, cy2, fmt(pct), vf - 0.6, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _sand_bar_h(cr, x, y, w, hh, pct):
        bh = min(hh - 3.0, 9.5); by = y + (hh - bh) / 2
        rr(cr, x, by, w, bh, bh / 2); trk(cr, 1.0); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); rr(cr, x, by, w, bh, bh / 2); cr.clip()
            fx = x + w * f
            _poly(cr, [(x, by), (max(x, fx - 4.0), by), (min(x + w, fx + 4.0), by + bh), (x, by + bh)])
            cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()

    def _ring_sectors_4(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.8 if compact else 1.6); f = cf(pct); col = qc(pct)
        cr.set_line_width(4.2 if compact else 6.0); cr.set_line_cap(cairo.LINE_CAP_BUTT)
        span = math.radians(78)
        for i in range(4):
            a0 = -math.pi / 2 + i * (math.pi / 2) + math.radians(6)
            _arc(cr, cx, cy, pr, a0, a0 + span); trk(cr, 1.0); cr.stroke()
            part = max(0.0, min(1.0, f * 4.0 - i))
            if pct is not None and part > 0:
                _arc(cr, cx, cy, pr, a0, a0 + span * part); cr.set_source_rgb(*col); cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _sun_path_arc(cr, x, y, w, hh, pct):
        bot = y + hh - 2.0; top = y + 3.0; mid_x = x + w / 2
        cr.set_line_width(1.0); trk(cr, 1.6); cr.move_to(x, bot); cr.line_to(x + w, bot); cr.stroke()
        cr.set_line_width(1.6); cr.new_sub_path(); cr.move_to(x + 2, bot)
        cr.curve_to(x + w * 0.25, top, x + w * 0.75, top, x + w - 2, bot); trk(cr, 1.0); cr.stroke()
        if pct is not None:
            t = cf(pct); col = qc(pct)
            # Aproximacao poligonal da curva Bezier
            def _bz(u: float) -> Tuple[float, float]:
                p0, p1, p2, p3 = (x + 2, bot), (x + w * 0.25, top), (x + w * 0.75, top), (x + w - 2, bot)
                mu = 1.0 - u
                return (mu**3*p0[0] + 3*mu**2*u*p1[0] + 3*mu*u**2*p2[0] + u**3*p3[0],
                        mu**3*p0[1] + 3*mu**2*u*p1[1] + 3*mu*u**2*p2[1] + u**3*p3[1])
            pts = [_bz(t * k / 16.0) for k in range(17)]
            _poly(cr, pts, close=False); cr.set_line_width(1.8); cr.set_source_rgb(*col); cr.stroke()
            sx, sy = pts[-1]
            _arc(cr, sx, sy, 2.8, 0, 2 * math.pi); cr.set_source_rgb(*col); cr.fill()

    def _film_reel(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, _, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        _top_pct(cr, cx, pct, compact); cy2 = cy + (3.0 if compact else 4.0)
        _arc(cr, cx, cy2, pr * 0.85, 0, 2 * math.pi); trk(cr, 0.9); cr.fill()
        lit = int(round(cf(pct) * 5)) if pct is not None else 0; col = qc(pct)
        for i in range(5):
            a = -math.pi / 2 + i * (2 * math.pi / 5)
            _arc(cr, cx + pr * 0.46 * math.cos(a), cy2 + pr * 0.46 * math.sin(a), pr * 0.20, 0, 2 * math.pi)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else cr.set_source_rgb(*_bg())
            cr.fill()
        _arc(cr, cx, cy2, pr * 0.14, 0, 2 * math.pi); cr.set_source_rgb(*_fg()); cr.fill()
        sf(cr, cx, label, rst, compact)

    def _countdown_block(cr, x, y, w, hh, pct):
        weights = [12, 10, 8, 6, 5, 4]; tot = sum(weights); gap = 1.6
        avail = w - gap * (len(weights) - 1); bh = min(hh - 3.0, 9.0); by = y + (hh - bh) / 2
        lit = int(round(cf(pct) * len(weights))) if pct is not None else 0; col = qc(pct)
        cur = x
        for i, wt in enumerate(weights):
            sw = avail * (wt / tot)
            rr(cr, cur, by, sw, bh, 1.5)
            cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0)
            cr.fill(); cur += sw + gap

    # =========================================================================
    # 3.4 RPG HUD (13)
    # =========================================================================

    def _hp_bevel_bar(cr, x, y, w, hh, pct):
        bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2; sk = 3.5
        pts = [(x + sk, by), (x + w, by), (x + w - sk, by + bh), (x, by + bh)]
        _poly(cr, pts); trk(cr, 1.0); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fw = max(3.0, w * f)
            cr.rectangle(x, by, fw, bh); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.rectangle(x, by, fw, bh * 0.36); cr.set_source_rgba(1, 1, 1, 0.25); cr.fill()
            cr.restore()
        _poly(cr, pts); cr.set_line_width(1.0); cr.set_source_rgba(*_fg(), 0.38); cr.stroke()

    def _hearts_row(cr, x, y, w, hh, pct):
        n = 5; step = w / n; cy = y + hh / 2; sz = min(step * 0.88, hh - 2.0, 10.5)
        tot = cf(pct) * n if pct is not None else 0.0; col = qc(pct)
        for i in range(n):
            hx = x + step * (i + 0.5)
            _heart(cr, hx, cy, sz); trk(cr, 1.0); cr.fill()
            part = max(0.0, min(1.0, tot - i))
            if part > 0:
                cr.save()
                cr.rectangle(hx - sz * 0.65, cy - sz * 0.65, sz * 1.3 * part, sz * 1.3); cr.clip()
                _heart(cr, hx, cy, sz); cr.set_source_rgb(*col); cr.fill(); cr.restore()

    def _mana_flask(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        pr = 8.8 if compact else 13.5; bcy = 24.0 if compact else 36.5
        neck_w = 5.6 if compact else 8.5; neck_top = 12.0 if compact else 17.0
        rr(cr, cx - neck_w / 2, neck_top - 2.2, neck_w, 3.0, 1.0); trk(cr, 2.0); cr.fill()
        cr.rectangle(cx - neck_w / 2, neck_top, neck_w, bcy - neck_top); trk(cr, 0.9); cr.fill()
        _arc(cr, cx, bcy, pr, 0, 2 * math.pi); trk(cr, 0.9); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); _arc(cr, cx, bcy, pr - 1.0, 0, 2 * math.pi); cr.clip()
            fh = (pr * 2) * f; cr.rectangle(cx - pr, bcy + pr - fh, pr * 2, fh); cr.set_source_rgb(*qc(pct)); cr.fill()
            cr.restore()
        _arc(cr, cx, bcy, pr, 0, 2 * math.pi); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _xp_diamond_bar(cr, x, y, w, hh, pct):
        cy = y + hh / 2; f = cf(pct); col = qc(pct)
        cr.set_line_width(1.2); trk(cr, 1.3)
        cr.move_to(x + 3, cy - 1.5); cr.line_to(x + w - 3, cy - 1.5)
        cr.move_to(x + 3, cy + 1.5); cr.line_to(x + w - 3, cy + 1.5); cr.stroke()
        for ex in (x + 2.5, x + w - 2.5):
            _poly(cr, [(ex, cy - 2.8), (ex + 2.8, cy), (ex, cy + 2.8), (ex - 2.8, cy)]); trk(cr, 1.8); cr.fill()
        if pct is not None:
            px = x + 4.0 + (w - 8.0) * f
            cr.set_line_width(2.2); cr.move_to(x + 3, cy); cr.line_to(px, cy); cr.set_source_rgb(*col); cr.stroke()
            _poly(cr, [(px, cy - 4.8), (px + 4.8, cy), (px, cy + 4.8), (px - 4.8, cy)])
            cr.set_source_rgb(*col); cr.fill()

    def _stamina_ring(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (0.6 if compact else 1.4); lw = 5.0 if compact else 7.2
        cr.set_line_width(lw); cr.set_line_cap(cairo.LINE_CAP_BUTT)
        _arc(cr, cx, cy, pr, 0, 2 * math.pi); trk(cr, 1.0); cr.stroke()
        cr.set_line_width(1.0); _arc(cr, cx, cy, pr + lw / 2 + 1.2, 0, 2 * math.pi); trk(cr, 0.7); cr.stroke()
        if pct is not None and pct > 0:
            cr.set_line_width(lw); _arc(cr, cx, cy, pr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cf(pct))
            cr.set_source_rgb(*qc(pct)); cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.5, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _energy_cells_3(cr, x, y, w, hh, pct):
        n = 3; gap = 2.6; cw = (w - gap * (n - 1)) / n; bh = min(hh - 2.0, 10.0); by = y + (hh - bh) / 2
        tot = cf(pct) * n if pct is not None else 0.0; col = qc(pct)
        for i in range(n):
            ox = x + i * (cw + gap)
            rr(cr, ox, by, cw, bh, 2.2); trk(cr, 0.9); cr.fill()
            part = max(0.0, min(1.0, tot - i))
            if part > 0:
                rr(cr, ox + 1.0, by + 1.0, max(2.0, (cw - 2.0) * part), bh - 2.0, 1.5); cr.set_source_rgb(*col); cr.fill()
            rr(cr, ox, by, cw, bh, 2.2); cr.set_line_width(1.0); trk(cr, 1.8); cr.stroke()

    def _shield_pip_bar(cr, x, y, w, hh, pct):
        n = 5; step = w / n; cy = y + hh / 2; sw = min(step * 0.78, 9.5); sh = min(hh - 2.0, 11.0)
        tot = cf(pct) * n if pct is not None else 0.0; col = qc(pct)
        for i in range(n):
            scx = x + step * (i + 0.5)
            def _sp():
                h._shield_path(cr, scx, cy - sh / 2, sw, sh)
            _sp(); trk(cr, 1.0); cr.fill()
            part = max(0.0, min(1.0, tot - i))
            if part > 0:
                cr.save(); cr.rectangle(scx - sw, cy - sh, sw * 2 * part, sh * 2); cr.clip()
                _sp(); cr.set_source_rgb(*col); cr.fill(); cr.restore()

    def _boss_bar_ornate(cr, x, y, w, hh, pct):
        cy = y + hh / 2; bh = min(hh - 4.0, 8.0); tip = 4.5
        pts = [(x, cy), (x + tip, cy - bh / 2), (x + w - tip, cy - bh / 2), (x + w, cy), (x + w - tip, cy + bh / 2), (x + tip, cy + bh / 2)]
        _poly(cr, pts); trk(cr, 1.0); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            cr.rectangle(x, cy - bh, max(3.0, w * cf(pct)), bh * 2); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.1); cr.set_source_rgba(*_fg(), 0.45); cr.stroke()

    def _ammo_mag(cr, x, y, w, hh, pct):
        n = 8; step = w / n; bh = min(hh - 2.0, 10.5); by = y + (hh - bh) / 2
        lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            ox = x + i * step + 1.0; bw = max(2.2, step - 2.2)
            pts = [(ox + 1.4, by), (ox + bw, by + 2.0), (ox + bw - 1.4, by + bh), (ox, by + bh)]
            _poly(cr, pts); cr.set_source_rgb(*col) if (pct is not None and i < lit) else trk(cr, 1.0); cr.fill()

    def _dice_d20_outline(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.2 if compact else 2.0)
        pts = [(cx + pr * math.cos(-math.pi / 2 + i * math.pi / 3), cy + pr * math.sin(-math.pi / 2 + i * math.pi / 3)) for i in range(6)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        f = cf(pct)
        if pct is not None and f > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = 2 * pr * f; cr.rectangle(cx - pr - 1, cy + pr - fh, 2 * pr + 2, fh + 1); cr.set_source_rgba(*qc(pct), 0.80); cr.fill(); cr.restore()
        # Facetas internas leves
        cr.set_line_width(0.8); cr.set_source_rgba(*_fg(), 0.22)
        inner = [(cx + pr * 0.52 * math.cos(-math.pi / 2 + i * 2 * math.pi / 3), cy + pr * 0.52 * math.sin(-math.pi / 2 + i * 2 * math.pi / 3)) for i in range(3)]
        _poly(cr, inner)
        for i in range(3):
            cr.move_to(*inner[i]); cr.line_to(*pts[i * 2])
        cr.stroke()
        _poly(cr, pts); cr.set_line_width(1.2); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        _badge_pct(cr, cx, cy, pct, 6.7 if compact else 9.0, _bg())
        sf(cr, cx, label, rst, compact)

    def _quest_banner(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        bw, top, bot = (18.0, 12.0, 32.0) if compact else (26.0, 17.0, 50.0)
        x0 = cx - bw / 2
        cr.set_line_width(1.6); trk(cr, 2.2); cr.move_to(x0 - 2.0, top); cr.line_to(x0 + bw + 2.0, top); cr.stroke()
        pts = [(x0, top), (x0 + bw, top), (x0 + bw, bot), (cx, bot - 5.5), (x0, bot)]
        _poly(cr, pts); trk(cr, 0.9); cr.fill()
        if pct is not None and pct > 0:
            cr.save(); _poly(cr, pts); cr.clip()
            fh = (bot - top) * cf(pct); cr.rectangle(x0, bot - fh, bw, fh); cr.set_source_rgb(*qc(pct)); cr.fill(); cr.restore()
        _poly(cr, pts); cr.set_line_width(1.1); cr.set_source_rgb(*(qc(pct) if pct is not None else _sec())); cr.stroke()
        sf(cr, cx, label, rst, compact)

    def _crosshair_hud(cr, w, hh, pct, label, rst, compact):
        cx, cy, r, vf, _, _ = sm(w, hh, compact)
        pr = r + (1.0 if compact else 1.8); f = cf(pct); col = qc(pct)
        cr.set_line_width(2.6 if compact else 3.6); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(4):
            a0 = -math.pi / 4 + i * math.pi / 2 - 0.42
            _arc(cr, cx, cy, pr, a0, a0 + 0.84); trk(cr, 1.0); cr.stroke()
            part = max(0.0, min(1.0, f * 4.0 - i))
            if pct is not None and part > 0:
                _arc(cr, cx, cy, pr, a0, a0 + 0.84 * part); cr.set_source_rgb(*col); cr.stroke()
        dt(cr, cx, cy, fmt(pct), vf - 0.4, _txt_c(pct), bold=True)
        sf(cr, cx, label, rst, compact)

    def _coin_stack(cr, w, hh, pct, label, rst, compact):
        cx = w / 2; _top_pct(cr, cx, pct, compact)
        n = 6; rx = 10.0 if compact else 14.0; ry = 2.6 if compact else 3.6; bot = 30.0 if compact else 47.0
        dy = 3.0 if compact else 4.6; lit = int(round(cf(pct) * n)) if pct is not None else 0; col = qc(pct)
        for i in range(n):
            yy = bot - i * dy
            cr.save(); cr.translate(cx, yy); cr.scale(rx, ry); _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
            if pct is not None and i < lit:
                cr.set_source_rgb(*col); cr.fill()
                cr.save(); cr.translate(cx, yy); cr.scale(rx, ry); _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
                cr.set_line_width(0.8); cr.set_source_rgba(*_bg(), 0.7); cr.stroke()
            else:
                trk(cr, 0.9); cr.fill()
                cr.save(); cr.translate(cx, yy); cr.scale(rx, ry); _arc(cr, 0, 0, 1.0, 0, 2 * math.pi); cr.restore()
                cr.set_line_width(0.7); trk(cr, 1.5); cr.stroke()
        sf(cr, cx, label, rst, compact)

    side = {
        "altimeter": _altimeter, "attitude_horizon": _attitude_horizon, "heading_bug": _heading_bug,
        "vario_needle": _vario_needle, "prop_blade": _prop_blade, "glide_slope": _glide_slope,
        "beacon_strobe": _beacon_strobe,
        "tacho_redline": _tacho_redline, "speedo_digital": _speedo_digital, "boost_turbo": _boost_turbo,
        "fuel_pump_dial": _fuel_pump_dial, "nitro_bottle": _nitro_bottle, "brake_caliper": _brake_caliper,
        "pit_lane_board": _pit_lane_board,
        "clock_analog": _clock_analog, "stopwatch_crown": _stopwatch_crown, "sundial": _sundial,
        "flip_clock": _flip_clock, "calendar_grid": _calendar_grid, "metronome": _metronome,
        "pocket_watch": _pocket_watch, "ring_sectors_4": _ring_sectors_4, "film_reel": _film_reel,
        "mana_flask": _mana_flask, "stamina_ring": _stamina_ring, "dice_d20_outline": _dice_d20_outline,
        "quest_banner": _quest_banner, "crosshair_hud": _crosshair_hud, "coin_stack": _coin_stack,
    }
    row = {
        "airspeed_tape": _airspeed_tape, "runway_lights": _runway_lights, "mach_chevron": _mach_chevron,
        "fuel_tank_wing": _fuel_tank_wing, "flight_level_steps": _flight_level_steps, "compass_bar_h": _compass_bar_h,
        "gear_shift_leds": _gear_shift_leds, "odometer_drum": _odometer_drum, "race_track_oval": _race_track_oval,
        "checkered_bar": _checkered_bar, "rpm_curve_bar": _rpm_curve_bar,
        "timeline_dots": _timeline_dots, "sand_bar_h": _sand_bar_h, "sun_path_arc": _sun_path_arc,
        "countdown_block": _countdown_block,
        "hp_bevel_bar": _hp_bevel_bar, "hearts_row": _hearts_row, "xp_diamond_bar": _xp_diamond_bar,
        "energy_cells_3": _energy_cells_3, "shield_pip_bar": _shield_pip_bar, "boss_bar_ornate": _boss_bar_ornate,
        "ammo_mag": _ammo_mag,
    }
    return side, row
