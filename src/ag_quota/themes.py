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


def build_gtk_css(palette: Dict[str, str], variant: str, *, liquid_glass: bool = True) -> str:
    """Gera CSS GTK 3 completo com acabamento Liquid Glass (ou Tier 0 solido) e contraste WCAG AA."""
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

    bg_card_hi = _blend_hex(fg, 0.06, bg_card)
    bg_table_alt = _blend_hex(fg, 0.03, bg_card)
    bg_err_card = _blend_hex(crit, 0.09 if is_light else 0.14, bg_card)
    accent_hover = _blend_hex("#000000", 0.15, accent) if is_light else _blend_hex("#000000", 0.22, accent)
    border_soft = hex_to_rgba_css(fg, 0.10 if is_light else 0.12)
    border_std = hex_to_rgba_css(fg, 0.16 if is_light else 0.18)

    # Tokens Liquid Glass direcionais (-45 deg key light + bounce sutil, sem borda plana uniforme).
    if liquid_glass:
        # Base opaca profunda com malha radial luminosa para o vidro translucido dos cards
        # ter cor/profundidade real por tras (sem vazar fundo branco do SO nem matar contraste).
        deep_base = _blend_hex("#0f172a", 0.35, bg_root) if not is_light else _blend_hex("#e2e8f0", 0.30, bg_root)
        glass_base = _blend_hex("#94a3b8", 0.09, bg_card) if (not is_light and bg_card.lower() in ("#000000", "#08090a", "#121212")) else bg_card
        win_bg = deep_base
        popup_bg = hex_to_rgba_css(glass_base, 0.88 if not is_light else 0.90)
        sidebar_bg = hex_to_rgba_css(_blend_hex(fg, 0.02, bg_sidebar), 0.72 if not is_light else 0.80)
        card_bg = hex_to_rgba_css(glass_base, 0.58 if not is_light else 0.76)
        card_best_bg = hex_to_rgba_css(bg_best, 0.68 if not is_light else 0.84)
        ctrl_bg = hex_to_rgba_css(bg_control, 0.66 if not is_light else 0.82)
        sheen_top = "rgba(255,255,255,0.10)" if not is_light else "rgba(255,255,255,0.78)"
        sheen_mid = "rgba(255,255,255,0.028)" if not is_light else "rgba(255,255,255,0.28)"
        card_sheen = f"background-image: linear-gradient(180deg, {sheen_top} 0%, {sheen_mid} 38%, rgba(255,255,255,0.0) 100%);"
        rim_top = "rgba(255,255,255,0.28)" if not is_light else "rgba(255,255,255,0.94)"
        rim_side = "rgba(255,255,255,0.11)" if not is_light else "rgba(15,23,42,0.11)"
        rim_bot = "rgba(0,0,0,0.48)" if not is_light else "rgba(15,23,42,0.14)"
        card_shadow = "box-shadow: inset 0 1px 0 rgba(255,255,255,0.16), 0 10px 28px rgba(0,0,0,0.34);" if not is_light else "box-shadow: inset 0 1px 0 rgba(255,255,255,0.92), 0 6px 20px rgba(15,23,42,0.08);"
        btn_sheen = f"background-image: linear-gradient(180deg, {'rgba(255,255,255,0.13)' if not is_light else 'rgba(255,255,255,0.88)'} 0%, rgba(255,255,255,0.0) 100%);"
        card_hover_bg = hex_to_rgba_css(_blend_hex(fg, 0.10, glass_base), 0.72 if not is_light else 0.92)
        tile_bg = hex_to_rgba_css(_blend_hex(fg, 0.03, glass_base), 0.56 if not is_light else 0.76)
        root_pane_bg = "transparent"
        nav_active_bg = hex_to_rgba_css(accent, 0.92)
        nav_active_rim = hex_to_rgba_css(ring, 0.62)
        dock_bg = hex_to_rgba_css(glass_base, 0.78 if not is_light else 0.90)
    else:
        win_bg = bg_root
        popup_bg = bg_root
        sidebar_bg = bg_sidebar
        card_bg = bg_card
        card_best_bg = bg_best
        ctrl_bg = bg_control
        card_sheen = "background-image: none;"
        rim_top = border_soft
        rim_side = border_soft
        rim_bot = border_soft
        card_shadow = "box-shadow: none;"
        btn_sheen = "background-image: none;"
        card_hover_bg = bg_card_hi
        tile_bg = bg_root
        root_pane_bg = bg_root
        nav_active_bg = accent
        nav_active_rim = hex_to_rgba_css(ring, 0.52)
        dock_bg = bg_sidebar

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
    banner_bg = hex_to_rgba_css(accent, 0.14 if is_light else 0.24)
    scroll_thumb = hex_to_rgba_css(fg, 0.24 if is_light else 0.28)
    scroll_thumb_hi = hex_to_rgba_css(fg, 0.42 if is_light else 0.48)
    ambient_grad = (
        f"background-image: radial-gradient(circle at 12% 10%, {hex_to_rgba_css(ring, 0.24 if not is_light else 0.14)} 0%, transparent 40%), "
        f"radial-gradient(circle at 88% 85%, {hex_to_rgba_css(ok, 0.18 if not is_light else 0.12)} 0%, transparent 42%), "
        f"radial-gradient(circle at 52% 42%, {hex_to_rgba_css(accent, 0.16 if not is_light else 0.10)} 0%, transparent 50%);"
        if liquid_glass
        else "background-image: none;"
    )

    return f"""
window.ag-popup {{
    background-color: transparent;
    color: {fg};
    font-family: "Ubuntu", "Cantarell", "Inter", sans-serif;
    font-size: 13px;
}}

window.ag-window,
window.ag-gallery-window {{
    background-color: {win_bg};
    {ambient_grad}
    color: {fg};
    font-family: "Ubuntu", "Cantarell", "Inter", sans-serif;
    font-size: 13px;
}}

.ag-popup-root {{
    background-color: {popup_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 16px;
    padding: 10px 12px 8px 12px;
    {card_shadow}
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
    background-color: {card_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 11px;
    padding: 6px 9px 6px 10px;
    margin-bottom: 5px;
}}

.ag-compact-row:hover {{
    background-color: {card_hover_bg};
}}

.ag-compact-row-best {{
    background-color: {card_best_bg};
    border-color: {best_border};
    border-left: 3px solid {ring};
}}

.ag-compact-row-err {{
    background-color: {bg_err_card};
    border-color: {hex_to_rgba_css(crit, 0.42)};
    border-left: 3px solid {crit};
}}

.ag-compact-table-row {{
    background-color: {card_bg};
    border-bottom: 1px solid {border_soft};
    border-radius: 0;
    padding: 4px 8px 4px 10px;
    margin-bottom: 0;
}}

.ag-compact-table-row-alt {{
    background-color: {bg_table_alt};
}}

.ag-compact-table-row-best {{
    background-color: {card_best_bg};
    border-left: 3px solid {ring};
}}

.ag-compact-name {{
    font-size: 12px;
    font-weight: 600;
    color: {fg};
}}

.ag-compact-sub {{
    font-size: 10.5px;
    color: {fg_sec};
}}

.ag-status-ok {{ color: {ok_text}; font-weight: 600; }}
.ag-status-warn {{ color: {warn_text}; font-weight: 600; }}
.ag-status-crit {{ color: {crit_text}; font-weight: 600; }}
.ag-status-muted {{ color: {fg_muted}; font-weight: 600; }}

.ag-popup-footer {{
    padding-top: 7px;
    margin-top: 2px;
    border-top: 1px solid {border_soft};
}}

.ag-sidebar {{
    background-color: {sidebar_bg};
    {card_sheen}
    border-right: 1px solid {rim_side};
    padding: 16px 12px;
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
    border-radius: 10px;
    color: {fg_sec};
    padding: 8px 12px;
    font-size: 12.5px;
    font-weight: 600;
    box-shadow: none;
}}

button.ag-nav-btn:hover {{
    background-color: {hex_to_rgba_css(fg, 0.07)};
    color: {fg};
}}

button.ag-nav-btn-active {{
    background-color: {nav_active_bg};
    {btn_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {nav_active_rim};
    border-right: 1px solid {nav_active_rim};
    border-bottom: 1px solid {hex_to_rgba_css('#000000', 0.25)};
    color: {accent_fg};
    box-shadow: 0 3px 10px {hex_to_rgba_css(accent, 0.35)};
}}

.ag-main-pane {{
    background-color: {root_pane_bg};
    padding: 18px 22px;
}}

.ag-page-title {{
    font-size: 20px;
    font-weight: 700;
    color: {fg};
}}

.ag-section-title {{
    font-size: 13.5px;
    font-weight: 700;
    color: {fg};
}}

.ag-subtitle {{
    font-size: 11.5px;
    color: {fg_sec};
}}

.ag-muted {{
    font-size: 10.5px;
    color: {fg_muted};
}}

.ag-best-strip {{
    background-color: {card_best_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border-right: 1px solid {best_border};
    border-bottom: 1px solid {rim_bot};
    border-left: 3px solid {ring};
    border-radius: 12px;
    padding: 9px 14px;
    margin-bottom: 10px;
    {card_shadow}
}}

.ag-card {{
    background-color: {card_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 14px;
    padding: 12px 14px;
    {card_shadow}
}}

.ag-card-best {{
    background-color: {card_best_bg};
    border-top-color: {hex_to_rgba_css('#ffffff', 0.32 if not is_light else 0.95)};
    border-right-color: {best_border};
    border-left: 3px solid {ring};
}}

.ag-card-selected {{
    border-color: {ring};
    box-shadow: 0 0 0 1px {best_border}, 0 8px 24px rgba(0,0,0,0.28);
}}

.ag-card-err {{
    background-color: {bg_err_card};
    border-color: {hex_to_rgba_css(crit, 0.42)};
}}

.ag-reset-box {{
    background-color: {hex_to_rgba_css(bg_root, 0.46 if liquid_glass else 1.0)};
    border-top: 1px solid {rim_side};
    border-left: 1px solid {border_soft};
    border-right: 1px solid {border_soft};
    border-bottom: 1px solid {rim_bot};
    border-radius: 10px;
    padding: 8px 12px;
}}

.ag-detail-pane {{
    background-color: {sidebar_bg};
    {card_sheen}
    border-left: 1px solid {rim_side};
    padding: 16px;
}}

.ag-settings-card {{
    background-color: {card_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 15px;
    padding: 16px 18px;
    margin-bottom: 14px;
    {card_shadow}
}}

/* Galeria de medidores (popup grande e redimensionavel) */
.ag-gallery-sidebar {{
    background-color: {sidebar_bg};
    {card_sheen}
    border-right: 1px solid {rim_side};
    padding: 14px 10px;
}}

.ag-gallery-toolbar {{
    background-color: {dock_bg};
    {card_sheen}
    border-bottom: 1px solid {rim_side};
    padding: 12px 18px;
}}

.ag-gallery-dock {{
    background-color: {dock_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    padding: 12px 20px;
}}

.ag-gallery-stage {{
    background-color: {hex_to_rgba_css(bg_root, 0.50 if liquid_glass else 1.0)};
    border-radius: 10px;
    border-top: 1px solid {border_soft};
    border-bottom: 1px solid {rim_side};
    padding: 10px 8px;
}}

button.ag-style-card {{
    background-color: {tile_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 13px;
    padding: 11px 12px;
    color: {fg};
    box-shadow: none;
}}

button.ag-style-card:hover {{
    background-color: {card_hover_bg};
    border-top-color: {hex_to_rgba_css('#ffffff', 0.34 if not is_light else 0.95)};
    border-left-color: {border_std};
    border-right-color: {border_std};
}}

button.ag-style-card-active {{
    background-color: {card_best_bg};
    border: 1.5px solid {ring};
    box-shadow: 0 0 0 1px {best_border}, 0 6px 18px {hex_to_rgba_css(ring, 0.18)};
}}

button.ag-cat-btn {{
    background-image: none;
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    color: {fg_sec};
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 500;
    box-shadow: none;
}}

button.ag-cat-btn:hover {{
    background-color: {hex_to_rgba_css(fg, 0.06)};
    color: {fg};
}}

button.ag-cat-btn-active {{
    background-color: {hex_to_rgba_css(ring, 0.16)};
    border-top: 1px solid {rim_top};
    border-left: 1px solid {best_border};
    border-right: 1px solid {best_border};
    border-bottom: 1px solid {hex_to_rgba_css(ring, 0.28)};
    color: {fg};
    font-weight: 700;
}}

.ag-chip {{
    border-radius: 999px;
    padding: 2px 9px;
    min-height: 18px;
    font-size: 10.5px;
    font-weight: 600;
    background-color: {ctrl_bg};
    color: {fg_sec};
    border: 1px solid {border_soft};
}}

.ag-chip-ok {{ background-color: {ok_bg}; color: {ok_text}; border-color: {hex_to_rgba_css(ok, 0.35)}; }}
.ag-chip-warn {{ background-color: {warn_bg}; color: {warn_text}; border-color: {hex_to_rgba_css(warn, 0.35)}; }}
.ag-chip-err {{ background-color: {crit_bg}; color: {crit_text}; border-color: {hex_to_rgba_css(crit, 0.35)}; }}
.ag-chip-best {{ background-color: {best_chip_bg}; color: {best_chip_fg}; border-color: {best_border}; }}
.ag-chip-plan {{ background-color: {ctrl_bg}; color: {fg}; border-color: {border_std}; }}

button.ag-filter-chip {{
    background-color: {card_bg};
    {btn_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 999px;
    color: {fg_sec};
    padding: 4px 12px;
    font-size: 11.5px;
    font-weight: 600;
    box-shadow: none;
}}

button.ag-filter-chip:hover {{
    background-color: {card_hover_bg};
    color: {fg};
}}

button.ag-filter-chip-active {{
    background-color: {nav_active_bg};
    {btn_sheen}
    border-top-color: {rim_top};
    border-color: {ring};
    color: {accent_fg};
}}

.ag-banner {{
    background-color: {banner_bg};
    {card_sheen}
    border-top: 1px solid {rim_top};
    border: 1px solid {best_border};
    border-radius: 12px;
    padding: 8px 12px;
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
    background-color: {ctrl_bg};
    {btn_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 10px;
    color: {fg};
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    box-shadow: none;
}}

button.ag-btn:hover {{
    background-color: {card_hover_bg};
    border-top-color: {hex_to_rgba_css('#ffffff', 0.34 if not is_light else 0.95)};
}}

button.ag-btn-primary {{
    background-color: {nav_active_bg};
    {btn_sheen}
    border-top: 1px solid {hex_to_rgba_css('#ffffff', 0.38)};
    border-left-color: {nav_active_rim};
    border-right-color: {nav_active_rim};
    border-bottom-color: {hex_to_rgba_css('#000000', 0.25)};
    color: {accent_fg};
    box-shadow: 0 3px 12px {hex_to_rgba_css(accent, 0.34)};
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
    padding: 4px 10px;
    font-size: 11px;
    border-radius: 8px;
}}

button.ag-btn-icon {{
    padding: 3px;
    min-width: 28px;
    min-height: 28px;
    border-radius: 8px;
}}

button.ag-btn-ghost {{
    background-image: none;
    background-color: transparent;
    border-color: transparent;
    color: {fg_sec};
    padding: 4px 8px;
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
    background-color: {ctrl_bg};
    border: 1px solid {border_std};
    color: {fg_sec};
}}

button.ag-link-btn {{
    background-image: none;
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
    background-color: {ctrl_bg};
    {card_sheen}
    border-top: 1px solid {rim_side};
    border-left: 1px solid {border_soft};
    border-right: 1px solid {border_soft};
    border-bottom: 1px solid {rim_top};
    border-radius: 10px;
    color: {fg};
    padding: 5px 10px;
    min-height: 30px;
    font-size: 12.5px;
}}

combobox button.combo {{
    background-color: {ctrl_bg};
    {btn_sheen}
    border-top: 1px solid {rim_top};
    border-left: 1px solid {rim_side};
    border-right: 1px solid {rim_side};
    border-bottom: 1px solid {rim_bot};
    border-radius: 9px;
    color: {fg};
    padding: 4px 10px;
    min-height: 28px;
    font-size: 12px;
    box-shadow: none;
}}

button.ag-btn:focus,
button.ag-nav-btn:focus,
button.ag-style-card:focus,
button.ag-cat-btn:focus,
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
    letter-spacing: 0.35px;
}}

.ag-model-row {{
    font-size: 11px;
    color: {fg};
    padding: 2px 0;
}}

.ag-empty {{
    background-color: {card_bg};
    border: 1px dashed {border_std};
    border-radius: 14px;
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

    def __init__(self, theme_id: str = "antigravity-slate", mode: str = "system", liquid_glass: bool = True):
        self.catalog = load_themes_catalog()
        self.theme_id = theme_id
        self.mode = mode if mode in VALID_MODES else "system"
        self.liquid_glass = bool(liquid_glass)
        self.palette: Dict[str, str] = {}
        self.variant = "dark"
        self._provider: Optional[Gtk.CssProvider] = None
        self._portal_sub_id: int = 0
        self._on_change_callbacks: List[Any] = []
        self.apply(self.theme_id, self.mode, liquid_glass=self.liquid_glass)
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
                GLib.idle_add(lambda: self.apply(self.theme_id, self.mode, liquid_glass=self.liquid_glass))
        except Exception:
            pass

    def apply(self, theme_id: str, mode: str, *, liquid_glass: Optional[bool] = None) -> Tuple[Dict[str, str], str]:
        self.theme_id = theme_id
        self.mode = mode if mode in VALID_MODES else "system"
        if liquid_glass is not None:
            self.liquid_glass = bool(liquid_glass)
        pal, variant = resolve_palette(self.catalog, self.theme_id, self.mode)
        self.palette = pal
        self.variant = variant

        css = build_gtk_css(pal, variant, liquid_glass=self.liquid_glass).encode("utf-8")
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
        self.apply(self.theme_id, nxt, liquid_glass=self.liquid_glass)
        return nxt
