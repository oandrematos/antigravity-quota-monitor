"""Renderizadores Cairo leves e precisos para os 6 estilos de medidores de DESIGN_V2.md."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

# Tokens de cor dinamicos (atualizados ao vivo pelo ThemeManager).
_COLOR_TRACK: Tuple[float, float, float, float] = (0.580, 0.639, 0.722, 0.20)
_COLOR_TEXT_MAIN = (0.945, 0.961, 0.976)    # #f1f5f9
_COLOR_TEXT_STRONG = (0.973, 0.980, 0.988)  # #f8fafc
_COLOR_TEXT_SEC = (0.580, 0.639, 0.722)     # #94a3b8
_COLOR_TEXT_MUTED = (0.518, 0.588, 0.678)   # #8496ad
_COLOR_OK = (0.063, 0.725, 0.506)           # #10b981
_COLOR_WARN = (0.961, 0.620, 0.043)         # #f59e0b
_COLOR_CRIT = (0.957, 0.247, 0.369)         # #f43f5e
_COLOR_EMPTY_BG = (0.118, 0.161, 0.231)     # #1e293b


def _hex_rgb(val: str) -> Tuple[float, float, float]:
    h = val.strip().lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def set_active_palette(palette: Dict[str, str], variant: str) -> None:
    """Atualiza cores dos graficos Cairo quando o usuario troca tema ou claro/escuro."""
    global _COLOR_TRACK, _COLOR_TEXT_MAIN, _COLOR_TEXT_STRONG, _COLOR_TEXT_SEC, _COLOR_TEXT_MUTED
    global _COLOR_OK, _COLOR_WARN, _COLOR_CRIT, _COLOR_EMPTY_BG
    _COLOR_TRACK = (0.059, 0.090, 0.165, 0.14) if variant == "light" else (0.580, 0.639, 0.722, 0.20)
    _COLOR_TEXT_MAIN = _hex_rgb(palette["fg"])
    _COLOR_TEXT_STRONG = _hex_rgb(palette["fg"])
    _COLOR_TEXT_SEC = _hex_rgb(palette["fg_sec"])
    _COLOR_TEXT_MUTED = _hex_rgb(palette["fg_muted"])
    _COLOR_OK = _hex_rgb(palette["ok"])
    _COLOR_WARN = _hex_rgb(palette["warn"])
    _COLOR_CRIT = _hex_rgb(palette["crit"])
    _COLOR_EMPTY_BG = _hex_rgb(palette["bg_control"])


def _set_track_source(cr: cairo.Context) -> None:
    cr.set_source_rgba(*_COLOR_TRACK)


def quota_color(pct: Optional[float]) -> Tuple[float, float, float]:
    if pct is None:
        return _COLOR_EMPTY_BG
    if pct >= 50.0:
        return _COLOR_OK
    if pct >= 20.0:
        return _COLOR_WARN
    return _COLOR_CRIT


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


class CircularGaugeWidget(Gtk.DrawingArea):
    """Anel circular (donut) conforme especificacao DESIGN_V2.md."""

    def __init__(
        self,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self.pct = pct
        self.label = label
        self.reset_short = reset_short
        self.compact = compact
        if compact:
            self.set_size_request(40, 44)
        else:
            self.set_size_request(62, 74)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cx = alloc.width / 2.0
        if self.compact:
            cy, radius, lw = 17.0, 13.0, 3.2
            val_size, lbl_y, lbl_size = 9.0, 38.0, 8.5
            show_sym = False
        else:
            cy, radius, lw = 28.0, 22.0, 4.5
            val_size, lbl_y, lbl_size = 11.5, 59.0, 10.0
            show_sym = True

        cr.set_antialias(cairo.ANTIALIAS_BEST)
        cr.set_line_width(lw)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)

        cr.arc(cx, cy, radius, 0, 2.0 * math.pi)
        _set_track_source(cr)
        cr.stroke()

        if self.pct is not None:
            frac = max(0.0, min(1.0, self.pct / 100.0))
            if frac > 0.0:
                cr.arc(cx, cy, radius, -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.stroke()

        _draw_centered_text(
            cr,
            cx,
            cy,
            fmt_pct(self.pct, include_symbol=True),
            val_size if not self.compact else 7.6,
            _COLOR_TEXT_STRONG if self.pct is not None else _COLOR_TEXT_MUTED,
            bold=True,
        )
        _draw_centered_text(cr, cx, lbl_y, self.label, lbl_size, _COLOR_TEXT_SEC)
        if not self.compact and self.reset_short:
            _draw_centered_text(cr, cx, 70.0, self.reset_short, 9.0, _COLOR_TEXT_MUTED)
        return False


class SemiGaugeWidget(Gtk.DrawingArea):
    """Semi-anel (velocimetro) de 180 graus."""

    def __init__(
        self,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self.pct = pct
        self.label = label
        self.reset_short = reset_short
        self.compact = compact
        if compact:
            self.set_size_request(46, 38)
        else:
            self.set_size_request(68, 54)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cx = alloc.width / 2.0
        if self.compact:
            cy, radius, lw = 25.0, 15.0, 3.5
            val_y, val_size, lbl_y, lbl_size = 22.0, 9.2, 34.0, 8.5
            lbl_text = self.label
            show_sym = False
        else:
            cy, radius, lw = 34.0, 23.0, 5.0
            val_y, val_size, lbl_y, lbl_size = 30.0, 11.5, 48.0, 9.5
            lbl_text = f"{self.label} · {self.reset_short}" if self.reset_short else self.label
            show_sym = True

        cr.set_antialias(cairo.ANTIALIAS_BEST)
        cr.set_line_width(lw)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)

        cr.arc(cx, cy, radius, math.pi, 2.0 * math.pi)
        _set_track_source(cr)
        cr.stroke()

        if self.pct is not None:
            frac = max(0.0, min(1.0, self.pct / 100.0))
            if frac > 0.0:
                cr.arc(cx, cy, radius, math.pi, math.pi + math.pi * frac)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.stroke()

        _draw_centered_text(
            cr,
            cx,
            val_y,
            fmt_pct(self.pct, include_symbol=True),
            val_size if not self.compact else 8.0,
            _COLOR_TEXT_STRONG if self.pct is not None else _COLOR_TEXT_MUTED,
            bold=True,
        )
        _draw_centered_text(cr, cx, lbl_y, lbl_text, lbl_size, _COLOR_TEXT_SEC)
        return False


class VerticalBarWidget(Gtk.DrawingArea):
    """Coluna vertical compacta (equalizador)."""

    def __init__(
        self,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self.pct = pct
        self.label = label
        self.reset_short = reset_short
        self.compact = compact
        if compact:
            self.set_size_request(24, 44)
        else:
            self.set_size_request(40, 72)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        cx = alloc.width / 2.0
        if self.compact:
            bar_w, top_y, bar_h, r = 8.0, 12.0, 21.0, 4.0
            val_y, val_size, lbl_y, lbl_size = 6.0, 8.5, 40.0, 8.2
        else:
            bar_w, top_y, bar_h, r = 12.0, 16.0, 38.0, 5.0
            val_y, val_size, lbl_y, lbl_size = 9.0, 10.5, 65.0, 9.5

        _draw_centered_text(
            cr,
            cx,
            val_y,
            fmt_pct(self.pct, include_symbol=True),
            val_size,
            _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED,
            bold=True,
        )
        bar_x = cx - bar_w / 2.0
        _rounded_rect(cr, bar_x, top_y, bar_w, bar_h, r)
        _set_track_source(cr)
        cr.fill()

        if self.pct is not None:
            frac = max(0.0, min(1.0, self.pct / 100.0))
            if frac > 0.0:
                fill_h = max(3.0, bar_h * frac)
                _rounded_rect(cr, bar_x, top_y + bar_h - fill_h, bar_w, fill_h, r)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.fill()

        _draw_centered_text(cr, cx, lbl_y, self.label, lbl_size, _COLOR_TEXT_SEC)
        return False


class HorizontalBarRowWidget(Gtk.DrawingArea):
    """Barra horizontal enxuta (19px compacta ou 28px normal)."""

    def __init__(
        self,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self.pct = pct
        self.label = label
        self.reset_short = reset_short
        self.compact = compact
        if compact:
            self.set_size_request(102, 18)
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
            lbl_w, pct_w = 24.0, 28.0
            bar_x = lbl_w + 4.0
            bar_w = max(20.0, w - bar_x - pct_w - 4.0)
            bar_h = 6.0
            bar_y = (h - bar_h) / 2.0
            _draw_left_text(cr, 0.0, h / 2.0, self.label, 9.2, _COLOR_TEXT_SEC)
            _rounded_rect(cr, bar_x, bar_y, bar_w, bar_h, 3.0)
            _set_track_source(cr)
            cr.fill()
            if self.pct is not None and self.pct > 0:
                fw = max(3.0, bar_w * min(1.0, self.pct / 100.0))
                _rounded_rect(cr, bar_x, bar_y, fw, bar_h, 3.0)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.fill()
            _draw_right_text(
                cr,
                w,
                h / 2.0,
                fmt_pct(self.pct),
                9.8,
                _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED,
                bold=True,
            )
        else:
            _draw_left_text(cr, 0.0, 7.0, self.label, 10.2, _COLOR_TEXT_SEC)
            if self.reset_short:
                _draw_centered_text(cr, w * 0.56, 7.0, self.reset_short, 9.5, _COLOR_TEXT_MUTED)
            _draw_right_text(
                cr,
                w,
                7.0,
                fmt_pct(self.pct),
                10.5,
                _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED,
                bold=True,
            )
            bar_h = 7.0
            bar_y = 16.0
            _rounded_rect(cr, 0.0, bar_y, w, bar_h, 3.5)
            _set_track_source(cr)
            cr.fill()
            if self.pct is not None and self.pct > 0:
                fw = max(4.0, w * min(1.0, self.pct / 100.0))
                _rounded_rect(cr, 0.0, bar_y, fw, bar_h, 3.5)
                cr.set_source_rgb(*quota_color(self.pct))
                cr.fill()
        return False


class SegmentedBarRowWidget(Gtk.DrawingArea):
    """Barra segmentada (10 blocos no popup e na janela)."""

    def __init__(
        self,
        pct: Optional[float],
        label: str,
        *,
        reset_short: str = "",
        compact: bool = True,
        tooltip: str = "",
    ):
        super().__init__()
        self.pct = pct
        self.label = label
        self.reset_short = reset_short
        self.compact = compact
        if compact:
            self.set_size_request(102, 18)
        else:
            self.set_size_request(132, 26)
            self.set_hexpand(True)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        w, h = alloc.width, alloc.height
        segs = 10
        gap = 1.2 if self.compact else 2.0
        color = quota_color(self.pct)

        if self.compact:
            bar_x, pct_w = 24.0, 27.0
            bar_w = max(36.0, w - bar_x - pct_w - 3.0)
            seg_w = (bar_w - gap * (segs - 1)) / segs
            seg_h = 8.0
            seg_y = (h - seg_h) / 2.0
            _draw_left_text(cr, 0.0, h / 2.0, self.label, 9.0, _COLOR_TEXT_SEC)
            full_cnt = int(round(max(0.0, min(100.0, self.pct)) / 10.0)) if self.pct is not None else 0
            for idx in range(segs):
                x = bar_x + idx * (seg_w + gap)
                _rounded_rect(cr, x, seg_y, seg_w, seg_h, 1.2)
                if self.pct is not None and idx < full_cnt:
                    cr.set_source_rgb(*color)
                else:
                    _set_track_source(cr)
                cr.fill()
            _draw_right_text(
                cr,
                w,
                h / 2.0,
                fmt_pct(self.pct),
                9.5,
                _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED,
                bold=True,
            )
        else:
            _draw_left_text(cr, 0.0, 7.0, self.label, 10.2, _COLOR_TEXT_SEC)
            if self.reset_short:
                _draw_centered_text(cr, w * 0.56, 7.0, self.reset_short, 9.5, _COLOR_TEXT_MUTED)
            _draw_right_text(
                cr,
                w,
                7.0,
                fmt_pct(self.pct),
                10.5,
                _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED,
                bold=True,
            )
            seg_w = (w - gap * (segs - 1)) / segs
            seg_h = 9.0
            seg_y = 15.0
            full_cnt = int(round(max(0.0, min(100.0, self.pct)) / 10.0)) if self.pct is not None else 0
            for idx in range(segs):
                x = idx * (seg_w + gap)
                _rounded_rect(cr, x, seg_y, seg_w, seg_h, 2.5)
                if self.pct is not None and idx < full_cnt:
                    cr.set_source_rgb(*color)
                else:
                    _set_track_source(cr)
                cr.fill()
        return False


class TableCellBarWidget(Gtk.DrawingArea):
    """Celula de tabela densa: percentual acima + micro-barra de 4px embaixo."""

    def __init__(self, pct: Optional[float], *, width: int = 44, tooltip: str = ""):
        super().__init__()
        self.pct = pct
        self.set_size_request(width, 26)
        self.set_valign(Gtk.Align.CENTER)
        if tooltip:
            self.set_tooltip_text(tooltip)
        self.connect("draw", self._on_draw)

    def _on_draw(self, widget: Gtk.Widget, cr: cairo.Context) -> bool:
        alloc = widget.get_allocation()
        w = alloc.width
        _draw_centered_text(
            cr,
            w / 2.0,
            8.5,
            fmt_pct(self.pct, include_symbol=True),
            9.6,
            _COLOR_TEXT_MAIN if self.pct is not None else _COLOR_TEXT_MUTED,
            bold=True,
        )
        bar_y, bar_h = 18.0, 4.0
        _rounded_rect(cr, 2.0, bar_y, w - 4.0, bar_h, 2.0)
        _set_track_source(cr)
        cr.fill()
        if self.pct is not None and self.pct > 0:
            fw = max(3.0, (w - 4.0) * min(1.0, self.pct / 100.0))
            _rounded_rect(cr, 2.0, bar_y, fw, bar_h, 2.0)
            cr.set_source_rgb(*quota_color(self.pct))
            cr.fill()
        return False


def build_group_widget(
    style: str,
    metrics: List[Tuple[str, Optional[float], str, str]],
    *,
    compact: bool = True,
) -> Gtk.Widget:
    """Constroi o bloco visual de um grupo (Gemini ou Claude/GPT) no estilo escolhido.

    Cada item em metrics e (short_label, pct, reset_short, tooltip).
    """
    if style in ("horizontal", "segmented"):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2 if compact else 4)
        cls = HorizontalBarRowWidget if style == "horizontal" else SegmentedBarRowWidget
        for label, pct, rst, tip in metrics:
            box.pack_start(cls(pct, label, reset_short=rst, compact=compact, tooltip=tip), False, False, 0)
        return box

    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4 if compact else 8)
    box.set_valign(Gtk.Align.CENTER)
    for label, pct, rst, tip in metrics:
        if style == "gauge":
            w = SemiGaugeWidget(pct, label, reset_short=rst, compact=compact, tooltip=tip)
        elif style == "vertical":
            w = VerticalBarWidget(pct, label, reset_short=rst, compact=compact, tooltip=tip)
        elif style == "table":
            w = TableCellBarWidget(pct, width=40 if compact else 54, tooltip=tip)
        else:
            w = CircularGaugeWidget(pct, label, reset_short=rst, compact=compact, tooltip=tip)
        box.pack_start(w, False, False, 0)
    return box


def build_style_preview_widget(style: str) -> Gtk.Widget:
    """Mini-preview Cairo ao vivo (76% verde e 34% ambar) para a grade 3x2 de Configuracoes."""
    sample = [
        ("5h", 76.0, "2h14", "Preview janela 5 horas: 76%"),
        ("Sem", 34.0, "3d05", "Preview janela semanal: 34%"),
    ]
    wrap = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    wrap.set_halign(Gtk.Align.CENTER)
    wrap.set_valign(Gtk.Align.CENTER)
    wrap.set_size_request(144, 52)
    wrap.pack_start(build_group_widget(style, sample, compact=True), False, False, 0)
    return wrap
