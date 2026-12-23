"""Driver híbrido de ícone na bandeja do sistema (Zorin OS / GNOME).

Em X11 usa Gtk.StatusIcon (atendido pelo zorin-appindicator com legacy-tray-enabled),
pois um único clique esquerdo abre diretamente o popup. Em Wayland (ou fallback),
usa AyatanaAppIndicator3 (StatusNotifierItem + DBusMenu).
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Callable, Optional, Tuple

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GdkPixbuf, Gtk  # noqa: E402

from . import constants, security

logger = security.get_logger("ag_quota.tray")

_STATUS_COLORS = {
    "ok": (0.063, 0.725, 0.506),       # Esmeralda (#10B981)
    "warn": (0.961, 0.620, 0.043),     # Âmbar (#F59E0B)
    "error": (0.957, 0.247, 0.369),    # Coral (#F43F5E)
    "sync": (0.220, 0.741, 0.973),     # Ciano (#38BDF8)
    "empty": (0.580, 0.639, 0.722),    # Slate (#94A3B8)
}


def render_tray_pixbuf(
    state: str = "ok",
    fill_fraction: Optional[float] = None,
    size: int = 32,
) -> GdkPixbuf.Pixbuf:
    """Desenha ícone vetorial nítido da Skuld via Cairo com anel de cota dinâmica."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surface)
    cr.set_antialias(cairo.ANTIALIAS_BEST)

    cx = size / 2.0
    cy = size / 2.0
    r_bg = size * 0.45
    r_arc = size * 0.36
    stroke = max(2.0, size * 0.10)

    # Fundo circular escuro discreto com contraste em painéis claros ou escuros.
    cr.arc(cx, cy, r_bg, 0, 2 * math.pi)
    cr.set_source_rgba(0.059, 0.090, 0.165, 0.96)
    cr.fill_preserve()
    cr.set_source_rgba(0.392, 0.455, 0.545, 0.55)
    cr.set_line_width(max(1.0, size * 0.035))
    cr.stroke()

    # Trilha do arco.
    cr.arc(cx, cy, r_arc, 0, 2 * math.pi)
    cr.set_source_rgba(0.200, 0.255, 0.333, 0.85)
    cr.set_line_width(stroke)
    cr.stroke()

    # Arco colorido indicando cota da melhor conta livre.
    color = _STATUS_COLORS.get(state, _STATUS_COLORS["empty"])
    frac = 0.78 if fill_fraction is None else max(0.08, min(1.0, fill_fraction))
    start = -math.pi / 2.0
    end = start + (2.0 * math.pi * frac)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.arc(cx, cy, r_arc, start, end)
    cr.set_source_rgb(*color)
    cr.set_line_width(stroke)
    cr.stroke()

    # Ampulheta minimalista no centro (identidade Skuld).
    w = size * 0.17
    h = size * 0.18
    cr.set_line_width(max(1.3, size * 0.06))
    cr.set_source_rgb(0.945, 0.961, 0.976)
    cr.move_to(cx - w, cy - h)
    cr.line_to(cx + w, cy - h)
    cr.stroke()
    cr.move_to(cx - w, cy + h)
    cr.line_to(cx + w, cy + h)
    cr.stroke()

    cr.move_to(cx - w * 0.82, cy - h)
    cr.line_to(cx, cy)
    cr.line_to(cx + w * 0.82, cy - h)
    cr.set_source_rgba(*color, 0.45)
    cr.fill()

    cr.move_to(cx - w * 0.82, cy + h)
    cr.line_to(cx, cy)
    cr.line_to(cx + w * 0.82, cy + h)
    cr.set_source_rgba(*color, 0.95)
    cr.fill()

    # Converte ARGB (Cairo) para RGBA (GdkPixbuf).
    buf = bytes(surface.get_data())
    rgba = bytearray(len(buf))
    for i in range(0, len(buf), 4):
        b, g, r, a = buf[i], buf[i + 1], buf[i + 2], buf[i + 3]
        if a > 0:
            rgba[i] = min(255, int(r * 255 / a))
            rgba[i + 1] = min(255, int(g * 255 / a))
            rgba[i + 2] = min(255, int(b * 255 / a))
        rgba[i + 3] = a
    return GdkPixbuf.Pixbuf.new_from_data(
        bytes(rgba),
        GdkPixbuf.Colorspace.RGB,
        True,
        8,
        size,
        size,
        size * 4,
    )


def _write_icon_file_for_indicator(pixbuf: GdkPixbuf.Pixbuf, state: str, icon_dir: Path) -> str:
    icon_dir.mkdir(parents=True, exist_ok=True)
    name = f"{constants.APP_ID}-tray-{state}"
    out = icon_dir / f"{name}.png"
    pixbuf.savev(str(out), "png", [], [])
    return name


class TrayController:
    """Gerencia o ícone no system tray com suporte a X11 StatusIcon e fallback AppIndicator."""

    def __init__(
        self,
        *,
        on_toggle_popup: Callable[[Optional[Tuple[int, int]]], None],
        on_refresh: Callable[[], None],
        on_add_account: Callable[[], None],
        on_import_local: Callable[[], None],
        on_open_quotas_json: Callable[[], None],
        on_quit: Callable[[], None],
    ):
        self.on_toggle_popup = on_toggle_popup
        self.on_refresh = on_refresh
        self.on_add_account = on_add_account
        self.on_import_local = on_import_local
        self.on_open_quotas_json = on_open_quotas_json
        self.on_quit = on_quit

        self.backend = "none"
        self._status_icon: Optional[Gtk.StatusIcon] = None
        self._indicator = None
        self._menu: Optional[Gtk.Menu] = None
        self._icon_dir = constants.state_dir() / "tray_icons"
        self._init_backend()

    def _build_menu(self) -> Gtk.Menu:
        menu = Gtk.Menu()

        item_open = Gtk.MenuItem(label="Abrir Painel de Cotas")
        item_open.connect("activate", lambda _w: self.on_toggle_popup(None))
        menu.append(item_open)

        item_refresh = Gtk.MenuItem(label="Atualizar agora")
        item_refresh.connect("activate", lambda _w: self.on_refresh())
        menu.append(item_refresh)

        menu.append(Gtk.SeparatorMenuItem())

        item_add = Gtk.MenuItem(label="+ Adicionar conta Google...")
        item_add.connect("activate", lambda _w: self.on_add_account())
        menu.append(item_add)

        item_imp = Gtk.MenuItem(label="Importar conta local do Antigravity")
        item_imp.connect("activate", lambda _w: self.on_import_local())
        menu.append(item_imp)

        item_json = Gtk.MenuItem(label="Abrir quotas.json")
        item_json.connect("activate", lambda _w: self.on_open_quotas_json())
        menu.append(item_json)

        menu.append(Gtk.SeparatorMenuItem())

        item_quit = Gtk.MenuItem(label="Sair")
        item_quit.connect("activate", lambda _w: self.on_quit())
        menu.append(item_quit)

        menu.show_all()
        return menu

    def _init_backend(self) -> None:
        session_type = os.environ.get("XDG_SESSION_TYPE", "").lower()
        force_ai = os.environ.get("AG_QUOTA_TRAY_BACKEND", "").lower() == "appindicator"
        has_display = bool(os.environ.get("DISPLAY"))

        self._menu = self._build_menu()

        # Em X11, StatusIcon permite clique único esquerdo abrir diretamente o popup!
        if not force_ai and has_display and session_type != "wayland":
            try:
                si = Gtk.StatusIcon()
                si.set_from_pixbuf(render_tray_pixbuf("empty", 0.65, 32))
                si.set_tooltip_text(f"{constants.APP_NAME} — carregando...")
                si.set_title(constants.APP_NAME)
                si.set_visible(True)
                si.connect("activate", self._on_status_icon_activate)
                si.connect("popup-menu", self._on_status_icon_popup_menu)
                self._status_icon = si
                self.backend = "status_icon"
                logger.info("Tray inicializado com backend Gtk.StatusIcon (X11 clique único).")
                return
            except Exception as exc:
                logger.warning("Gtk.StatusIcon indisponível (%s), tentando AyatanaAppIndicator3.", exc)

        # Fallback: AyatanaAppIndicator3 (Wayland ou sem StatusIcon).
        try:
            gi.require_version("AyatanaAppIndicator3", "0.1")
            from gi.repository import AyatanaAppIndicator3  # noqa: E402

            pb = render_tray_pixbuf("empty", 0.65, 32)
            icon_name = _write_icon_file_for_indicator(pb, "empty", self._icon_dir)
            ind = AyatanaAppIndicator3.Indicator.new(
                constants.APP_ID,
                icon_name,
                AyatanaAppIndicator3.IndicatorCategory.APPLICATION_STATUS,
            )
            ind.set_icon_theme_path(str(self._icon_dir))
            ind.set_status(AyatanaAppIndicator3.IndicatorStatus.ACTIVE)
            ind.set_title(constants.APP_NAME)
            ind.set_menu(self._menu)
            self._indicator = ind
            self.backend = "appindicator"
            logger.info("Tray inicializado com backend AyatanaAppIndicator3.")
        except Exception as exc:
            logger.error("Nenhum backend de tray disponível: %s", exc)
            self.backend = "none"

    def _status_icon_anchor(self, status_icon: Gtk.StatusIcon) -> Optional[Tuple[int, int]]:
        try:
            ok, _screen, rect, _orient = status_icon.get_geometry()
            if ok:
                return (int(rect.x + rect.width // 2), int(rect.y))
        except Exception:
            pass
        return None

    def _on_status_icon_activate(self, status_icon: Gtk.StatusIcon) -> None:
        self.on_toggle_popup(self._status_icon_anchor(status_icon))

    def _on_status_icon_popup_menu(self, status_icon: Gtk.StatusIcon, button: int, activate_time: int) -> None:
        assert self._menu is not None
        self._menu.popup(None, None, Gtk.StatusIcon.position_menu, status_icon, button, activate_time)

    def get_anchor(self) -> Optional[Tuple[int, int]]:
        if self._status_icon is not None:
            return self._status_icon_anchor(self._status_icon)
        return None

    def update(self, *, state: str, fill_fraction: Optional[float], tooltip: str) -> None:
        pb = render_tray_pixbuf(state, fill_fraction, 32)
        if self._status_icon is not None:
            self._status_icon.set_from_pixbuf(pb)
            self._status_icon.set_tooltip_text(tooltip)
        elif self._indicator is not None:
            pct_tag = "na" if fill_fraction is None else f"{int(round(fill_fraction * 10) * 10)}"
            icon_name = _write_icon_file_for_indicator(pb, f"{state}-{pct_tag}", self._icon_dir)
            self._indicator.set_icon_full(icon_name, tooltip)
