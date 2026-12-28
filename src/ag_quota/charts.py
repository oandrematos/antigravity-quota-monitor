"""Renderizadores Cairo leves e precisos para os 50 estilos de medidores."""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional, Tuple

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from . import constants

# Tokens de cor dinamicos (atualizados ao vivo pelo ThemeManager).
_COLOR_TRACK: Tuple[float, float, float, float] = (0.580, 0.639, 0.722, 0.22)
_COLOR_TEXT_MAIN = (0.945, 0.961, 0.976)    # #f1f5f9
_COLOR_TEXT_STRONG = (0.973, 0.980, 0.988)  # #f8fafc
_COLOR_TEXT_SEC = (0.580, 0.639, 0.722)     # #94a3b8
_COLOR_TEXT_MUTED = (0.518, 0.588, 0.678)   # #8496ad
_COLOR_OK = (0.063, 0.725, 0.506)           # #10b981
_COLOR_WARN = (0.961, 0.620, 0.043)         # #f59e0b
_COLOR_CRIT = (0.957, 0.247, 0.369)         # #f43f5e
_COLOR_EMPTY_BG = (0.118, 0.161, 0.231)     # #1e293b
_COLOR_CARD_BG = (0.059, 0.090, 0.165)      # #0f172a
_IS_LIGHT = False


def _hex_rgb(val: str) -> Tuple[float, float, float]:
    h = val.strip().lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def set_active_palette(palette: Dict[str, str], variant: str) -> None:
    """Atualiza cores dos graficos Cairo quando o usuario troca tema ou claro/escuro."""
    global _COLOR_TRACK, _COLOR_TEXT_MAIN, _COLOR_TEXT_STRONG, _COLOR_TEXT_SEC, _COLOR_TEXT_MUTED
    global _COLOR_OK, _COLOR_WARN, _COLOR_CRIT, _COLOR_EMPTY_BG, _COLOR_CARD_BG, _IS_LIGHT
    _IS_LIGHT = variant == "light"
    _COLOR_TRACK = (0.059, 0.090, 0.165, 0.15) if _IS_LIGHT else (0.580, 0.639, 0.722, 0.22)
    _COLOR_TEXT_MAIN = _hex_rgb(palette["fg"])
    _COLOR_TEXT_STRONG = _hex_rgb(palette["fg"])
    _COLOR_TEXT_SEC = _hex_rgb(palette["fg_sec"])
    _COLOR_TEXT_MUTED = _hex_rgb(palette["fg_muted"])
    _COLOR_OK = _hex_rgb(palette["ok"])
    _COLOR_WARN = _hex_rgb(palette["warn"])
    _COLOR_CRIT = _hex_rgb(palette["crit"])
    _COLOR_EMPTY_BG = _hex_rgb(palette["bg_control"])
    _COLOR_CARD_BG = _hex_rgb(palette.get("bg_card", palette["bg_control"]))


def _set_track_source(cr: cairo.Context, alpha_mul: float = 1.0) -> None:
    r, g, b, a = _COLOR_TRACK
    cr.set_source_rgba(r, g, b, max(0.0, min(1.0, a * alpha_mul)))


def quota_color(pct: Optional[float]) -> Tuple[float, float, float]:
    if pct is None:
        return _COLOR_EMPTY_BG
    if pct >= 50.0:
        return _COLOR_OK
    if pct >= 20.0:
        return _COLOR_WARN
    return _COLOR_CRIT


def _clamp_frac(pct: Optional[float]) -> float:
    if pct is None:
        return 0.0
    return max(0.0, min(1.0, float(pct) / 100.0))


def _contrast_fg(rgb: Tuple[float, float, float]) -> Tuple[float, float, float]:
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return (0.06, 0.09, 0.16) if lum > 0.56 else (0.98, 0.99, 1.0)


def fmt_pct(pct: Optional[float], *, include_symbol: bool = True) -> str:
    if pct is None:
        return "--"
    val = int(round(max(0.0, min(100.0, pct))))
    return f"{val}%" if include_symbol else str(val)


def _draw_centered_text(
    cr: cairo.Context,
    cx: float,
    cy: float,
    text: str,
    font_size: float,
    color: Tuple[float, float, float],
    *,
    bold: bool = False,
) -> None:
    cr.select_font_face(
        "Ubuntu",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    cr.set_font_size(font_size)
    ext = cr.text_extents(text)
    cr.set_source_rgb(*color)
    cr.move_to(cx - ext.width / 2.0 - ext.x_bearing, cy - ext.height / 2.0 - ext.y_bearing)
    cr.show_text(text)


def _draw_left_text(
    cr: cairo.Context,
    x: float,
    cy: float,
    text: str,
    font_size: float,
    color: Tuple[float, float, float],
    *,
    bold: bool = False,
) -> None:
    cr.select_font_face(
        "Ubuntu",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    cr.set_font_size(font_size)
    ext = cr.text_extents(text)
    cr.set_source_rgb(*color)
    cr.move_to(x - ext.x_bearing, cy - ext.height / 2.0 - ext.y_bearing)
    cr.show_text(text)


def _draw_right_text(
    cr: cairo.Context,
    right_x: float,
    cy: float,
    text: str,
    font_size: float,
    color: Tuple[float, float, float],
    *,
    bold: bool = False,
) -> None:
    cr.select_font_face(
        "Ubuntu",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    cr.set_font_size(font_size)
    ext = cr.text_extents(text)
    cr.set_source_rgb(*color)
    cr.move_to(right_x - ext.width - ext.x_bearing, cy - ext.height / 2.0 - ext.y_bearing)
    cr.show_text(text)


def _rounded_rect(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def _hexagon_path(cr: cairo.Context, cx: float, cy: float, r: float) -> None:
    cr.new_sub_path()
    for i in range(6):
        ang = -math.pi / 2.0 + i * (math.pi / 3.0)
        x = cx + r * math.cos(ang)
        y = cy + r * math.sin(ang)
        if i == 0:
            cr.move_to(x, y)
        else:
            cr.line_to(x, y)
    cr.close_path()


def _star_path(cr: cairo.Context, cx: float, cy: float, outer_r: float, inner_r: float) -> None:
    cr.new_sub_path()
    for i in range(10):
        r = outer_r if i % 2 == 0 else inner_r
        ang = -math.pi / 2.0 + i * (math.pi / 5.0)
        x = cx + r * math.cos(ang)
        y = cy + r * math.sin(ang)
        if i == 0:
            cr.move_to(x, y)
        else:
            cr.line_to(x, y)
    cr.close_path()


def _diamond_path(cr: cairo.Context, cx: float, cy: float, rx: float, ry: float) -> None:
    cr.new_sub_path()
    cr.move_to(cx, cy - ry)
    cr.line_to(cx + rx, cy)
    cr.line_to(cx, cy + ry)
    cr.line_to(cx - rx, cy)
    cr.close_path()


def _shield_path(cr: cairo.Context, cx: float, top_y: float, w: float, h: float) -> None:
    hw = w / 2.0
    cr.new_sub_path()
    cr.move_to(cx, top_y)
    cr.line_to(cx + hw, top_y + h * 0.14)
    cr.line_to(cx + hw * 0.92, top_y + h * 0.56)
    cr.curve_to(cx + hw * 0.72, top_y + h * 0.84, cx + hw * 0.30, top_y + h * 0.94, cx, top_y + h)
    cr.curve_to(cx - hw * 0.30, top_y + h * 0.94, cx - hw * 0.72, top_y + h * 0.84, cx - hw * 0.92, top_y + h * 0.56)
    cr.line_to(cx - hw, top_y + h * 0.14)
    cr.close_path()


def _polyline_partial(cr: cairo.Context, pts: List[Tuple[float, float]], frac: float) -> Optional[Tuple[float, float]]:
    if frac <= 0.0 or len(pts) < 2:
        return None
    segs: List[float] = []
    total = 0.0
    for i in range(len(pts) - 1):
        d = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        segs.append(d)
        total += d
    target = total * min(1.0, frac)
    rem = target
    cr.move_to(*pts[0])
    last = pts[0]
    for i, d in enumerate(segs):
        if rem >= d:
            cr.line_to(*pts[i + 1])
            rem -= d
            last = pts[i + 1]
        else:
            t = rem / d if d > 0 else 0.0
            nx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
            ny = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
            cr.line_to(nx, ny)
            last = (nx, ny)
            break
    return last


# ==============================================================================
# WIDGETS BASE (6 originais preservados com fidelidade + novas primitivas)
# ==============================================================================

class CircularGaugeWidget(Gtk.DrawingArea):
    """Anel circular (donut) padrao."""

    def __init__(self, pct: Optional[float], label: str, *, reset_short: str = "", compact: bool = True, tooltip: str = ""):
        super().__init__()
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        self.set_size_request(40, 44) if compact else self.set_size_request(62, 74)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cx = alloc.width / 2.0
        if self.compact:
            cy, radius, lw, val_size, lbl_y, lbl_size = 17.0, 13.0, 3.2, 7.6, 38.0, 8.5
        else:
            cy, radius, lw, val_size, lbl_y, lbl_size = 28.0, 22.0, 4.5, 11.5, 59.0, 10.0

        cr.set_antialias(cairo.ANTIALIAS_BEST)
        cr.set_line_width(lw)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.new_sub_path()
        cr.arc(cx, cy, radius, 0, 2.0 * math.pi)
        _set_track_source(cr)
        cr.stroke()

        frac = _clamp_frac(self.pct)
        if self.pct is not None and frac > 0.0:
            cr.new_sub_path()
            cr.arc(cx, cy, radius, -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
            cr.set_source_rgb(*quota_color(self.pct))
            cr.stroke()

        _draw_centered_text(cr, cx, cy, fmt_pct(self.pct), val_size, _COLOR_TEXT_STRONG if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        _draw_centered_text(cr, cx, lbl_y, self.label, lbl_size, _COLOR_TEXT_SEC)
        if not self.compact and self.reset_short:
            _draw_centered_text(cr, cx, 70.0, self.reset_short, 9.0, _COLOR_TEXT_MUTED)
        return False


class SemiGaugeWidget(Gtk.DrawingArea):
    """Semi-anel (velocimetro) de 180 graus."""

    def __init__(self, pct: Optional[float], label: str, *, reset_short: str = "", compact: bool = True, tooltip: str = ""):
        super().__init__()
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        self.set_size_request(46, 38) if compact else self.set_size_request(68, 54)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cx = alloc.width / 2.0
        if self.compact:
            cy, radius, lw, val_y, val_size, lbl_y, lbl_size, lbl_text = 25.0, 15.0, 3.5, 22.0, 8.0, 34.0, 8.5, self.label
        else:
            cy, radius, lw, val_y, val_size, lbl_y, lbl_size = 34.0, 23.0, 5.0, 30.0, 11.5, 48.0, 9.5
            lbl_text = f"{self.label} · {self.reset_short}" if self.reset_short else self.label

        cr.set_antialias(cairo.ANTIALIAS_BEST)
        cr.set_line_width(lw)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.new_sub_path()
        cr.arc(cx, cy, radius, math.pi, 2.0 * math.pi)
        _set_track_source(cr)
        cr.stroke()

        frac = _clamp_frac(self.pct)
        if self.pct is not None and frac > 0.0:
            cr.new_sub_path()
            cr.arc(cx, cy, radius, math.pi, math.pi + math.pi * frac)
            cr.set_source_rgb(*quota_color(self.pct))
            cr.stroke()

        _draw_centered_text(cr, cx, val_y, fmt_pct(self.pct), val_size, _COLOR_TEXT_STRONG if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        _draw_centered_text(cr, cx, lbl_y, lbl_text, lbl_size, _COLOR_TEXT_SEC)
        return False


class VerticalBarWidget(Gtk.DrawingArea):
    """Coluna vertical compacta (equalizador)."""

    def __init__(self, pct: Optional[float], label: str, *, reset_short: str = "", compact: bool = True, tooltip: str = ""):
        super().__init__()
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        self.set_size_request(28, 44) if compact else self.set_size_request(44, 72)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cx = alloc.width / 2.0
        if self.compact:
            bar_w, top_y, bar_h, r, val_y, val_size, lbl_y, lbl_size = 8.0, 12.0, 21.0, 4.0, 6.0, 8.2, 40.0, 8.2
        else:
            bar_w, top_y, bar_h, r, val_y, val_size, lbl_y, lbl_size = 12.0, 16.0, 38.0, 5.0, 9.0, 10.5, 65.0, 9.5

        _draw_centered_text(cr, cx, val_y, fmt_pct(self.pct), val_size, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        bar_x = cx - bar_w / 2.0
        _rounded_rect(cr, bar_x, top_y, bar_w, bar_h, r)
        _set_track_source(cr)
        cr.fill()

        frac = _clamp_frac(self.pct)
        if self.pct is not None and frac > 0.0:
            fill_h = max(3.0, bar_h * frac)
            _rounded_rect(cr, bar_x, top_y + bar_h - fill_h, bar_w, fill_h, r)
            cr.set_source_rgb(*quota_color(self.pct))
            cr.fill()

        _draw_centered_text(cr, cx, lbl_y, self.label, lbl_size, _COLOR_TEXT_SEC)
        return False


class HorizontalBarRowWidget(Gtk.DrawingArea):
    """Barra horizontal enxuta."""

    def __init__(self, pct: Optional[float], label: str, *, reset_short: str = "", compact: bool = True, tooltip: str = ""):
        super().__init__()
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        if compact:
            self.set_size_request(104, 18)
        else:
            self.set_size_request(132, 26)
            self.set_hexpand(True)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        w, h = alloc.width, alloc.height
        if self.compact:
            bar_x, bar_w, bar_h, bar_y = 26.0, max(20.0, w - 58.0), 6.0, (h - 6.0) / 2.0
            _draw_left_text(cr, 0.0, h / 2.0, self.label, 9.0, _COLOR_TEXT_SEC)
            _rounded_rect(cr, bar_x, bar_y, bar_w, bar_h, 3.0)
            _set_track_source(cr)
            cr.fill()
            frac = _clamp_frac(self.pct)
            if self.pct is not None and frac > 0:
                _rounded_rect(cr, bar_x, bar_y, max(3.0, bar_w * frac), bar_h, 3.0)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.fill()
            _draw_right_text(cr, w, h / 2.0, fmt_pct(self.pct), 9.4, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        else:
            _draw_left_text(cr, 0.0, 7.0, self.label, 10.2, _COLOR_TEXT_SEC)
            if self.reset_short:
                cr.select_font_face("Ubuntu", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                cr.set_font_size(10.2)
                lw = cr.text_extents(self.label).x_advance
                _draw_left_text(cr, lw + 6.0, 7.0, f"· {self.reset_short}", 9.2, _COLOR_TEXT_MUTED)
            _draw_right_text(cr, w, 7.0, fmt_pct(self.pct), 10.5, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
            _rounded_rect(cr, 0.0, 16.0, w, 7.0, 3.5)
            _set_track_source(cr)
            cr.fill()
            frac = _clamp_frac(self.pct)
            if self.pct is not None and frac > 0:
                _rounded_rect(cr, 0.0, 16.0, max(4.0, w * frac), 7.0, 3.5)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.fill()
        return False


class SegmentedBarRowWidget(Gtk.DrawingArea):
    """Barra segmentada (10 blocos)."""

    def __init__(self, pct: Optional[float], label: str, *, reset_short: str = "", compact: bool = True, tooltip: str = ""):
        super().__init__()
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        if compact:
            self.set_size_request(104, 18)
        else:
            self.set_size_request(132, 26)
            self.set_hexpand(True)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        w, h = alloc.width, alloc.height
        segs, gap, color = 10, (1.2 if self.compact else 2.0), quota_color(self.pct)
        full_cnt = int(round(max(0.0, min(100.0, self.pct)) / 10.0)) if self.pct is not None else 0
        if self.compact:
            bar_x, bar_w = 26.0, max(36.0, w - 58.0)
            seg_w, seg_h, seg_y = (bar_w - gap * (segs - 1)) / segs, 8.0, (h - 8.0) / 2.0
            _draw_left_text(cr, 0.0, h / 2.0, self.label, 9.0, _COLOR_TEXT_SEC)
            for idx in range(segs):
                _rounded_rect(cr, bar_x + idx * (seg_w + gap), seg_y, seg_w, seg_h, 1.2)
                cr.set_source_rgb(*color) if (self.pct is not None and idx < full_cnt) else _set_track_source(cr)
                cr.fill()
            _draw_right_text(cr, w, h / 2.0, fmt_pct(self.pct), 9.4, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        else:
            _draw_left_text(cr, 0.0, 7.0, self.label, 10.2, _COLOR_TEXT_SEC)
            if self.reset_short:
                cr.select_font_face("Ubuntu", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                cr.set_font_size(10.2)
                lw = cr.text_extents(self.label).x_advance
                _draw_left_text(cr, lw + 6.0, 7.0, f"· {self.reset_short}", 9.2, _COLOR_TEXT_MUTED)
            _draw_right_text(cr, w, 7.0, fmt_pct(self.pct), 10.5, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
            seg_w, seg_h, seg_y = (w - gap * (segs - 1)) / segs, 9.0, 15.0
            for idx in range(segs):
                _rounded_rect(cr, idx * (seg_w + gap), seg_y, seg_w, seg_h, 2.5)
                cr.set_source_rgb(*color) if (self.pct is not None and idx < full_cnt) else _set_track_source(cr)
                cr.fill()
        return False


class TableCellBarWidget(Gtk.DrawingArea):
    """Celula de tabela densa."""

    def __init__(self, pct: Optional[float], *, width: int = 44, tooltip: str = ""):
        super().__init__()
        self.pct = pct
        self.set_size_request(width, 26)
        self.set_valign(Gtk.Align.CENTER)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        w = widget.get_allocation().width
        _draw_centered_text(cr, w / 2.0, 8.5, fmt_pct(self.pct), 9.6, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        _rounded_rect(cr, 2.0, 18.0, w - 4.0, 4.0, 2.0)
        _set_track_source(cr)
        cr.fill()
        frac = _clamp_frac(self.pct)
        if self.pct is not None and frac > 0:
            _rounded_rect(cr, 2.0, 18.0, max(3.0, (w - 4.0) * frac), 4.0, 2.0)
            cr.set_source_rgb(*quota_color(self.pct))
            cr.fill()
        return False


# ==============================================================================
# 44 NOVOS ESTILOS VIA RENDERIZADORES MODULARES (SIDE-BY-SIDE & STACKED)
# ==============================================================================

_SideDrawFn = Callable[[cairo.Context, float, float, Optional[float], str, str, bool], None]
_RowDrawFn = Callable[[cairo.Context, float, float, float, float, Optional[float]], None]


class CustomSideGaugeWidget(Gtk.DrawingArea):
    """Widget generico Cairo para estilos lado a lado (aneis, colunas, tech, geo, minimal)."""

    def __init__(
        self,
        draw_fn: _SideDrawFn,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self._draw_fn = draw_fn
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        if compact:
            self.set_size_request(44, 44)
        else:
            self.set_size_request(66, 72)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cr.set_antialias(cairo.ANTIALIAS_BEST)
        self._draw_fn(cr, float(alloc.width), float(alloc.height), self.pct, self.label, self.reset_short, self.compact)
        return False


class CustomRowBarWidget(Gtk.DrawingArea):
    """Widget generico Cairo para estilos em linha horizontal empilhada."""

    def __init__(
        self,
        draw_fn: _RowDrawFn,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self._draw_fn = draw_fn
        self.pct, self.label, self.reset_short, self.compact = pct, label, reset_short, compact
        if compact:
            self.set_size_request(104, 19)
        else:
            self.set_size_request(132, 27)
            self.set_hexpand(True)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        w, h = float(alloc.width), float(alloc.height)
        cr.set_antialias(cairo.ANTIALIAS_BEST)
        if self.compact:
            bx = 24.0
            bw = max(28.0, w - bx - 30.0)
            bh = h - 4.0
            _draw_left_text(cr, 0.0, h / 2.0, self.label, 8.6, _COLOR_TEXT_SEC)
            self._draw_fn(cr, bx, 2.0, bw, bh, self.pct)
            _draw_right_text(cr, w, h / 2.0, fmt_pct(self.pct), 9.0, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
        else:
            _draw_left_text(cr, 0.0, 6.5, self.label, 10.0, _COLOR_TEXT_SEC)
            if self.reset_short:
                cr.select_font_face("Ubuntu", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                cr.set_font_size(10.0)
                lw = cr.text_extents(self.label).x_advance
                _draw_left_text(cr, lw + 6.0, 6.5, f"· {self.reset_short}", 9.0, _COLOR_TEXT_MUTED)
            _draw_right_text(cr, w, 6.5, fmt_pct(self.pct), 10.2, _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED, bold=True)
            self._draw_fn(cr, 0.0, 14.0, w, max(9.0, h - 16.0), self.pct)
        return False


def _side_metrics(w: float, h: float, compact: bool) -> Tuple[float, float, float, float, float, float]:
    """Retorna (cx, cy, radius, val_font, lbl_y, lbl_font)."""
    if compact:
        return (w / 2.0, 18.0, min(w, h) * 0.30, 7.6, 39.0, 8.0)
    return (w / 2.0, 27.0, 21.0, 11.0, 58.0, 9.6)


def _side_footer(cr: cairo.Context, cx: float, label: str, reset_short: str, compact: bool) -> None:
    if compact:
        _draw_centered_text(cr, cx, 39.0, label, 8.0, _COLOR_TEXT_SEC)
    else:
        _draw_centered_text(cr, cx, 58.0, label, 9.6, _COLOR_TEXT_SEC)
        if reset_short:
            _draw_centered_text(cr, cx, 68.5, reset_short, 8.6, _COLOR_TEXT_MUTED)


# --- Categoria 1: Aneis e Arcos ---

def _draw_arc_270(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    start, span = math.radians(135), math.radians(270)
    lw = 3.2 if compact else 4.8
    cr.set_line_width(lw)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.new_sub_path()
    cr.arc(cx, cy, r, start, start + span)
    _set_track_source(cr)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        cr.new_sub_path()
        cr.arc(cx, cy, r, start, start + span * frac)
        cr.set_source_rgb(*quota_color(pct))
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_ring_dashed(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    segs = 12
    step = 2.0 * math.pi / segs
    gap = step * 0.24
    lit = int(round(_clamp_frac(pct) * segs)) if pct is not None else 0
    col = quota_color(pct)
    cr.set_line_width(3.4 if compact else 5.0)
    cr.set_line_cap(cairo.LINE_CAP_BUTT)
    for i in range(segs):
        a0 = -math.pi / 2.0 + i * step + gap / 2.0
        a1 = -math.pi / 2.0 + (i + 1) * step - gap / 2.0
        cr.new_sub_path()
        cr.arc(cx, cy, r, a0, a1)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_ring_thick(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    lw = 5.4 if compact else 8.2
    cr.set_line_width(lw)
    cr.set_line_cap(cairo.LINE_CAP_BUTT)
    cr.new_sub_path()
    cr.arc(cx, cy, r - lw * 0.12, 0, 2.0 * math.pi)
    _set_track_source(cr)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        cr.new_sub_path()
        cr.arc(cx, cy, r - lw * 0.12, -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
        cr.set_source_rgb(*quota_color(pct))
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.3, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_ring_double(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    col = quota_color(pct)
    frac = _clamp_frac(pct)
    # Anel externo fino
    cr.set_line_width(1.6 if compact else 2.2)
    cr.new_sub_path()
    cr.arc(cx, cy, r + (1.4 if compact else 2.4), 0, 2.0 * math.pi)
    _set_track_source(cr, 0.8)
    cr.stroke()
    if pct is not None and frac > 0:
        cr.new_sub_path()
        cr.arc(cx, cy, r + (1.4 if compact else 2.4), -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
        cr.set_source_rgb(*col)
        cr.stroke()
    # Anel interno
    cr.set_line_width(2.0 if compact else 2.8)
    cr.new_sub_path()
    cr.arc(cx, cy, r - (2.0 if compact else 2.6), 0, 2.0 * math.pi)
    _set_track_source(cr, 0.65)
    cr.stroke()
    if pct is not None and frac > 0:
        cr.new_sub_path()
        cr.arc(cx, cy, r - (2.0 if compact else 2.6), -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
        cr.set_source_rgba(*col, 0.72)
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.4, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_ring_ticks(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    ticks = 16
    lit = int(round(_clamp_frac(pct) * ticks)) if pct is not None else 0
    col = quota_color(pct)
    cr.set_line_width(1.6 if compact else 2.2)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(ticks):
        ang = -math.pi / 2.0 + (2.0 * math.pi * i / ticks)
        r_in = r - (3.2 if i % 4 == 0 else 2.0) * (1.0 if compact else 1.5)
        r_out = r + (1.4 if compact else 2.2)
        cr.move_to(cx + r_in * math.cos(ang), cy + r_in * math.sin(ang))
        cr.line_to(cx + r_out * math.cos(ang), cy + r_out * math.sin(ang))
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.3, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_pie_fill(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    pr = r + (1.2 if compact else 2.0)
    cr.new_sub_path()
    cr.arc(cx, cy, pr, 0, 2.0 * math.pi)
    _set_track_source(cr)
    cr.fill()
    frac = _clamp_frac(pct)
    col = quota_color(pct)
    if pct is not None and frac > 0:
        cr.new_sub_path()
        cr.move_to(cx, cy)
        cr.arc(cx, cy, pr, -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
        cr.close_path()
        cr.set_source_rgb(*col)
        cr.fill()
    # Pastilha central sutil garante contraste maximo do % sobre a pizza.
    cr.new_sub_path()
    cr.arc(cx, cy, pr * 0.62, 0, 2.0 * math.pi)
    cr.set_source_rgba(*_COLOR_CARD_BG, 0.88)
    cr.fill()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.2, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_compass_arc(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    cy = 21.0 if compact else 32.0
    r = 14.5 if compact else 22.0
    start, span = math.radians(160), math.radians(220)
    col = quota_color(pct)
    cr.set_line_width(2.6 if compact else 3.8)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.new_sub_path()
    cr.arc(cx, cy, r, start, start + span)
    _set_track_source(cr)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        ang = start + span * frac
        cr.new_sub_path()
        cr.arc(cx, cy, r, start, ang)
        cr.set_source_rgb(*col)
        cr.stroke()
        # Ponteiro fino
        cr.set_line_width(1.6 if compact else 2.2)
        cr.move_to(cx, cy)
        cr.line_to(cx + (r - 2.0) * math.cos(ang), cy + (r - 2.0) * math.sin(ang))
        cr.set_source_rgb(*_COLOR_TEXT_STRONG)
        cr.stroke()
        cr.new_sub_path()
        cr.arc(cx, cy, 2.0 if compact else 2.8, 0, 2.0 * math.pi)
        cr.set_source_rgb(*col)
        cr.fill()
    _draw_centered_text(cr, cx, cy + (8.0 if compact else 12.0), fmt_pct(pct), 7.6 if compact else 10.2, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


# --- Categoria 2: Barras e Trilhas (Row helpers) ---

def _row_slim_line(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    cy = y + h / 2.0
    th = 2.6 if h < 18 else 3.2
    _rounded_rect(cr, x, cy - th / 2.0, w, th, th / 2.0)
    _set_track_source(cr)
    cr.fill()
    if pct is not None:
        frac = _clamp_frac(pct)
        col = quota_color(pct)
        if frac > 0:
            _rounded_rect(cr, x, cy - th / 2.0, max(2.0, w * frac), th, th / 2.0)
            cr.set_source_rgb(*col)
            cr.fill()
        px = x + max(3.0, min(w - 3.0, w * frac))
        cr.arc(px, cy, 3.8 if h < 18 else 4.6, 0, 2.0 * math.pi)
        cr.set_source_rgb(*col)
        cr.fill()
        cr.arc(px, cy, 1.5, 0, 2.0 * math.pi)
        cr.set_source_rgb(*_COLOR_CARD_BG)
        cr.fill()


def _row_pill_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bh = min(h - 2.0, 11.0 if h < 18 else 11.5)
    by = y + (h - bh) / 2.0
    _rounded_rect(cr, x, by, w, bh, bh / 2.0)
    _set_track_source(cr)
    cr.fill()
    cr.set_line_width(1.0)
    _set_track_source(cr, 1.2)
    _rounded_rect(cr, x + 0.5, by + 0.5, w - 1.0, bh - 1.0, (bh - 1.0) / 2.0)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        fw = max(bh * 0.7, (w - 3.0) * frac)
        _rounded_rect(cr, x + 1.5, by + 1.5, min(w - 3.0, fw), bh - 3.0, (bh - 3.0) / 2.0)
        cr.set_source_rgb(*quota_color(pct))
        cr.fill()


def _row_chevron_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    n = 8
    gap = 1.6
    cw = (w - gap * (n - 1)) / n
    ch = min(h - 4.0, 9.5)
    cy = y + (h - ch) / 2.0
    tip = min(3.2, cw * 0.45)
    lit = int(round(_clamp_frac(pct) * n)) if pct is not None else 0
    col = quota_color(pct)
    for i in range(n):
        ox = x + i * (cw + gap)
        cr.new_sub_path()
        cr.move_to(ox, cy)
        cr.line_to(ox + cw - tip, cy)
        cr.line_to(ox + cw, cy + ch / 2.0)
        cr.line_to(ox + cw - tip, cy + ch)
        cr.line_to(ox, cy + ch)
        cr.line_to(ox + tip, cy + ch / 2.0)
        cr.close_path()
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()


def _row_stripe_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bh = min(h - 4.0, 9.0)
    by = y + (h - bh) / 2.0
    _rounded_rect(cr, x, by, w, bh, 2.5)
    _set_track_source(cr)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        fw = max(3.0, w * frac)
        col = quota_color(pct)
        cr.save()
        _rounded_rect(cr, x, by, fw, bh, 2.5)
        cr.clip()
        cr.set_source_rgb(*col)
        cr.paint()
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.28)
        cr.set_line_width(2.0)
        sx = x - bh
        while sx < x + fw + bh:
            cr.move_to(sx, by + bh)
            cr.line_to(sx + bh, by)
            cr.stroke()
            sx += 5.5
        cr.restore()


def _row_gradient_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bh = min(h - 4.0, 8.0)
    by = y + (h - bh) / 2.0
    _rounded_rect(cr, x, by, w, bh, bh / 2.0)
    _set_track_source(cr)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        pat = cairo.LinearGradient(x, by, x + w, by)
        pat.add_color_stop_rgb(0.0, *_COLOR_CRIT)
        pat.add_color_stop_rgb(0.45, *_COLOR_WARN)
        pat.add_color_stop_rgb(1.0, *_COLOR_OK)
        _rounded_rect(cr, x, by, max(4.0, w * frac), bh, bh / 2.0)
        cr.set_source(pat)
        cr.fill()


def _row_ruler_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bh = 4.6
    by = y + (h - bh) / 2.0 - 1.5
    _rounded_rect(cr, x, by, w, bh, 2.0)
    _set_track_source(cr)
    cr.fill()
    frac = _clamp_frac(pct)
    col = quota_color(pct)
    if pct is not None and frac > 0:
        _rounded_rect(cr, x, by, max(3.0, w * frac), bh, 2.0)
        cr.set_source_rgb(*col)
        cr.fill()
    cr.set_line_width(1.0)
    for i in range(11):
        tx = x + w * (i / 10.0)
        th = 4.5 if i % 5 == 0 else 2.5
        cr.move_to(tx, by + bh + 1.0)
        cr.line_to(tx, by + bh + 1.0 + th)
        _set_track_source(cr, 1.8 if i % 5 == 0 else 1.2)
        cr.stroke()
    if pct is not None:
        mx = x + w * frac
        cr.set_line_width(1.8)
        cr.move_to(mx, by - 1.8)
        cr.line_to(mx, by + bh + 2.5)
        cr.set_source_rgb(*_COLOR_TEXT_STRONG)
        cr.stroke()


def _row_split_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bh = 3.2
    gap = 2.6
    y1 = y + (h - (bh * 2 + gap)) / 2.0
    y2 = y1 + bh + gap
    for yy in (y1, y2):
        _rounded_rect(cr, x, yy, w, bh, 1.6)
        _set_track_source(cr)
        cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        col = quota_color(pct)
        fw = max(3.0, w * frac)
        _rounded_rect(cr, x, y1, fw, bh, 1.6)
        cr.set_source_rgb(*col)
        cr.fill()
        _rounded_rect(cr, x + (w - fw), y2, fw, bh, 1.6)
        cr.set_source_rgba(*col, 0.72)
        cr.fill()


# --- Categoria 3: Colunas e Ondas ---

def _draw_eq_stack(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    segs = 8
    lit = int(round(_clamp_frac(pct) * segs)) if pct is not None else 0
    col = quota_color(pct)
    if compact:
        bw, top, bot, gap = 14.0, 12.0, 32.0, 1.0
        _draw_centered_text(cr, cx, 5.5, fmt_pct(pct), 7.6, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    else:
        bw, top, bot, gap = 22.0, 15.0, 50.0, 1.6
        _draw_centered_text(cr, cx, 8.0, fmt_pct(pct), 10.2, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    sh = ((bot - top) - gap * (segs - 1)) / segs
    for i in range(segs):
        yy = bot - (i + 1) * sh - i * gap
        _rounded_rect(cr, cx - bw / 2.0, yy, bw, sh, 1.0)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _draw_eq_mirror(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    cy = 21.5 if compact else 32.5
    heights = (0.45, 0.78, 1.0, 0.78, 0.45)
    bw = 3.2 if compact else 5.0
    gap = 2.0 if compact else 3.0
    max_h = 16.0 if compact else 28.0
    tot_w = len(heights) * bw + (len(heights) - 1) * gap
    sx = cx - tot_w / 2.0
    frac = _clamp_frac(pct)
    col = quota_color(pct)
    lit = int(round(frac * 5)) if pct is not None else 0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    for i, hf in enumerate(heights):
        bh = max_h * hf
        xx = sx + i * (bw + gap)
        _rounded_rect(cr, xx, cy - bh / 2.0, bw, bh, bw / 2.0)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _draw_capsule_vert(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    tube_w, top, bulb_r, bulb_cy = (6.0, 12.0, 5.2, 27.5) if compact else (9.0, 16.0, 8.0, 42.5)
    tube_h = bulb_cy - top
    _rounded_rect(cr, cx - tube_w / 2.0, top, tube_w, tube_h, tube_w / 2.0)
    _set_track_source(cr)
    cr.fill()
    cr.new_sub_path()
    cr.arc(cx, bulb_cy, bulb_r, 0, 2.0 * math.pi)
    _set_track_source(cr)
    cr.fill()
    col = quota_color(pct)
    if pct is not None:
        cr.new_sub_path()
        cr.arc(cx, bulb_cy, bulb_r - 1.2, 0, 2.0 * math.pi)
        cr.set_source_rgb(*col)
        cr.fill()
        frac = _clamp_frac(pct)
        if frac > 0:
            fh = max(3.0, (tube_h - 3.0) * frac)
            _rounded_rect(cr, cx - (tube_w - 2.2) / 2.0, bulb_cy - fh, tube_w - 2.2, fh, (tube_w - 2.2) / 2.0)
            cr.set_source_rgb(*col)
            cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _draw_waterfall_cols(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    n = 6
    bw = 3.6 if compact else 5.4
    gap = 1.6 if compact else 2.2
    bot = 31.5 if compact else 49.0
    max_h = 18.0 if compact else 32.0
    sx = cx - (n * bw + (n - 1) * gap) / 2.0
    lit = int(round(_clamp_frac(pct) * n)) if pct is not None else 0
    col = quota_color(pct)
    for i in range(n):
        bh = max_h * (0.28 + 0.72 * (i / (n - 1)))
        _rounded_rect(cr, sx + i * (bw + gap), bot - bh, bw, bh, 1.2)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _draw_signal_bars(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    n = 5
    bw = 4.2 if compact else 6.6
    gap = 2.0 if compact else 2.8
    bot = 31.5 if compact else 49.0
    max_h = 18.0 if compact else 31.0
    sx = cx - (n * bw + (n - 1) * gap) / 2.0
    lit = int(math.ceil(_clamp_frac(pct) * n)) if (pct is not None and pct > 0) else 0
    col = quota_color(pct)
    for i in range(n):
        bh = max_h * ((i + 1) / n)
        _rounded_rect(cr, sx + i * (bw + gap), bot - bh, bw, bh, 1.5)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _draw_cylinder_3d(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    cw, top, bot, ry = (18.0, 14.0, 29.0, 3.0) if compact else (28.0, 19.0, 46.0, 4.4)
    ch = bot - top
    x0 = cx - cw / 2.0

    def _ellipse(cy_: float) -> None:
        cr.save()
        cr.translate(cx, cy_)
        cr.scale(cw / 2.0, ry)
        cr.new_sub_path()
        cr.arc(0, 0, 1.0, 0, 2.0 * math.pi)
        cr.restore()

    cr.rectangle(x0, top, cw, ch)
    _set_track_source(cr, 0.85)
    cr.fill()
    _ellipse(bot)
    _set_track_source(cr, 1.0)
    cr.fill()
    _ellipse(top)
    _set_track_source(cr, 1.2)
    cr.fill()

    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        col = quota_color(pct)
        fh = max(2.0, ch * frac)
        fy = bot - fh
        cr.rectangle(x0, fy, cw, fh)
        cr.set_source_rgb(*col)
        cr.fill()
        _ellipse(bot)
        cr.set_source_rgb(*col)
        cr.fill()
        _ellipse(fy)
        cr.set_source_rgb(min(1.0, col[0] + 0.18), min(1.0, col[1] + 0.18), min(1.0, col[2] + 0.18))
        cr.fill()
        # Brilho vertical
        cr.rectangle(x0 + cw * 0.22, fy, cw * 0.14, fh)
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.22)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _draw_wave_bars(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    n = 7
    bw = 2.8 if compact else 4.2
    gap = 1.6 if compact else 2.2
    bot = 31.5 if compact else 49.0
    max_h = 18.0 if compact else 31.0
    sx = cx - (n * bw + (n - 1) * gap) / 2.0
    lit = int(round(_clamp_frac(pct) * n)) if pct is not None else 0
    col = quota_color(pct)
    for i in range(n):
        bh = max_h * (0.35 + 0.65 * abs(math.sin((i + 0.6) * math.pi / n)))
        _rounded_rect(cr, sx + i * (bw + gap), bot - bh, bw, bh, bw / 2.0)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


# --- Categoria 4: Hardware e Tech ---

def _row_battery_h(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    nub_w = 2.6
    bw = w - nub_w - 1.0
    bh = min(h - 3.0, 10.5)
    by = y + (h - bh) / 2.0
    cr.set_line_width(1.2)
    _rounded_rect(cr, x + 0.6, by, bw - 0.6, bh, 2.0)
    _set_track_source(cr, 2.0)
    cr.stroke()
    _rounded_rect(cr, x + bw + 0.8, by + bh * 0.25, nub_w, bh * 0.5, 1.0)
    _set_track_source(cr, 2.0)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        inner_w = max(2.5, (bw - 4.0) * frac)
        _rounded_rect(cr, x + 2.2, by + 1.8, inner_w, bh - 3.6, 1.0)
        cr.set_source_rgb(*quota_color(pct))
        cr.fill()


def _draw_battery_v(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    bw, top, bot, nub_h = (13.0, 13.5, 31.5, 2.2) if compact else (20.0, 19.0, 49.0, 3.2)
    bx = cx - bw / 2.0
    _rounded_rect(cr, cx - bw * 0.25, top - nub_h, bw * 0.5, nub_h, 0.8)
    _set_track_source(cr, 2.0)
    cr.fill()
    cr.set_line_width(1.3)
    _rounded_rect(cr, bx, top, bw, bot - top, 2.2)
    _set_track_source(cr, 2.0)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        ih = max(2.5, (bot - top - 4.0) * frac)
        _rounded_rect(cr, bx + 2.0, bot - 2.0 - ih, bw - 4.0, ih, 1.2)
        cr.set_source_rgb(*quota_color(pct))
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _row_dot_matrix(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    cols, rows = 5, 2
    dx = w / cols
    dy = min(h - 2.0, 10.0) / rows
    r = min(dx * 0.28, dy * 0.42, 2.6)
    y0 = y + (h - dy * rows) / 2.0 + dy / 2.0
    lit = int(round(_clamp_frac(pct) * cols)) if pct is not None else 0
    col = quota_color(pct)
    for c in range(cols):
        for rr in range(rows):
            cr.arc(x + dx * (c + 0.5), y0 + dy * rr, r, 0, 2.0 * math.pi)
            cr.set_source_rgb(*col) if (pct is not None and c < lit) else _set_track_source(cr)
            cr.fill()


def _row_pixel_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    segs, gap = 10, 1.5
    sw = (w - gap * (segs - 1)) / segs
    sh = min(h - 4.0, 8.5)
    sy = y + (h - sh) / 2.0
    lit = int(round(_clamp_frac(pct) * segs)) if pct is not None else 0
    col = quota_color(pct)
    for i in range(segs):
        cr.rectangle(x + i * (sw + gap), sy, sw, sh)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()


def _draw_vu_meter(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    box_w, box_h, by = (36.0, 20.0, 10.0) if compact else (54.0, 32.0, 12.0)
    bx = cx - box_w / 2.0
    _rounded_rect(cr, bx, by, box_w, box_h, 3.0)
    _set_track_source(cr, 0.75)
    cr.fill()
    cr.set_line_width(1.0)
    _rounded_rect(cr, bx, by, box_w, box_h, 3.0)
    _set_track_source(cr, 1.5)
    cr.stroke()
    r = box_h * 0.68
    pcx, pcy = cx, by + box_h - 3.0
    cr.set_line_width(2.2 if compact else 3.2)
    cr.new_sub_path()
    cr.arc(pcx, pcy, r, math.radians(200), math.radians(240))
    cr.set_source_rgb(*_COLOR_CRIT)
    cr.stroke()
    cr.new_sub_path()
    cr.arc(pcx, pcy, r, math.radians(242), math.radians(278))
    cr.set_source_rgb(*_COLOR_WARN)
    cr.stroke()
    cr.new_sub_path()
    cr.arc(pcx, pcy, r, math.radians(280), math.radians(340))
    cr.set_source_rgb(*_COLOR_OK)
    cr.stroke()
    if pct is not None:
        ang = math.radians(200 + 140 * _clamp_frac(pct))
        cr.set_line_width(1.3 if compact else 1.8)
        cr.move_to(pcx, pcy)
        cr.line_to(pcx + (r + 1.0) * math.cos(ang), pcy + (r + 1.0) * math.sin(ang))
        cr.set_source_rgb(*_COLOR_TEXT_STRONG)
        cr.stroke()
    _draw_centered_text(cr, cx, by - (4.5 if compact else 6.0), fmt_pct(pct), 7.4 if compact else 9.8, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _row_hex_cells(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    n = 5
    step = w / n
    r = min(step * 0.42, (h - 2.0) * 0.52, 5.2)
    cy = y + h / 2.0
    lit = int(round(_clamp_frac(pct) * n)) if pct is not None else 0
    col = quota_color(pct)
    for i in range(n):
        _hexagon_path(cr, x + step * (i + 0.5), cy, r)
        cr.set_source_rgb(*col) if (pct is not None and i < lit) else _set_track_source(cr)
        cr.fill()


def _draw_radar_sweep(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    pr = r + (1.2 if compact else 2.0)
    cr.set_line_width(0.9)
    for f in (0.42, 0.72, 1.0):
        cr.new_sub_path()
        cr.arc(cx, cy, pr * f, 0, 2.0 * math.pi)
        _set_track_source(cr, 1.2)
        cr.stroke()
    frac = _clamp_frac(pct)
    col = quota_color(pct)
    if pct is not None and frac > 0:
        cr.new_sub_path()
        cr.move_to(cx, cy)
        cr.arc(cx, cy, pr, -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
        cr.close_path()
        cr.set_source_rgba(*col, 0.36)
        cr.fill()
        ang = -math.pi / 2.0 + 2.0 * math.pi * frac
        cr.set_line_width(1.6 if compact else 2.2)
        cr.move_to(cx, cy)
        cr.line_to(cx + pr * math.cos(ang), cy + pr * math.sin(ang))
        cr.set_source_rgb(*col)
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.3, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_chip_die(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    cy = 18.0 if compact else 27.0
    sz = 22.0 if compact else 34.0
    pin = 2.8 if compact else 4.2
    x0, y0 = cx - sz / 2.0, cy - sz / 2.0
    cr.set_line_width(1.2)
    for i in range(3):
        off = sz * (i + 1) / 4.0
        for (px0, py0, px1, py1) in (
            (x0 + off, y0 - pin, x0 + off, y0),
            (x0 + off, y0 + sz, x0 + off, y0 + sz + pin),
            (x0 - pin, y0 + off, x0, y0 + off),
            (x0 + sz, y0 + off, x0 + sz + pin, y0 + off),
        ):
            cr.move_to(px0, py0)
            cr.line_to(px1, py1)
    _set_track_source(cr, 1.9)
    cr.stroke()
    _rounded_rect(cr, x0, y0, sz, sz, 3.0)
    _set_track_source(cr, 0.9)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        cr.save()
        _rounded_rect(cr, x0 + 1.5, y0 + 1.5, sz - 3.0, sz - 3.0, 2.0)
        cr.clip()
        fh = (sz - 3.0) * frac
        cr.rectangle(x0 + 1.5, y0 + sz - 1.5 - fh, sz - 3.0, fh)
        cr.set_source_rgba(*quota_color(pct), 0.78)
        cr.fill()
        cr.restore()
    _rounded_rect(cr, x0, y0, sz, sz, 3.0)
    cr.set_source_rgba(*_COLOR_TEXT_SEC, 0.55)
    cr.set_line_width(1.0)
    cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), 7.2 if compact else 9.8, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


# --- Categoria 5: Geometricos e Criativos ---

def _draw_liquid_orb(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    pr = r + (1.4 if compact else 2.2)
    cr.new_sub_path()
    cr.arc(cx, cy, pr, 0, 2.0 * math.pi)
    _set_track_source(cr, 0.85)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        col = quota_color(pct)
        cr.save()
        cr.new_sub_path()
        cr.arc(cx, cy, pr - 1.0, 0, 2.0 * math.pi)
        cr.clip()
        level_y = cy + pr - (2.0 * pr) * frac
        cr.new_sub_path()
        cr.move_to(cx - pr - 2.0, cy + pr + 2.0)
        cr.line_to(cx - pr - 2.0, level_y)
        cr.curve_to(cx - pr * 0.35, level_y - 2.4, cx + pr * 0.35, level_y + 2.4, cx + pr + 2.0, level_y)
        cr.line_to(cx + pr + 2.0, cy + pr + 2.0)
        cr.close_path()
        cr.set_source_rgba(*col, 0.86)
        cr.fill()
        cr.restore()
    cr.new_sub_path()
    cr.arc(cx, cy, pr, 0, 2.0 * math.pi)
    cr.set_line_width(1.3)
    cr.set_source_rgb(*quota_color(pct)) if pct is not None else _set_track_source(cr, 1.5)
    cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.2, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_clipped_shape_fill(
    cr: cairo.Context,
    w: float,
    h: float,
    pct: Optional[float],
    label: str,
    rst: str,
    compact: bool,
    path_fn: Callable[[cairo.Context, float, float, float], None],
    cy_offset: float = 0.0,
) -> None:
    cx = w / 2.0
    cy = (18.0 if compact else 27.5) + cy_offset
    r = 14.5 if compact else 22.0
    path_fn(cr, cx, cy, r)
    _set_track_source(cr, 0.9)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        cr.save()
        path_fn(cr, cx, cy, r)
        cr.clip()
        fh = (2.0 * r) * frac
        cr.rectangle(cx - r - 2.0, cy + r - fh, 2.0 * r + 4.0, fh + 2.0)
        cr.set_source_rgba(*quota_color(pct), 0.85)
        cr.fill()
        cr.restore()
    path_fn(cr, cx, cy, r)
    cr.set_line_width(1.2)
    cr.set_source_rgb(*quota_color(pct)) if pct is not None else _set_track_source(cr, 1.5)
    cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), 7.2 if compact else 9.6, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_diamond_fill(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    _draw_clipped_shape_fill(cr, w, h, pct, label, rst, compact, lambda c, cx, cy, r: _diamond_path(c, cx, cy, r, r))


def _draw_shield_fill(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    _draw_clipped_shape_fill(cr, w, h, pct, label, rst, compact, lambda c, cx, cy, r: _shield_path(c, cx, cy - r * 0.92, r * 1.72, r * 1.88))


def _draw_triangle_fill(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    def _tri(c: cairo.Context, cx: float, cy: float, r: float) -> None:
        c.new_sub_path()
        c.move_to(cx, cy - r * 0.95)
        c.line_to(cx + r * 1.05, cy + r * 0.85)
        c.line_to(cx - r * 1.05, cy + r * 0.85)
        c.close_path()

    cx = w / 2.0
    cy = 18.0 if compact else 27.5
    r = 14.5 if compact else 22.0
    _tri(cr, cx, cy, r)
    _set_track_source(cr, 0.9)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        cr.save()
        _tri(cr, cx, cy, r)
        cr.clip()
        fh = (1.8 * r) * frac
        cr.rectangle(cx - r * 1.15, cy + r * 0.85 - fh, r * 2.3, fh + 2.0)
        cr.set_source_rgba(*quota_color(pct), 0.85)
        cr.fill()
        cr.restore()
    _tri(cr, cx, cy, r)
    cr.set_line_width(1.2)
    cr.set_source_rgb(*quota_color(pct)) if pct is not None else _set_track_source(cr, 1.5)
    cr.stroke()
    _draw_centered_text(cr, cx, cy + (4.2 if compact else 6.0), fmt_pct(pct), 6.8 if compact else 9.0, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_hourglass_fill(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    top, bot = (12.0, 31.5) if compact else (17.0, 49.0)
    hw = 9.0 if compact else 14.5
    mid_y = (top + bot) / 2.0
    _draw_centered_text(cr, cx, 5.5 if compact else 8.0, fmt_pct(pct), 7.6 if compact else 10.0, _COLOR_TEXT_MAIN if pct is not None else _COLOR_TEXT_MUTED, bold=True)

    def _hg_path() -> None:
        cr.new_sub_path()
        cr.move_to(cx - hw, top)
        cr.line_to(cx + hw, top)
        cr.line_to(cx + 1.8, mid_y)
        cr.line_to(cx + hw, bot)
        cr.line_to(cx - hw, bot)
        cr.line_to(cx - 1.8, mid_y)
        cr.close_path()

    _hg_path()
    _set_track_source(cr, 0.85)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        col = quota_color(pct)
        cr.save()
        _hg_path()
        cr.clip()
        top_h = (mid_y - top) * frac
        cr.rectangle(cx - hw, mid_y - top_h, hw * 2.0, top_h)
        cr.set_source_rgb(*col)
        cr.fill()
        # Areia depositada em cone na base
        pile_h = (bot - mid_y) * (0.2 + 0.72 * (1.0 - frac))
        cr.new_sub_path()
        cr.move_to(cx - hw, bot)
        cr.line_to(cx, bot - pile_h)
        cr.line_to(cx + hw, bot)
        cr.close_path()
        cr.set_source_rgba(*col, 0.58)
        cr.fill()
        cr.restore()
    _hg_path()
    cr.set_line_width(1.2)
    cr.set_source_rgb(*quota_color(pct)) if pct is not None else _set_track_source(cr, 1.8)
    cr.stroke()
    _side_footer(cr, cx, label, rst, compact)


def _draw_hex_gauge(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    pr = r + (1.4 if compact else 2.2)
    pts = [(cx + pr * math.cos(-math.pi / 2.0 + i * math.pi / 3.0), cy + pr * math.sin(-math.pi / 2.0 + i * math.pi / 3.0)) for i in range(6)]
    pts.append(pts[0])
    cr.set_line_width(2.8 if compact else 4.2)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(*pts[0])
    for pt in pts[1:]:
        cr.line_to(*pt)
    _set_track_source(cr)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        _polyline_partial(cr, pts, frac)
        cr.set_source_rgb(*quota_color(pct))
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.3, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_square_gauge(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    pr = r + (0.6 if compact else 1.2)
    pts = [(cx, cy - pr), (cx + pr, cy - pr), (cx + pr, cy + pr), (cx - pr, cy + pr), (cx - pr, cy - pr), (cx, cy - pr)]
    cr.set_line_width(2.8 if compact else 4.2)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    _rounded_rect(cr, cx - pr, cy - pr, pr * 2.0, pr * 2.0, 5.0 if compact else 7.0)
    _set_track_source(cr)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        _polyline_partial(cr, pts, frac)
        cr.set_source_rgb(*quota_color(pct))
        cr.stroke()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.3, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _row_star_5(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    n = 5
    step = w / n
    out_r = min(step * 0.45, (h - 2.0) * 0.56, 5.5)
    in_r = out_r * 0.45
    cy = y + h / 2.0
    col = quota_color(pct)
    fill_total = _clamp_frac(pct) * n if pct is not None else 0.0
    for i in range(n):
        scx = x + step * (i + 0.5)
        _star_path(cr, scx, cy, out_r, in_r)
        _set_track_source(cr)
        cr.fill()
        part = max(0.0, min(1.0, fill_total - i))
        if part > 0:
            cr.save()
            cr.rectangle(scx - out_r - 1.0, cy - out_r - 1.0, (2.0 * out_r + 2.0) * part, 2.0 * out_r + 2.0)
            cr.clip()
            _star_path(cr, scx, cy, out_r, in_r)
            cr.set_source_rgb(*col)
            cr.fill()
            cr.restore()


# --- Categoria 6: Minimalistas e Dados ---

def _draw_numeric_badge(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    bw, bh, by = (36.0, 22.0, 7.0) if compact else (54.0, 32.0, 12.0)
    col = quota_color(pct)
    _rounded_rect(cr, cx - bw / 2.0, by, bw, bh, 6.0 if compact else 8.0)
    if pct is not None:
        cr.set_source_rgb(*col)
        fg = _contrast_fg(col)
    else:
        _set_track_source(cr)
        fg = _COLOR_TEXT_MUTED
    cr.fill()
    _draw_centered_text(cr, cx, by + bh / 2.0, fmt_pct(pct), 9.6 if compact else 13.0, fg, bold=True)
    _side_footer(cr, cx, label, rst, compact)


def _draw_numeric_mono(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx = w / 2.0
    col = quota_color(pct)
    _draw_centered_text(cr, cx, 16.0 if compact else 24.0, fmt_pct(pct), 11.5 if compact else 15.5, col if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    uw, uy, uh = (30.0, 27.0, 2.6) if compact else (46.0, 39.0, 3.6)
    _rounded_rect(cr, cx - uw / 2.0, uy, uw, uh, uh / 2.0)
    _set_track_source(cr)
    cr.fill()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        _rounded_rect(cr, cx - uw / 2.0, uy, max(3.0, uw * frac), uh, uh / 2.0)
        cr.set_source_rgb(*col)
        cr.fill()
    _side_footer(cr, cx, label, rst, compact)


def _row_dots_row(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    n = 5
    step = w / n
    r = min(step * 0.34, (h - 3.0) * 0.45, 4.4)
    cy = y + h / 2.0
    col = quota_color(pct)
    fill_total = _clamp_frac(pct) * n if pct is not None else 0.0
    for i in range(n):
        dcx = x + step * (i + 0.5)
        cr.arc(dcx, cy, r, 0, 2.0 * math.pi)
        part = max(0.0, min(1.0, fill_total - i))
        if part >= 0.85:
            cr.set_source_rgb(*col)
            cr.fill()
        elif part >= 0.3:
            _set_track_source(cr)
            cr.fill()
            cr.arc(dcx, cy, r * 0.62, 0, 2.0 * math.pi)
            cr.set_source_rgb(*col)
            cr.fill()
        else:
            _set_track_source(cr)
            cr.fill()


def _row_spark_area(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bot = y + h - 2.0
    top = y + 2.0
    cr.set_line_width(1.0)
    cr.move_to(x, bot)
    cr.line_to(x + w, bot)
    _set_track_source(cr, 1.5)
    cr.stroke()
    frac = _clamp_frac(pct)
    if pct is not None and frac > 0:
        col = quota_color(pct)
        ah = (bot - top) * frac
        pts = [
            (x, bot - ah * 0.55),
            (x + w * 0.25, bot - ah * 0.78),
            (x + w * 0.5, bot - ah * 0.62),
            (x + w * 0.75, bot - ah * 0.92),
            (x + w, bot - ah),
        ]
        cr.new_sub_path()
        cr.move_to(x, bot)
        for px, py in pts:
            cr.line_to(px, py)
        cr.line_to(x + w, bot)
        cr.close_path()
        cr.set_source_rgba(*col, 0.28)
        cr.fill()
        cr.set_line_width(1.5)
        cr.move_to(*pts[0])
        for px, py in pts[1:]:
            cr.line_to(px, py)
        cr.set_source_rgb(*col)
        cr.stroke()


def _row_bracket_bar(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    bh = min(h - 4.0, 9.5)
    by = y + (h - bh) / 2.0
    col = quota_color(pct) if pct is not None else _COLOR_TEXT_MUTED
    # Colchetes vetoriais (evita glyphs ausentes em fontes mono)
    bw_br = 3.0
    cr.set_line_width(1.4)
    cr.set_source_rgba(*_COLOR_TEXT_SEC, 0.85)
    cr.new_sub_path()
    cr.move_to(x + bw_br, by - 0.5)
    cr.line_to(x + 0.7, by - 0.5)
    cr.line_to(x + 0.7, by + bh + 0.5)
    cr.line_to(x + bw_br, by + bh + 0.5)
    cr.move_to(x + w - bw_br, by - 0.5)
    cr.line_to(x + w - 0.7, by - 0.5)
    cr.line_to(x + w - 0.7, by + bh + 0.5)
    cr.line_to(x + w - bw_br, by + bh + 0.5)
    cr.stroke()
    blocks = 8
    inner_x = x + 4.5
    inner_w = max(16.0, w - 9.0)
    gap = 1.6
    seg_w = (inner_w - gap * (blocks - 1)) / blocks
    lit = int(round(_clamp_frac(pct) * blocks)) if pct is not None else 0
    for i in range(blocks):
        bx = inner_x + i * (seg_w + gap)
        if pct is not None and i < lit:
            cr.rectangle(bx, by + 1.0, seg_w, bh - 2.0)
            cr.set_source_rgb(*col)
            cr.fill()
        else:
            cr.arc(bx + seg_w / 2.0, by + bh / 2.0, 1.1, 0, 2.0 * math.pi)
            _set_track_source(cr, 1.8)
            cr.fill()


def _row_progress_pin(cr: cairo.Context, x: float, y: float, w: float, h: float, pct: Optional[float]) -> None:
    by = y + h * 0.68
    _rounded_rect(cr, x, by - 1.5, w, 3.0, 1.5)
    _set_track_source(cr)
    cr.fill()
    if pct is not None:
        frac = _clamp_frac(pct)
        col = quota_color(pct)
        if frac > 0:
            _rounded_rect(cr, x, by - 1.5, max(2.0, w * frac), 3.0, 1.5)
            cr.set_source_rgb(*col)
            cr.fill()
        px = x + max(3.5, min(w - 3.5, w * frac))
        cr.new_sub_path()
        cr.move_to(px, by - 2.0)
        cr.line_to(px - 3.5, by - 7.5)
        cr.line_to(px + 3.5, by - 7.5)
        cr.close_path()
        cr.set_source_rgb(*col)
        cr.fill()


def _draw_rings_nested(cr: cairo.Context, w: float, h: float, pct: Optional[float], label: str, rst: str, compact: bool) -> None:
    cx, cy, r, vf, _, _ = _side_metrics(w, h, compact)
    cr.set_line_width(1.6 if compact else 2.2)
    cr.new_sub_path()
    cr.arc(cx, cy, r, 0, 2.0 * math.pi)
    _set_track_source(cr, 0.9)
    cr.stroke()
    cr.new_sub_path()
    cr.arc(cx, cy, r - 3.6 if compact else r - 5.2, 0, 2.0 * math.pi)
    _set_track_source(cr, 0.5)
    cr.stroke()
    frac = _clamp_frac(pct)
    col = quota_color(pct)
    if pct is not None and frac > 0:
        ang = -math.pi / 2.0 + 2.0 * math.pi * frac
        cr.set_line_width(2.2 if compact else 3.2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.new_sub_path()
        cr.arc(cx, cy, r, -math.pi / 2.0, ang)
        cr.set_source_rgb(*col)
        cr.stroke()
        cr.new_sub_path()
        cr.arc(cx + r * math.cos(ang), cy + r * math.sin(ang), 2.8 if compact else 3.8, 0, 2.0 * math.pi)
        cr.set_source_rgb(*_COLOR_TEXT_STRONG)
        cr.fill()
        cr.new_sub_path()
        cr.arc(cx + r * math.cos(ang), cy + r * math.sin(ang), 1.6 if compact else 2.2, 0, 2.0 * math.pi)
        cr.set_source_rgb(*col)
        cr.fill()
    _draw_centered_text(cr, cx, cy, fmt_pct(pct), vf - 0.3, _COLOR_TEXT_STRONG if pct is not None else _COLOR_TEXT_MUTED, bold=True)
    _side_footer(cr, cx, label, rst, compact)


_SIDE_RENDERERS: Dict[str, _SideDrawFn] = {
    "arc_270": _draw_arc_270,
    "ring_dashed": _draw_ring_dashed,
    "ring_thick": _draw_ring_thick,
    "ring_double": _draw_ring_double,
    "ring_ticks": _draw_ring_ticks,
    "pie_fill": _draw_pie_fill,
    "compass_arc": _draw_compass_arc,
    "eq_stack": _draw_eq_stack,
    "eq_mirror": _draw_eq_mirror,
    "capsule_vert": _draw_capsule_vert,
    "waterfall_cols": _draw_waterfall_cols,
    "signal_bars": _draw_signal_bars,
    "cylinder_3d": _draw_cylinder_3d,
    "wave_bars": _draw_wave_bars,
    "battery_v": _draw_battery_v,
    "vu_meter": _draw_vu_meter,
    "radar_sweep": _draw_radar_sweep,
    "chip_die": _draw_chip_die,
    "liquid_orb": _draw_liquid_orb,
    "diamond_fill": _draw_diamond_fill,
    "shield_fill": _draw_shield_fill,
    "hex_gauge": _draw_hex_gauge,
    "square_gauge": _draw_square_gauge,
    "triangle_fill": _draw_triangle_fill,
    "hourglass_fill": _draw_hourglass_fill,
    "numeric_badge": _draw_numeric_badge,
    "numeric_mono": _draw_numeric_mono,
    "rings_nested": _draw_rings_nested,
}

_ROW_RENDERERS: Dict[str, _RowDrawFn] = {
    "slim_line": _row_slim_line,
    "pill_bar": _row_pill_bar,
    "chevron_bar": _row_chevron_bar,
    "stripe_bar": _row_stripe_bar,
    "gradient_bar": _row_gradient_bar,
    "ruler_bar": _row_ruler_bar,
    "split_bar": _row_split_bar,
    "battery_h": _row_battery_h,
    "dot_matrix": _row_dot_matrix,
    "pixel_bar": _row_pixel_bar,
    "hex_cells": _row_hex_cells,
    "star_5": _row_star_5,
    "dots_row": _row_dots_row,
    "spark_area": _row_spark_area,
    "bracket_bar": _row_bracket_bar,
    "progress_pin": _row_progress_pin,
}


def _register_waves() -> None:
    import sys
    from . import charts_w1, charts_w2, charts_w3

    mod = sys.modules[__name__]
    for wave_mod in (charts_w1, charts_w2, charts_w3):
        s_map, r_map = wave_mod._make_renderers(mod)
        _SIDE_RENDERERS.update(s_map)
        _ROW_RENDERERS.update(r_map)


_register_waves()


def is_stacked_style(style: str) -> bool:
    return style in constants.STACK_CHART_STYLES


def build_group_widget(
    style: str,
    metrics: List[Tuple[str, Optional[float], str, str]],
    *,
    compact: bool = True,
) -> Gtk.Widget:
    """Constroi o bloco visual de um grupo no estilo escolhido (50 estilos).

    Cada item em metrics e (short_label, pct, reset_short, tooltip).
    """
    if style in ("horizontal", "segmented"):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2 if compact else 4)
        cls = HorizontalBarRowWidget if style == "horizontal" else SegmentedBarRowWidget
        for label, pct, rst, tip in metrics:
            box.pack_start(cls(pct, label, reset_short=rst, compact=compact, tooltip=tip), False, False, 0)
        return box

    if style in _ROW_RENDERERS:
        draw_fn = _ROW_RENDERERS[style]
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2 if compact else 4)
        for label, pct, rst, tip in metrics:
            box.pack_start(CustomRowBarWidget(draw_fn, pct, label, reset_short=rst, compact=compact, tooltip=tip), False, False, 0)
        return box

    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4 if compact else 8)
    box.set_valign(Gtk.Align.CENTER)
    for label, pct, rst, tip in metrics:
        if style == "gauge":
            w: Gtk.Widget = SemiGaugeWidget(pct, label, reset_short=rst, compact=compact, tooltip=tip)
        elif style == "vertical":
            w = VerticalBarWidget(pct, label, reset_short=rst, compact=compact, tooltip=tip)
        elif style == "table":
            w = TableCellBarWidget(pct, width=40 if compact else 54, tooltip=tip)
        elif style in _SIDE_RENDERERS:
            w = CustomSideGaugeWidget(_SIDE_RENDERERS[style], pct, label, reset_short=rst, compact=compact, tooltip=tip)
        else:
            w = CircularGaugeWidget(pct, label, reset_short=rst, compact=compact, tooltip=tip)
        box.pack_start(w, False, False, 0)
    return box


def build_style_preview_widget(style: str) -> Gtk.Widget:
    """Mini-preview Cairo ao vivo (76% verde e 34% ambar) para o seletor de Configuracoes."""
    sample = [
        ("5h", 76.0, "2h14", "Preview janela 5 horas: 76%"),
        ("Sem", 34.0, "3d05", "Preview janela semanal: 34%"),
    ]
    wrap = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    wrap.set_halign(Gtk.Align.CENTER)
    wrap.set_valign(Gtk.Align.CENTER)
    wrap.set_size_request(116, 48)
    wrap.pack_start(build_group_widget(style, sample, compact=True), False, False, 0)
    return wrap
