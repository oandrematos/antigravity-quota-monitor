"""Gerenciador multi-tema (Claro / Escuro / Seguir sistema + 8 paletas de themes_v2.json)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from . import constants, security

logger = security.get_logger("ag_quota.themes")

VALID_MODES = ("system", "light", "dark")

_FALLBACK_THEME: Dict[str, Any] = {
    "id": "antigravity-slate",
    "name": "Antigravity Slate",
    "tag": "Padrao Skuld",
    "dark": {
        "bg_root": "#0b1120",
        "bg_sidebar": "#0d1526",
        "bg_card": "#0f172a",
        "bg_best": "#0d2137",
        "bg_control": "#1e293b",
        "border": "rgba(148,163,184,0.18)",
        "fg": "#f1f5f9",
        "fg_sec": "#94a3b8",
        "fg_muted": "#8496ad",
        "accent": "#0369a1",
        "accent_fg": "#f8fafc",
        "ring": "#38bdf8",
        "ok": "#10b981",
        "warn": "#f59e0b",
        "crit": "#f43f5e",
    },
    "light": {
        "bg_root": "#f1f5f9",
        "bg_sidebar": "#e6edf5",
        "bg_card": "#ffffff",
        "bg_best": "#e0f2fe",
        "bg_control": "#e2e8f0",
        "border": "rgba(15,23,42,0.14)",
        "fg": "#0f172a",
        "fg_sec": "#334155",
        "fg_muted": "#475569",
        "accent": "#0369a1",
        "accent_fg": "#f8fafc",
        "ring": "#0284c7",
        "ok": "#047857",
        "warn": "#b45309",
        "crit": "#be123c",
    },
}


def hex_to_rgb_float(hex_color: str) -> Tuple[float, float, float]:
    h = hex_color.strip().lstrip("#")
    if len(h) != 6:
        return (0.5, 0.5, 0.5)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def hex_to_rgba_css(hex_color: str, alpha: float) -> str:
    h = hex_color.strip().lstrip("#")
    if len(h) != 6:
        return f"rgba(148,163,184,{alpha})"
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def _blend_hex(fg_hex: str, alpha: float, bg_hex: str) -> str:
    fr, fg, fb = hex_to_rgb_float(fg_hex)
    br, bg, bb = hex_to_rgb_float(bg_hex)
    r = round((fr * alpha + br * (1 - alpha)) * 255)
    g = round((fg * alpha + bg * (1 - alpha)) * 255)
    b = round((fb * alpha + bb * (1 - alpha)) * 255)
    return f"#{r:02x}{g:02x}{b:02x}"


def _themes_json_candidates() -> List[Path]:
    root = Path(__file__).resolve().parent.parent.parent
    return [
        root / "themes_v2.json",
        Path(f"/opt/{constants.APP_ID}/themes_v2.json"),
    ]


def load_themes_catalog() -> Dict[str, Any]:
    for path in _themes_json_candidates():
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("themes"):
                    return data
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Falha ao ler %s: %s", path, exc)
    return {"modes": list(VALID_MODES), "default_theme": "antigravity-slate", "default_mode": "system", "themes": [_FALLBACK_THEME]}


def detect_system_variant() -> str:
    """Detecta 'dark' ou 'light' via XDG Desktop Portal, gsettings ou Gtk.Settings."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        res = bus.call_sync(
            "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.Settings",
            "Read",
            GLib.Variant("(ss)", ("org.freedesktop.appearance", "color-scheme")),
            GLib.VariantType("(v)"),
            Gio.DBusCallFlags.NONE,
            1000,
            None,
        )
        outer = res.unpack()[0]
        if hasattr(outer, "unpack"):
            outer = outer.unpack()
        if outer == 1:
            return "dark"
        if outer == 2:
            return "light"
    except Exception:
        pass

    try:
        out = subprocess.check_output(
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2,
        ).strip().lower()
        if "prefer-dark" in out:
            return "dark"
        if "prefer-light" in out:
            return "light"
    except (subprocess.SubprocessError, OSError):
        pass

    settings = Gtk.Settings.get_default()
    if settings is not None:
        theme_name = str(settings.get_property("gtk-theme-name") or "").lower()
        if "dark" in theme_name:
            return "dark"
        if settings.get_property("gtk-application-prefer-dark-theme"):
            return "dark"
    return "dark"


def get_theme_entry(catalog: Dict[str, Any], theme_id: str) -> Dict[str, Any]:
    for item in catalog.get("themes") or []:
        if item.get("id") == theme_id:
            return item
    themes = catalog.get("themes") or []
    return themes[0] if themes else _FALLBACK_THEME


def resolve_palette(catalog: Dict[str, Any], theme_id: str, mode: str) -> Tuple[Dict[str, str], str]:
    entry = get_theme_entry(catalog, theme_id)
    variant = detect_system_variant() if mode == "system" else ("light" if mode == "light" else "dark")
    pal = dict(entry.get(variant) or entry.get("dark") or _FALLBACK_THEME["dark"])
    return pal, variant


def build_gtk_css(palette: Dict[str, str], variant: str) -> str:
    """Gera CSS GTK 3 completo com contraste WCAG AA preservado em todas as 16 variantes."""
    is_light = variant == "light"
    bg_root = palette["bg_root"]
    bg_sidebar = palette["bg_sidebar"]
    bg_card = palette["bg_card"]
    bg_best = palette["bg_best"]
    bg_control = palette["bg_control"]
    border = palette["border"]
    fg = palette["fg"]
    fg_sec = palette["fg_sec"]
    fg_muted = palette["fg_muted"]
    accent = palette["accent"]
    accent_fg = palette["accent_fg"]
    ring = palette["ring"]
    ok = palette["ok"]
    warn = palette["warn"]
    crit = palette["crit"]

    bg_card_hi = _blend_hex(fg, 0.05, bg_card)
    bg_table_alt = _blend_hex(fg, 0.03, bg_card)
    bg_err_card = _blend_hex(crit, 0.09 if is_light else 0.14, bg_card)
    accent_hover = _blend_hex("#000000", 0.15, accent) if is_light else _blend_hex("#000000", 0.22, accent)
    border_soft = hex_to_rgba_css(fg, 0.10 if is_light else 0.12)
    border_std = hex_to_rgba_css(fg, 0.18 if is_light else 0.20)

    ok_bg = hex_to_rgba_css(ok, 0.14)
    warn_bg = hex_to_rgba_css(warn, 0.14)
    crit_bg = hex_to_rgba_css(crit, 0.14)
    best_border = hex_to_rgba_css(ring, 0.52)
    best_chip_bg = hex_to_rgba_css(ring, 0.16 if not is_light else 0.14)
    best_chip_fg = fg if is_light else ring
    ok_text = ok if is_light else _blend_hex("#ffffff", 0.35, ok)
    warn_text = warn if is_light else _blend_hex("#ffffff", 0.30, warn)
    crit_text = crit if is_light else _blend_hex("#ffffff", 0.32, crit)
    link_fg = accent if is_light else ring
    banner_bg = hex_to_rgba_css(accent, 0.12 if is_light else 0.22)
    scroll_thumb = hex_to_rgba_css(fg, 0.25 if is_light else 0.30)
    scroll_thumb_hi = hex_to_rgba_css(fg, 0.42 if is_light else 0.50)

    return f"""
window.ag-popup,
window.ag-window {{
    background-color: {bg_root};
    color: {fg};
    font-family: "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
}}

.ag-popup-root {{
    background-color: {bg_root};
    border: 1px solid {border_std};
    border-radius: 10px;
    padding: 8px 10px 6px 10px;
}}

.ag-popup-header {{
    padding-bottom: 6px;
    border-bottom: 1px solid {border_soft};
}}

.ag-popup-title {{
    font-size: 13px;
    font-weight: 700;
    color: {fg};
}}

.ag-popup-summary {{
    font-size: 10.5px;
    color: {fg_sec};
}}

.ag-col-header {{
    font-size: 9.5px;
    font-weight: 700;
    color: {fg_muted};
    padding: 4px 10px 2px 10px;
}}

.ag-compact-row {{
    background-color: {bg_card};
    border: 1px solid {border_soft};
    border-radius: 8px;
    padding: 5px 8px 5px 10px;
    margin-bottom: 4px;
}}

.ag-compact-row:hover {{
    background-color: {bg_card_hi};
}}

.ag-compact-row-best {{
    background-color: {bg_best};
    border-color: {best_border};
    border-left: 3px solid {ring};
}}

.ag-compact-row-err {{
    background-color: {bg_err_card};
    border-color: {hex_to_rgba_css(crit, 0.42)};
    border-left: 3px solid {crit};
}}

.ag-compact-table-row {{
    background-color: {bg_card};
    border-bottom: 1px solid {border_soft};
    border-radius: 0;
    padding: 4px 8px 4px 10px;
    margin-bottom: 0;
}}

.ag-compact-table-row-alt {{
    background-color: {bg_table_alt};
}}

.ag-compact-table-row-best {{
    background-color: {bg_best};
    border-left: 3px solid {ring};
}}

.ag-compact-name {{
    font-size: 12px;
    font-weight: 600;
    color: {fg};
}}

.ag-compact-sub {{
    font-size: 10px;
    color: {fg_sec};
}}

.ag-status-ok {{ color: {ok_text}; font-weight: 600; }}
.ag-status-warn {{ color: {warn_text}; font-weight: 600; }}
.ag-status-crit {{ color: {crit_text}; font-weight: 600; }}
.ag-status-muted {{ color: {fg_muted}; font-weight: 600; }}

.ag-popup-footer {{
    padding-top: 6px;
    margin-top: 2px;
    border-top: 1px solid {border_soft};
}}

.ag-sidebar {{
    background-color: {bg_sidebar};
    border-right: 1px solid {border_soft};
    padding: 14px 10px;
}}

.ag-brand-title {{
    font-size: 13.5px;
    font-weight: 700;
    color: {fg};
}}

.ag-brand-sub {{
    font-size: 10.5px;
    color: {fg_muted};
}}

button.ag-nav-btn {{
    background-image: none;
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    color: {fg_sec};
    padding: 8px 10px;
    font-size: 12.5px;
    font-weight: 600;
    box-shadow: none;
}}

button.ag-nav-btn:hover {{
    background-color: {bg_card_hi};
    color: {fg};
}}

button.ag-nav-btn-active {{
    background-color: {accent};
    border-color: {best_border};
    color: {accent_fg};
}}

.ag-main-pane {{
    background-color: {bg_root};
    padding: 16px 18px;
}}

.ag-page-title {{
    font-size: 18px;
    font-weight: 700;
    color: {fg};
}}

.ag-section-title {{
    font-size: 13px;
    font-weight: 700;
    color: {fg};
}}

.ag-subtitle {{
    font-size: 11px;
    color: {fg_sec};
}}

.ag-muted {{
    font-size: 10.5px;
    color: {fg_muted};
}}

.ag-best-strip {{
    background-color: {bg_best};
    border: 1px solid {best_border};
    border-left: 3px solid {ring};
    border-radius: 8px;
    padding: 8px 12px;
    margin-bottom: 10px;
}}

.ag-card {{
    background-color: {bg_card};
    border: 1px solid {border_soft};
    border-radius: 10px;
    padding: 11px 12px;
}}

.ag-card-best {{
    background-color: {bg_best};
    border: 1px solid {best_border};
    border-left: 3px solid {ring};
}}

.ag-card-selected {{
    border-color: {ring};
}}

.ag-card-err {{
    background-color: {bg_err_card};
    border-color: {hex_to_rgba_css(crit, 0.42)};
}}

.ag-reset-box {{
    background-color: {bg_root};
    border: 1px solid {border_soft};
    border-radius: 8px;
    padding: 6px 10px;
}}

.ag-detail-pane {{
    background-color: {bg_sidebar};
    border-left: 1px solid {border_soft};
    padding: 14px;
}}

.ag-settings-card {{
    background-color: {bg_card};
    border: 1px solid {border_soft};
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 12px;
}}

button.ag-style-card {{
    background-image: none;
    background-color: {bg_root};
    border: 1px solid {border_soft};
    border-radius: 10px;
    padding: 10px;
    color: {fg};
    box-shadow: none;
}}

button.ag-style-card:hover {{
    background-color: {bg_card_hi};
    border-color: {border_std};
}}

button.ag-style-card-active {{
    background-color: {bg_best};
    border: 2px solid {ring};
}}

.ag-chip {{
    border-radius: 6px;
    padding: 2px 8px;
    min-height: 18px;
    font-size: 10.5px;
    font-weight: 600;
    background-color: {bg_control};
    color: {fg_sec};
    border: 1px solid {border_soft};
}}

.ag-chip-ok {{ background-color: {ok_bg}; color: {ok_text}; border-color: {hex_to_rgba_css(ok, 0.35)}; }}
.ag-chip-warn {{ background-color: {warn_bg}; color: {warn_text}; border-color: {hex_to_rgba_css(warn, 0.35)}; }}
.ag-chip-err {{ background-color: {crit_bg}; color: {crit_text}; border-color: {hex_to_rgba_css(crit, 0.35)}; }}
.ag-chip-best {{ background-color: {best_chip_bg}; color: {best_chip_fg}; border-color: {best_border}; }}
.ag-chip-plan {{ background-color: {bg_control}; color: {fg}; border-color: {border_std}; }}

button.ag-filter-chip {{
    background-image: none;
    background-color: {bg_card};
    border: 1px solid {border_std};
    border-radius: 6px;
    color: {fg_sec};
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
    box-shadow: none;
}}

button.ag-filter-chip:hover {{
    background-color: {bg_card_hi};
    color: {fg};
}}

button.ag-filter-chip-active {{
    background-color: {accent};
    border-color: {ring};
    color: {accent_fg};
}}

.ag-banner {{
    background-color: {banner_bg};
    border: 1px solid {best_border};
    border-radius: 8px;
    padding: 7px 10px;
    margin-bottom: 8px;
}}

.ag-banner-error {{
    background-color: {crit_bg};
    border-color: {hex_to_rgba_css(crit, 0.45)};
}}

.ag-banner-ok {{
    background-color: {ok_bg};
    border-color: {hex_to_rgba_css(ok, 0.45)};
}}

button.ag-btn {{
    background-image: none;
    background-color: {bg_control};
    border: 1px solid {border_std};
    border-radius: 8px;
    color: {fg};
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
    box-shadow: none;
}}

button.ag-btn:hover {{
    background-color: {bg_card_hi};
    border-color: {border};
}}

button.ag-btn-primary {{
    background-color: {accent};
    border-color: {ring};
    color: {accent_fg};
}}

button.ag-btn-primary:hover {{
    background-color: {accent_hover};
}}

button.ag-btn-danger {{
    background-color: {crit_bg};
    border-color: {hex_to_rgba_css(crit, 0.45)};
    color: {crit_text};
}}

button.ag-btn-small {{
    padding: 3px 8px;
    font-size: 11px;
    border-radius: 6px;
}}

button.ag-btn-icon {{
    padding: 3px;
    min-width: 28px;
    min-height: 28px;
    border-radius: 6px;
}}

button.ag-btn-ghost {{
    background-color: transparent;
    border-color: transparent;
    color: {fg_sec};
    padding: 3px 7px;
}}

button.ag-btn-ghost:hover {{
    background-color: {hex_to_rgba_css(fg, 0.08)};
    color: {fg};
}}

button.ag-btn-ghost.ag-btn-icon {{
    padding: 3px;
    min-width: 28px;
    min-height: 28px;
}}

.ag-popup-best {{
    color: {link_fg};
    font-weight: 700;
}}

.ag-chip-active {{
    background-color: {hex_to_rgba_css(ring, 0.18)};
    border: 1px solid {hex_to_rgba_css(ring, 0.55)};
    color: {link_fg};
}}

.ag-chip-codex {{
    background-color: {hex_to_rgba_css(ok, 0.16)};
    border: 1px solid {hex_to_rgba_css(ok, 0.45)};
    color: {ok_text};
}}

.ag-chip-role {{
    background-color: {bg_control};
    border: 1px solid {border_std};
    color: {fg_sec};
}}

button.ag-link-btn {{
    background-color: transparent;
    border-color: transparent;
    color: {link_fg};
    padding: 3px 6px;
    font-size: 11px;
    font-weight: 600;
}}

button.ag-link-btn:hover {{
    color: {fg};
}}

entry.ag-search {{
    background-color: {bg_card};
    border: 1px solid {border_std};
    border-radius: 8px;
    color: {fg};
    padding: 4px 8px;
    min-height: 28px;
    font-size: 12px;
}}

combobox button.combo {{
    background-image: none;
    background-color: {bg_card};
    border: 1px solid {border_std};
    border-radius: 8px;
    color: {fg};
    padding: 3px 8px;
    min-height: 28px;
    font-size: 12px;
    box-shadow: none;
}}

button.ag-btn:focus,
button.ag-nav-btn:focus,
button.ag-style-card:focus,
button.ag-filter-chip:focus,
entry.ag-search:focus,
combobox button.combo:focus,
checkbutton:focus {{
    outline: 2px solid {ring};
    outline-offset: 2px;
}}

.ag-scroll {{
    background-color: transparent;
    border: none;
}}

.ag-email {{
    font-size: 12.5px;
    font-weight: 700;
    color: {fg};
}}

.ag-group-title {{
    font-size: 9.5px;
    font-weight: 700;
    color: {fg_muted};
    letter-spacing: 0.3px;
}}

.ag-model-row {{
    font-size: 11px;
    color: {fg};
    padding: 2px 0;
}}

.ag-empty {{
    background-color: {bg_card};
    border: 1px dashed {border_std};
    border-radius: 10px;
    padding: 24px 18px;
}}

scrollbar slider {{
    background-color: {scroll_thumb};
    border-radius: 6px;
    min-width: 6px;
}}

scrollbar slider:hover {{
    background-color: {scroll_thumb_hi};
}}
"""


class ThemeManager:
    """Aplica temas dinamicamente em GTK 3 e Cairo, ouvindo mudancas do portal do sistema."""

    def __init__(self, theme_id: str = "antigravity-slate", mode: str = "system"):
        self.catalog = load_themes_catalog()
        self.theme_id = theme_id
        self.mode = mode if mode in VALID_MODES else "system"
        self.palette: Dict[str, str] = {}
        self.variant = "dark"
        self._provider: Optional[Gtk.CssProvider] = None
        self._portal_sub_id: int = 0
        self._on_change_callbacks: List[Any] = []
        self.apply(self.theme_id, self.mode)
        self._subscribe_portal()

    def add_listener(self, cb: Any) -> None:
        self._on_change_callbacks.append(cb)

    def _subscribe_portal(self) -> None:
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self._portal_sub_id = bus.signal_subscribe(
                "org.freedesktop.portal.Desktop",
                "org.freedesktop.portal.Settings",
                "SettingChanged",
                "/org/freedesktop/portal/desktop",
                "org.freedesktop.appearance",
                Gio.DBusSignalFlags.NONE,
                self._on_portal_setting_changed,
                None,
            )
        except Exception:
            pass

    def _on_portal_setting_changed(
        self,
        _conn: Any,
        _sender: str,
        _obj: str,
        _iface: str,
        _sig: str,
        params: GLib.Variant,
        _user_data: Any,
    ) -> None:
        try:
            namespace, key, _val = params.unpack()
            if namespace == "org.freedesktop.appearance" and key == "color-scheme" and self.mode == "system":
                GLib.idle_add(self.apply, self.theme_id, self.mode)
        except Exception:
            pass

    def apply(self, theme_id: str, mode: str) -> Tuple[Dict[str, str], str]:
        self.theme_id = theme_id
        self.mode = mode if mode in VALID_MODES else "system"
        pal, variant = resolve_palette(self.catalog, self.theme_id, self.mode)
        self.palette = pal
        self.variant = variant

        css = build_gtk_css(pal, variant).encode("utf-8")
        screen = Gdk.Screen.get_default()
        if screen is not None:
            if self._provider is not None:
                Gtk.StyleContext.remove_provider_for_screen(screen, self._provider)
            provider = Gtk.CssProvider()
            provider.load_from_data(css)
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
            self._provider = provider

        from . import charts

        charts.set_active_palette(pal, variant)
        for cb in list(self._on_change_callbacks):
            try:
                cb(pal, variant)
            except Exception:
                pass
        return pal, variant

    def cycle_mode(self) -> str:
        order = ("system", "light", "dark")
        idx = order.index(self.mode) if self.mode in order else 0
        nxt = order[(idx + 1) % len(order)]
        self.apply(self.theme_id, nxt)
        return nxt
