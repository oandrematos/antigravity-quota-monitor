"""Duas UIs distintas (Popup compacto + Janela redimensionável) conforme DESIGN_V2.md."""

from __future__ import annotations

import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from . import autostart, charts, constants, store, themes, tray, updater

INTERVAL_OPTIONS = (
    (60, "1 min"),
    (120, "2 min"),
    (180, "3 min"),
    (300, "5 min"),
)

SORT_OPTIONS = (
    ("best_quota", "Mais cota livre"),
    ("gemini_5h", "Gemini 5h"),
    ("claude_gpt_5h", "Claude / GPT 5h"),
    ("reset_5h", "Reset 5h mais proximo"),
    ("reset_weekly", "Reset semanal mais proximo"),
    ("next_reset", "Reset mais proximo (geral)"),
    ("email", "Nome (A-Z)"),
)

MODE_OPTIONS = (
    ("light", "Claro"),
    ("dark", "Escuro"),
    ("system", "Seguir sistema"),
)

FILTER_OPTIONS = (
    ("all", "Todas"),
    ("ok", "OK"),
    ("cache", "Cache"),
    ("no_quota", "Sem cota"),
    ("relogin", "Relogar"),
)

_css_loaded = False


def ensure_css_loaded() -> None:
    global _css_loaded
    if _css_loaded:
        return
    css_path = Path(__file__).resolve().parent / "style.css"
    if css_path.exists():
        provider = Gtk.CssProvider()
        provider.load_from_path(str(css_path))
        screen = Gdk.Screen.get_default()
        if screen is not None:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
    _css_loaded = True


def _enable_rgba_visual(win: Gtk.Window) -> None:
    """Ativa canal alfa real no GTK3 quando o compositor suporta (Liquid Glass Linux)."""
    try:
        screen = win.get_screen()
        if screen is not None and screen.is_composited():
            visual = screen.get_rgba_visual()
            if visual is not None:
                win.set_visual(visual)
                win.set_app_paintable(True)
    except Exception:
        pass


def _norm_text(s: str) -> str:
    import unicodedata

    return "".join(
        ch for ch in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(ch)
    )


class MeterGalleryWindow(Gtk.Window):
    """Janela popup grande e redimensionavel para escolher entre os 200 estilos de medidor."""

    def __init__(
        self,
        parent: Optional[Gtk.Window],
        *,
        target: str,
        current_style: str,
        favorite_styles: List[str],
        recent_styles: List[str],
        on_apply: Callable[[str, str], None],
        on_favorites_change: Callable[[List[str]], None],
    ):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._target = target
        self._selected = current_style
        self._favs = list(favorite_styles)
        self._recs = list(recent_styles)
        self._on_apply = on_apply
        self._on_favorites_change = on_favorites_change
        self._category = "all"
        self._layout = "all"
        self._search = ""
        self._cat_btns: Dict[str, Gtk.Button] = {}
        self._lay_btns: Dict[str, Gtk.Button] = {}
        self._tile_btns: Dict[str, Gtk.Button] = {}

        target_lbl = {
            "same": "Janela e Bandeja",
            "tray": "Popup da Bandeja",
            "win": "Janela Principal",
        }.get(target, "Medidores")
        self.set_title(f"Galeria de Medidores ({len(constants.CHART_STYLES)}) — {target_lbl}")
        self.set_default_size(1240, 780)
        self.set_size_request(800, 540)
        self.set_resizable(True)
        self.set_position(Gtk.WindowPosition.CENTER_ON_PARENT if parent is not None else Gtk.WindowPosition.CENTER)
        if parent is not None:
            self.set_transient_for(parent)
        self.set_icon(tray.render_tray_pixbuf("ok", 0.85, 64))
        self.get_style_context().add_class("ag-gallery-window")

        self.connect("key-press-event", self._on_key_press)
        self._build_ui()
        self._populate_tiles()
        self._refresh_dock()
        self.show_all()

    def _on_key_press(self, _w: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()
            return True
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not isinstance(self.get_focus(), Gtk.Entry):
            self._commit_and_close()
            return True
        return False

    def _filtered_entries(self) -> List[Tuple[str, str, str]]:
        q = _norm_text(self._search)
        favs = set(self._favs)
        recs = set(self._recs)
        recmd = set(constants.RECOMMENDED_CHART_STYLES)
        out: List[Tuple[str, str, str]] = []
        for key, title, desc in constants.CHART_STYLES:
            if self._category == "fav" and key not in favs:
                continue
            if self._category == "recent" and key not in recs:
                continue
            if self._category == "recommended" and key not in recmd:
                continue
            if self._category not in ("all", "fav", "recent", "recommended") and constants.CHART_STYLE_CATEGORY.get(key) != self._category:
                continue
            if self._layout != "all" and constants.CHART_STYLE_LAYOUT.get(key) != self._layout:
                continue
            if q:
                hay = _norm_text(f"{key} {title} {desc} {constants.CHART_STYLE_CATEGORY.get(key, '')}")
                if q not in hay:
                    continue
            out.append((key, title, desc))
        return out

    def _build_ui(self) -> None:
        outer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(outer)

        # Sidebar vertical limpa de categorias
        side_scroll = Gtk.ScrolledWindow()
        side_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        side_scroll.set_size_request(224, -1)
        side_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        side_box.get_style_context().add_class("ag-gallery-sidebar")

        side_title = Gtk.Label(label="COLECOES", xalign=0)
        side_title.get_style_context().add_class("ag-group-title")
        side_title.set_margin_start(8)
        side_title.set_margin_bottom(4)
        side_box.pack_start(side_title, False, False, 0)

        def _add_cat(ckey: str, label: str, count: int) -> None:
            btn = Gtk.Button()
            btn.get_style_context().add_class("ag-cat-btn")
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            ll = Gtk.Label(label=label, xalign=0)
            ll.set_ellipsize(Pango.EllipsizeMode.END)
            cl = Gtk.Label(label=str(count), xalign=1)
            cl.get_style_context().add_class("ag-muted")
            row.pack_start(ll, True, True, 0)
            row.pack_end(cl, False, False, 0)
            btn.add(row)
            btn.connect("clicked", lambda _b, k=ckey: self._pick_category(k))
            side_box.pack_start(btn, False, False, 0)
            self._cat_btns[ckey] = btn

        _add_cat("all", "Todos", len(constants.CHART_STYLES))
        _add_cat("recommended", "Recomendados", len(constants.RECOMMENDED_CHART_STYLES))
        _add_cat("fav", "Favoritos", len(self._favs))
        _add_cat("recent", "Recentes", len(self._recs))

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(8)
        sep.set_margin_bottom(8)
        side_box.pack_start(sep, False, False, 0)

        cat_title = Gtk.Label(label="CATEGORIAS", xalign=0)
        cat_title.get_style_context().add_class("ag-group-title")
        cat_title.set_margin_start(8)
        cat_title.set_margin_bottom(4)
        side_box.pack_start(cat_title, False, False, 0)

        for ckey, clabel in constants.CHART_CATEGORIES:
            if ckey == "all":
                continue
            cnt = sum(1 for k, _, _ in constants.CHART_STYLES if constants.CHART_STYLE_CATEGORY.get(k) == ckey)
            _add_cat(ckey, clabel, cnt)

        side_scroll.add(side_box)
        outer.pack_start(side_scroll, False, False, 0)

        # Area principal (toolbar + FlowBox responsivo + dock de preview)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer.pack_start(right, True, True, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        toolbar.get_style_context().add_class("ag-gallery-toolbar")

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Buscar por nome, ID ou tema (ex.: aviao, rpg, saturno)...")
        self._search_entry.get_style_context().add_class("ag-search")
        self._search_entry.connect("search-changed", self._on_search_changed)
        toolbar.pack_start(self._search_entry, True, True, 0)

        for lkey, llabel in (("all", "Todos"), ("side", "Compactos"), ("row", "Linhas")):
            lb = Gtk.Button(label=llabel)
            lb.get_style_context().add_class("ag-filter-chip")
            lb.connect("clicked", lambda _b, k=lkey: self._pick_layout(k))
            toolbar.pack_start(lb, False, False, 0)
            self._lay_btns[lkey] = lb

        b_rand = Gtk.Button(label="Aleatorio")
        b_rand.get_style_context().add_class("ag-btn")
        b_rand.get_style_context().add_class("ag-btn-small")
        b_rand.connect("clicked", lambda _b: self._pick_random())
        toolbar.pack_start(b_rand, False, False, 0)

        self._count_lbl = Gtk.Label(label="", xalign=1)
        self._count_lbl.get_style_context().add_class("ag-compact-sub")
        toolbar.pack_end(self._count_lbl, False, False, 2)
        right.pack_start(toolbar, False, False, 0)

        # Grid responsivo que redistribui tiles ao redimensionar a janela
        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroll.get_style_context().add_class("ag-scroll")
        self._flow = Gtk.FlowBox()
        self._flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self._flow.set_homogeneous(True)
        self._flow.set_row_spacing(12)
        self._flow.set_column_spacing(12)
        self._flow.set_min_children_per_line(2)
        self._flow.set_max_children_per_line(8)
        self._flow.set_margin_start(18)
        self._flow.set_margin_end(18)
        self._flow.set_margin_top(16)
        self._flow.set_margin_bottom(16)
        self._flow.set_valign(Gtk.Align.START)
        self._scroll.add(self._flow)
        right.pack_start(self._scroll, True, True, 0)

        # Dock inferior com preview grande dos 4 estados + Aplicar
        dock = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        dock.get_style_context().add_class("ag-gallery-dock")

        self._dock_preview = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._dock_preview.set_valign(Gtk.Align.CENTER)
        dock.pack_start(self._dock_preview, False, False, 0)

        info_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        info_col.set_valign(Gtk.Align.CENTER)
        self._dock_title = Gtk.Label(label="", xalign=0)
        self._dock_title.get_style_context().add_class("ag-section-title")
        self._dock_meta = Gtk.Label(label="", xalign=0)
        self._dock_meta.get_style_context().add_class("ag-subtitle")
        self._dock_meta.set_ellipsize(Pango.EllipsizeMode.END)
        info_col.pack_start(self._dock_title, False, False, 0)
        info_col.pack_start(self._dock_meta, False, False, 0)
        dock.pack_start(info_col, True, True, 0)

        self._dock_fav_btn = Gtk.Button(label="☆ Favoritar")
        self._dock_fav_btn.get_style_context().add_class("ag-btn")
        self._dock_fav_btn.set_valign(Gtk.Align.CENTER)
        self._dock_fav_btn.connect("clicked", lambda _b: self._toggle_fav())
        dock.pack_start(self._dock_fav_btn, False, False, 0)

        b_cancel = Gtk.Button(label="Fechar")
        b_cancel.get_style_context().add_class("ag-btn")
        b_cancel.set_valign(Gtk.Align.CENTER)
        b_cancel.connect("clicked", lambda _b: self.destroy())
        dock.pack_start(b_cancel, False, False, 0)

        b_apply = Gtk.Button(label="Aplicar estilo")
        b_apply.get_style_context().add_class("ag-btn")
        b_apply.get_style_context().add_class("ag-btn-primary")
        b_apply.set_valign(Gtk.Align.CENTER)
        b_apply.connect("clicked", lambda _b: self._commit_and_close())
        dock.pack_start(b_apply, False, False, 0)
        right.pack_start(dock, False, False, 0)

        self._sync_sidebar_and_layout()

    def _sync_sidebar_and_layout(self) -> None:
        for ck, btn in self._cat_btns.items():
            ctx = btn.get_style_context()
            if ck == self._category:
                ctx.add_class("ag-cat-btn-active")
            else:
                ctx.remove_class("ag-cat-btn-active")
        for lk, btn in self._lay_btns.items():
            ctx = btn.get_style_context()
            if lk == self._layout:
                ctx.add_class("ag-filter-chip-active")
            else:
                ctx.remove_class("ag-filter-chip-active")

    def _update_tile_selection(self) -> None:
        for k, btn in self._tile_btns.items():
            ctx = btn.get_style_context()
            if k == self._selected:
                ctx.add_class("ag-style-card-active")
            else:
                ctx.remove_class("ag-style-card-active")

    def _populate_tiles(self) -> None:
        for child in self._flow.get_children():
            self._flow.remove(child)
        self._tile_btns.clear()

        entries = self._filtered_entries()
        self._count_lbl.set_text(f"{len(entries)} estilos")
        favs = set(self._favs)

        if not entries:
            empty = Gtk.Label(label="Nenhum estilo encontrado para esse filtro.")
            empty.get_style_context().add_class("ag-muted")
            empty.set_margin_top(32)
            self._flow.add(empty)
            self._flow.show_all()
            return

        for key, title, desc in entries:
            btn = Gtk.Button()
            btn.get_style_context().add_class("ag-style-card")
            btn.set_size_request(214, 138)
            btn.set_tooltip_text(f"{title} — {desc} (duplo clique aplica)")

            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)

            stage = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            stage.get_style_context().add_class("ag-gallery-stage")
            stage.set_halign(Gtk.Align.FILL)
            prev_w = charts.build_style_preview_widget(key)
            prev_w.set_halign(Gtk.Align.CENTER)
            prev_w.set_valign(Gtk.Align.CENTER)
            stage.pack_start(prev_w, True, False, 0)
            inner.pack_start(stage, True, True, 0)

            meta_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            tl = Gtk.Label(label=title, xalign=0)
            tl.get_style_context().add_class("ag-compact-name")
            tl.set_ellipsize(Pango.EllipsizeMode.END)
            title_row.pack_start(tl, True, True, 0)
            if key in favs:
                st = Gtk.Label(label="★", xalign=1)
                st.get_style_context().add_class("ag-status-warn")
                title_row.pack_end(st, False, False, 0)
            dl = Gtk.Label(label=desc, xalign=0)
            dl.get_style_context().add_class("ag-muted")
            dl.set_ellipsize(Pango.EllipsizeMode.END)
            meta_box.pack_start(title_row, False, False, 0)
            meta_box.pack_start(dl, False, False, 0)
            inner.pack_start(meta_box, False, False, 0)

            btn.add(inner)
            btn.connect("clicked", lambda _b, k=key: self._select_style(k))
            btn.connect("button-press-event", self._on_tile_button_press, key)
            self._flow.add(btn)
            self._tile_btns[key] = btn

        self._update_tile_selection()
        self._flow.show_all()

    def _on_tile_button_press(self, _w: Gtk.Widget, event: Gdk.EventButton, key: str) -> bool:
        if event.type == Gdk.EventType._2BUTTON_PRESS and event.button == 1:
            self._selected = key
            self._commit_and_close()
            return True
        return False

    def _refresh_dock(self) -> None:
        names = {k: (t, d) for k, t, d in constants.CHART_STYLES}
        cat_names = dict(constants.CHART_CATEGORIES)
        title, desc = names.get(self._selected, (self._selected, ""))
        cat_id = constants.CHART_STYLE_CATEGORY.get(self._selected, "")
        cat_label = cat_names.get(cat_id, cat_id)
        lay = "Linha" if constants.CHART_STYLE_LAYOUT.get(self._selected) == "row" else "Compacto 44px"
        self._dock_title.set_text(title)
        self._dock_meta.set_text(f"{desc}  ·  {cat_label}  ·  {lay}")
        self._dock_fav_btn.set_label("★ Favorito" if self._selected in self._favs else "☆ Favoritar")
        _clear_box(self._dock_preview)
        sample = [
            ("5h", 78.0, "2h14", "78% OK"),
            ("Sem", 34.0, "3d05", "34% Alerta"),
            ("Crit", 12.0, "18m", "12% Critico"),
            ("Off", None, "", "Sem leitura"),
        ]
        self._dock_preview.pack_start(
            charts.build_group_widget(self._selected, sample, compact=False),
            False,
            False,
            0,
        )
        self._dock_preview.show_all()

    def _select_style(self, key: str) -> None:
        self._selected = key
        self._update_tile_selection()
        self._refresh_dock()

    def _pick_category(self, ckey: str) -> None:
        self._category = ckey
        self._sync_sidebar_and_layout()
        self._populate_tiles()

    def _pick_layout(self, lkey: str) -> None:
        self._layout = lkey
        self._sync_sidebar_and_layout()
        self._populate_tiles()

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._search = entry.get_text().strip()
        self._populate_tiles()

    def _pick_random(self) -> None:
        import random

        entries = self._filtered_entries()
        if not entries:
            return
        self._select_style(random.choice(entries)[0])

    def _toggle_fav(self) -> None:
        if self._selected in self._favs:
            self._favs.remove(self._selected)
        else:
            self._favs.insert(0, self._selected)
        self._on_favorites_change(list(self._favs))
        if "fav" in self._cat_btns:
            row = self._cat_btns["fav"].get_child()
            if isinstance(row, Gtk.Box):
                children = row.get_children()
                if len(children) >= 2 and isinstance(children[1], Gtk.Label):
                    children[1].set_text(str(len(self._favs)))
        self._populate_tiles()
        self._refresh_dock()

    def _commit_and_close(self) -> None:
        self._on_apply(self._target, self._selected)
        self.destroy()


def format_reset_short(reset_iso: Optional[str]) -> str:
    if not reset_iso:
        return ""
    ts = store.parse_iso_timestamp(reset_iso)
    if ts is None:
        return ""
    diff = int(ts - time.time())
    if diff <= 0:
        return "agora"
    if diff < 3600:
        return f"{max(1, diff // 60)}m"
    if diff < 86400:
        return f"{diff // 3600}h{(diff % 3600) // 60:02d}"
    return f"{diff // 86400}d{(diff % 86400) // 3600:02d}h"


def format_reset_full(reset_iso: Optional[str]) -> str:
    if not reset_iso:
        return "Sem reset"
    ts = store.parse_iso_timestamp(reset_iso)
    if ts is None:
        return "N/D"
    now = time.time()
    diff = int(ts - now)
    local_dt = datetime.fromtimestamp(ts)
    clock = local_dt.strftime("%H:%M") if local_dt.date() == datetime.fromtimestamp(now).date() else local_dt.strftime("%d/%m %H:%M")
    if diff <= 0:
        return f"agora ({clock})"
    return f"em {format_reset_short(reset_iso)} ({clock})"


def format_short_time(iso_str: Optional[str]) -> str:
    if not iso_str:
        return "N/D"
    ts = store.parse_iso_timestamp(iso_str)
    if ts is None:
        return "N/D"
    dt = datetime.fromtimestamp(ts)
    return dt.strftime("%H:%M") if dt.date() == datetime.now().date() else dt.strftime("%d/%m %H:%M")


def short_email_name(acc: Dict[str, Any]) -> str:
    label = str(acc.get("label") or "").strip()
    if label:
        return label
    email = str(acc.get("email") or "")
    return email.split("@", 1)[0] if "@" in email else email


def short_plan_name(plan: Optional[str], tier: Optional[str] = None) -> str:
    if not plan and not tier:
        return ""
    low = (plan or "").lower()
    tlow = (tier or "").lower()
    if "codex" in tlow or "chatgpt" in low:
        if "plus" in low or "plus" in tlow:
            return "Plus"
        if "pro" in low or "pro" in tlow:
            return "Pro"
        if "team" in low or "team" in tlow:
            return "Team"
        return "Codex"
    if "ultra" in low or "ultra" in tlow:
        return "Ultra"
    if "pro" in low or "g1-pro" in tlow:
        return "Pro"
    if "plus" in low or "g1-plus" in tlow:
        return "Plus"
    if "free" in low or "free-tier" in tlow:
        return "Free"
    if "starter" in low:
        return "Starter"
    if "standard" in low:
        return "Std"
    return (plan or tier or "").strip()[:12]


def _family_role_label(role: Optional[str]) -> str:
    if role == "owner":
        return "Titular"
    if role == "member":
        return "Familia"
    return ""


def _trial_chip_info(acc: Dict[str, Any]) -> Optional[Tuple[str, str]]:
    if not acc.get("is_trial"):
        return None
    days = acc.get("trial_days_left")
    if days is None:
        return ("Trial", "ag-chip-warn")
    if int(days) < 0:
        return ("Trial venc.", "ag-chip-err")
    if int(days) == 0:
        return ("Trial hoje", "ag-chip-err")
    if int(days) <= 7:
        return (f"Trial {int(days)}d", "ag-chip-warn")
    return (f"Trial {int(days)}d", "ag-chip-plan")


def status_info(acc: Dict[str, Any]) -> Tuple[str, str, str]:
    """Retorna (texto_curto, classe_texto, classe_chip)."""
    status = acc.get("status", "pending")
    is_stale = bool(acc.get("is_stale"))
    if status == "ok":
        if acc.get("data_source") == "fetchAvailableModels":
            return ("Modelo", "ag-status-muted", "ag-chip-plan")
        return ("OK", "ag-status-ok", "ag-chip-ok")
    if status == "needs_relogin":
        return ("Relogar", "ag-status-crit", "ag-chip-err")
    if status == "no_quota":
        return ("Sem cota", "ag-status-warn", "ag-chip-warn")
    if status == "rate_limited":
        return ("429" if not is_stale else "Cache", "ag-status-warn", "ag-chip-warn")
    if status == "network_error":
        return ("Cache" if is_stale else "Offline", "ag-status-warn", "ag-chip-warn")
    if status == "location_unsupported":
        return ("Regiao", "ag-status-crit", "ag-chip-err")
    if status == "pending":
        return ("Coletando", "ag-status-muted", "ag-chip")
    return ("Erro", "ag-status-crit", "ag-chip-err")


def _summarize_models_for_popup(models: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Agrupa variantes de thinking level (Low/Medium/High/XHigh) para mostrar todas as familias no popup."""
    import re

    suffix_re = re.compile(r"\s*\((?:low|medium|high|xhigh|extra high)\)\s*$", re.IGNORECASE)
    grouped: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for m in models:
        raw_name = str(m.get("display_name") or m.get("model_id") or "").strip()
        if not raw_name:
            continue
        base = suffix_re.sub("", raw_name).strip() or raw_name
        pct = m.get("remaining_pct")
        if base not in grouped:
            grouped[base] = {"display_name": base, "remaining_pct": pct, "variants": 1}
            order.append(base)
        else:
            grouped[base]["variants"] += 1
            cur = grouped[base]["remaining_pct"]
            if pct is not None and (cur is None or float(pct) < float(cur)):
                grouped[base]["remaining_pct"] = pct
    return [grouped[k] for k in order]


def _extract_group_metrics(
    group: Dict[str, Any],
    *,
    show_argon: bool = True,
    compact: bool = True,
    table_mode: bool = False,
) -> List[Tuple[str, Optional[float], str, str]]:
    """Extrai metricas (rotulo_curto, pct, reset_curto, tooltip) de um grupo."""
    def _pack(slot_key: str, short_lbl: str, full_lbl: str) -> Tuple[str, Optional[float], str, str]:
        win = group.get(slot_key)
        if not isinstance(win, dict):
            return (short_lbl, None, "", f"{full_lbl}: sem dados")
        pct = win.get("remaining_pct")
        pct_f = float(pct) if pct is not None else None
        rst_iso = win.get("reset_time")
        rst_s = format_reset_short(rst_iso)
        tip = f"{full_lbl}: {charts.fmt_pct(pct_f)} | Reset: {format_reset_full(rst_iso)}"
        return (short_lbl, pct_f, rst_s, tip)

    items = [
        _pack("window_5h", "5h", "5 horas"),
        _pack("window_weekly", "Sem", "Semanal"),
    ]
    if show_argon and not table_mode and isinstance(group.get("argon_weekly"), dict):
        items.append(_pack("argon_weekly", "Arg" if compact else "Argon", "Argon Semanal"))
    return items


_SHORT_SORT_LABELS = {
    "best_quota": "Livre",
    "gemini_5h": "Gem 5h",
    "claude_gpt_5h": "Claude 5h",
    "reset_5h": "Reset 5h",
    "reset_weekly": "Reset sem",
    "next_reset": "Reset ger",
    "email": "A-Z",
}


def _find_active_local_account(accounts: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Retorna a conta Google ativa localmente (ou fallback para Codex ativa)."""
    for acc in accounts:
        if acc.get("is_active_local") and acc.get("provider", "google") == "google":
            return acc
    for acc in accounts:
        if acc.get("is_active_local"):
            return acc
    return None


def _earliest_reset_for_account(acc: Dict[str, Any], sort_by: str = "best_quota") -> str:
    """Padrao: tempo restante para o reset semanal do Gemini (ou Codex para contas Codex).

    Quando sort_by == 'reset_5h', mostra o reset de 5h do Gemini (ou Codex).
    """
    groups = acc.get("groups") or {}
    grp_key = "codex" if acc.get("provider") == "codex" else "gemini"
    grp = groups.get(grp_key) or {}
    wkey = "window_5h" if sort_by == "reset_5h" else "window_weekly"
    win = grp.get(wkey)
    if isinstance(win, dict) and win.get("reset_time"):
        return format_reset_short(win["reset_time"])
    return ""


def _clear_box(container: Gtk.Container) -> None:
    for child in container.get_children():
        container.remove(child)


def _make_icon_button(icon_name: str, tooltip: str, css_extra: str = "") -> Gtk.Button:
    btn = Gtk.Button()
    img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.BUTTON)
    btn.set_image(img)
    btn.set_always_show_image(True)
    ctx = btn.get_style_context()
    ctx.add_class("ag-btn")
    ctx.add_class("ag-btn-icon")
    if css_extra:
        ctx.add_class(css_extra)
    btn.set_tooltip_text(tooltip)
    btn.get_accessible().set_name(tooltip)
    return btn


def _make_chip(text: str, css_class: str = "") -> Gtk.Label:
    lbl = Gtk.Label(label=text)
    lbl.set_valign(Gtk.Align.CENTER)
    lbl.set_halign(Gtk.Align.CENTER)
    ctx = lbl.get_style_context()
    ctx.add_class("ag-chip")
    if css_class:
        ctx.add_class(css_class)
    return lbl


def open_path_in_desktop(path: Path) -> None:
    try:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


class CompactTrayPopup(Gtk.Window):
    """UI 1: Popup compacto do system tray (460x600px, 7 a 11 contas sem rolar)."""

    def __init__(
        self,
        *,
        on_refresh: Callable[[], None],
        on_refresh_one: Callable[[str], None],
        on_open_main: Callable[[str], None],
        on_add_account: Callable[[Optional[str]], None],
        on_cycle_mode: Callable[[], None],
        on_quit: Callable[[], None],
        initial_settings: Dict[str, Any],
        on_sort_change: Optional[Callable[[str], None]] = None,
        on_refresh_active: Optional[Callable[[], None]] = None,
        demo_mode: bool = False,
    ):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.on_refresh = on_refresh
        self.on_refresh_one = on_refresh_one
        self.on_open_main = on_open_main
        self.on_add_account = on_add_account
        self.on_cycle_mode = on_cycle_mode
        self.on_quit = on_quit
        self.on_sort_change = on_sort_change
        self.on_refresh_active = on_refresh_active
        self.demo_mode = demo_mode

        self._settings = dict(initial_settings)
        self._payload: Optional[Dict[str, Any]] = None
        self._expanded: set[str] = set()
        self._busy = False

        self.set_title(constants.APP_NAME + (" (Demo Popup)" if demo_mode else " (Compacto)"))
        self.set_default_size(460, 560)
        self.set_resizable(False)
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_icon(tray.render_tray_pixbuf("ok", 0.85, 64))
        self.get_style_context().add_class("ag-popup")
        _enable_rgba_visual(self)

        self.connect("delete-event", lambda _w, _e: (self.hide(), True)[1])
        self.connect("key-press-event", self._on_key_press)

        self._build_ui()
        GLib.timeout_add_seconds(30, self._on_tick)

    def _build_ui(self) -> None:
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.get_style_context().add_class("ag-popup-root")
        self.add(root)

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        header.get_style_context().add_class("ag-popup-header")

        row1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        icon_img = Gtk.Image.new_from_pixbuf(tray.render_tray_pixbuf("ok", 0.85, 22))
        row1.pack_start(icon_img, False, False, 0)

        title = Gtk.Label(label="Antigravity Cotas", xalign=0)
        title.get_style_context().add_class("ag-popup-title")
        row1.pack_start(title, True, True, 0)

        btn_hide = _make_icon_button("window-minimize-symbolic", "Recolher para a bandeja", "ag-btn-ghost")
        btn_hide.connect("clicked", lambda _b: self.hide())
        row1.pack_end(btn_hide, False, False, 0)

        btn_expand = _make_icon_button("window-maximize-symbolic", "Abrir painel completo", "ag-btn-ghost")
        btn_expand.connect("clicked", lambda _b: self._open_main_and_hide("accounts"))
        row1.pack_end(btn_expand, False, False, 0)

        self._refresh_btn = _make_icon_button("view-refresh-symbolic", "Atualizar cotas agora", "ag-btn-ghost")
        self._refresh_btn.set_sensitive(not self.demo_mode)
        self._refresh_btn.connect("clicked", lambda _b: self.on_refresh())
        row1.pack_end(self._refresh_btn, False, False, 0)

        self._mode_btn = _make_icon_button("weather-clear-night-symbolic", "Alternar modo: Sistema / Claro / Escuro", "ag-btn-ghost")
        self._mode_btn.connect("clicked", lambda _b: self.on_cycle_mode())
        row1.pack_end(self._mode_btn, False, False, 0)
        header.pack_start(row1, False, False, 0)

        row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._summary_lbl = Gtk.Label(label="Carregando...", xalign=0)
        self._summary_lbl.get_style_context().add_class("ag-popup-summary")
        self._summary_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        row2.pack_start(self._summary_lbl, True, True, 0)

        self._best_lbl = Gtk.Label(label="", xalign=1)
        self._best_lbl.get_style_context().add_class("ag-popup-summary")
        row2.pack_end(self._best_lbl, False, False, 0)
        header.pack_start(row2, False, False, 0)
        root.pack_start(header, False, False, 0)

        self._col_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._col_header.get_style_context().add_class("ag-col-header")
        root.pack_start(self._col_header, False, False, 0)

        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroll.set_vexpand(True)
        self._scroll.get_style_context().add_class("ag-scroll")
        self._list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._scroll.add(self._list_box)
        root.pack_start(self._scroll, True, True, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        footer.get_style_context().add_class("ag-popup-footer")

        btn_add = Gtk.Button(label="+ Conta")
        btn_add.get_style_context().add_class("ag-btn")
        btn_add.get_style_context().add_class("ag-btn-ghost")
        btn_add.get_style_context().add_class("ag-btn-small")
        btn_add.set_sensitive(not self.demo_mode)
        btn_add.connect("clicked", lambda _b: (self.hide(), self.on_add_account(None)))
        footer.pack_start(btn_add, False, False, 0)

        btn_cfg = Gtk.Button(label="Configuracoes")
        btn_cfg.get_style_context().add_class("ag-btn")
        btn_cfg.get_style_context().add_class("ag-btn-ghost")
        btn_cfg.get_style_context().add_class("ag-btn-small")
        btn_cfg.connect("clicked", lambda _b: self._open_main_and_hide("settings"))
        footer.pack_start(btn_cfg, False, False, 0)

        cur_sort = str(self._settings.get("sort_by", "best_quota"))
        self._sort_btn = Gtk.Button(label=f"Ord: {_SHORT_SORT_LABELS.get(cur_sort, 'Livre')} ▾")
        self._sort_btn.get_style_context().add_class("ag-btn")
        self._sort_btn.get_style_context().add_class("ag-btn-ghost")
        self._sort_btn.get_style_context().add_class("ag-btn-small")
        self._sort_btn.set_tooltip_text("Ordenar contas")
        self._sort_btn.connect("clicked", self._on_open_sort_menu)
        footer.pack_start(self._sort_btn, False, False, 0)

        btn_quit = Gtk.Button(label="Sair")
        btn_quit.get_style_context().add_class("ag-btn")
        btn_quit.get_style_context().add_class("ag-btn-ghost")
        btn_quit.get_style_context().add_class("ag-btn-small")
        btn_quit.connect("clicked", lambda _b: self.on_quit())
        footer.pack_end(btn_quit, False, False, 0)

        btn_panel = Gtk.Button(label="Painel completo")
        btn_panel.get_style_context().add_class("ag-btn")
        btn_panel.get_style_context().add_class("ag-link-btn")
        btn_panel.connect("clicked", lambda _b: self._open_main_and_hide("accounts"))
        footer.pack_end(btn_panel, False, False, 0)

        root.pack_start(footer, False, False, 0)

    def _open_main_and_hide(self, page: str) -> None:
        self.hide()
        self.on_open_main(page)

    def _on_key_press(self, _w: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def _on_tick(self) -> bool:
        if self.get_visible() and self._payload:
            self._render()
        return True

    def _on_open_sort_menu(self, btn: Gtk.Button) -> None:
        menu = Gtk.Menu()
        cur = str(self._settings.get("sort_by", "best_quota"))
        for key, label in SORT_OPTIONS:
            prefix = "● " if key == cur else "   "
            item = Gtk.MenuItem(label=f"{prefix}{label}")
            item.connect("activate", lambda _mi, k=key: self._apply_popup_sort(k))
            menu.append(item)
        menu.show_all()
        menu.popup_at_widget(btn, Gdk.Gravity.NORTH_WEST, Gdk.Gravity.SOUTH_WEST, None)

    def _apply_popup_sort(self, key: str) -> None:
        self._settings["sort_by"] = key
        self._sort_btn.set_label(f"Ord: {_SHORT_SORT_LABELS.get(key, 'Livre')} ▾")
        if self.on_sort_change:
            self.on_sort_change(key)
        self._render()

    def set_settings(self, settings: Dict[str, Any]) -> None:
        self._settings = dict(settings)
        cur_sort = str(self._settings.get("sort_by", "best_quota"))
        self._sort_btn.set_label(f"Ord: {_SHORT_SORT_LABELS.get(cur_sort, 'Livre')} ▾")
        if self._payload:
            self._render()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        if not self.demo_mode:
            self._refresh_btn.set_sensitive(not busy)
        if self._payload:
            self._update_summary()

    def update_payload(self, payload: Dict[str, Any]) -> None:
        self._payload = payload
        self._render()

    def position_near(self, anchor: Optional[Tuple[int, int]]) -> None:
        display = Gdk.Display.get_default()
        if display is None:
            return
        monitor = display.get_monitor_at_point(anchor[0], anchor[1]) if anchor else (display.get_primary_monitor() or display.get_monitor(0))
        if monitor is None:
            return
        wa = monitor.get_workarea()
        win_w = min(460, wa.width - 24)
        win_h = min(560, wa.height - 48)
        self.resize(win_w, win_h)

        if anchor:
            x = anchor[0] - win_w // 2
            y = (anchor[1] - win_h - 10) if anchor[1] > wa.y + wa.height // 2 else (anchor[1] + 28)
        else:
            x = wa.x + wa.width - win_w - 14
            y = wa.y + wa.height - win_h - 12

        x = max(wa.x + 8, min(x, wa.x + wa.width - win_w - 8))
        y = max(wa.y + 8, min(y, wa.y + wa.height - win_h - 8))
        self.move(x, y)

    def toggle_at(self, anchor: Optional[Tuple[int, int]] = None) -> None:
        if self.get_visible():
            self.hide()
        else:
            if self.on_refresh_active:
                self.on_refresh_active()
            self.show_all()
            self.position_near(anchor)
            self.present()
            self.set_focus(None)

    def _update_summary(self) -> None:
        assert self._payload is not None
        s = self._payload.get("summary") or {}
        interval_min = int(self._settings.get("refresh_interval_sec", 120)) // 60
        last_t = format_short_time(self._payload.get("last_refresh_at") or self._payload.get("generated_at"))
        parts = [f"{s.get('ok', 0)} OK"]
        if s.get("stale"):
            parts.append(f"{s['stale']} cache")
        if s.get("no_quota"):
            parts.append(f"{s['no_quota']} sem cota")
        if s.get("needs_relogin"):
            parts.append(f"{s['needs_relogin']} relogar")
        parts.append("atualizando..." if self._busy else last_t)
        parts.append(f"auto {interval_min}m")
        self._summary_lbl.set_text(" · ".join(parts))

        active_acc = _find_active_local_account(self._payload.get("accounts") or [])
        if active_acc:
            short = str(active_acc.get("email") or "").split("@", 1)[0]
            self._best_lbl.get_style_context().add_class("ag-popup-best")
            self._best_lbl.set_text(f"Ativa: {short[:16]}")
        else:
            self._best_lbl.get_style_context().remove_class("ag-popup-best")
            self._best_lbl.set_text("")

    def _render_col_header(self, style: str) -> None:
        _clear_box(self._col_header)
        lbl_acc = Gtk.Label(label="CONTA", xalign=0)
        lbl_acc.get_style_context().add_class("ag-group-title")
        self._col_header.pack_start(lbl_acc, True, True, 0)

        if style == "table":
            for t in ("G 5h", "G Sem", "C 5h", "C Sem"):
                lb = Gtk.Label(label=t, xalign=0.5)
                lb.get_style_context().add_class("ag-group-title")
                lb.set_size_request(40, -1)
                self._col_header.pack_start(lb, False, False, 0)
            spacer = Gtk.Box()
            spacer.set_size_request(22, -1)
            self._col_header.pack_end(spacer, False, False, 0)
        else:
            g_w = 104 if charts.is_stacked_style(style) else 94
            lbl_g = Gtk.Label(label="GEMINI", xalign=0.5)
            lbl_g.get_style_context().add_class("ag-group-title")
            lbl_g.set_size_request(g_w, -1)
            self._col_header.pack_start(lbl_g, False, False, 0)

            lbl_c = Gtk.Label(label="CLAUDE", xalign=0.5)
            lbl_c.get_style_context().add_class("ag-group-title")
            lbl_c.set_size_request(g_w, -1)
            self._col_header.pack_start(lbl_c, False, False, 0)

            spacer = Gtk.Box()
            spacer.set_size_request(22, -1)
            self._col_header.pack_end(spacer, False, False, 0)
        self._col_header.show_all()

    def _toggle_expand(self, email: str) -> None:
        if email in self._expanded:
            self._expanded.remove(email)
        else:
            self._expanded.add(email)
        self._render()

    def _render_row(self, acc: Dict[str, Any], idx: int, style: str) -> Gtk.Widget:
        email = str(acc.get("email") or "")
        groups = acc.get("groups") or {}
        is_codex = acc.get("provider") == "codex"
        is_active_local = bool(acc.get("is_active_local"))
        is_highlight = is_active_local and not is_codex
        status = acc.get("status", "pending")
        show_argon = bool(self._settings.get("show_argon_in_pro", True))
        sort_by = str(self._settings.get("sort_by", "best_quota"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        ctx = outer.get_style_context()
        if style == "table":
            ctx.add_class("ag-compact-table-row")
            if idx % 2 == 1:
                ctx.add_class("ag-compact-table-row-alt")
            if is_highlight:
                ctx.add_class("ag-compact-table-row-best")
        else:
            ctx.add_class("ag-compact-row")
            if is_highlight:
                ctx.add_class("ag-compact-row-best")
            elif status in ("needs_relogin", "location_unsupported"):
                ctx.add_class("ag-compact-row-err")

        main_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        main_row.set_valign(Gtk.Align.CENTER)

        id_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        id_col.set_valign(Gtk.Align.CENTER)
        name_lbl = Gtk.Label(label=short_email_name(acc), xalign=0)
        name_lbl.get_style_context().add_class("ag-compact-name")
        name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        name_lbl.set_tooltip_text(email)
        id_col.pack_start(name_lbl, False, False, 0)

        st_txt, st_cls, _ = status_info(acc)
        plan = short_plan_name(acc.get("plan_name"), acc.get("tier"))
        rst = _earliest_reset_for_account(acc, sort_by=sort_by)
        sub_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        if is_codex:
            cx_lbl = Gtk.Label(label="Codex ·", xalign=0)
            cx_lbl.get_style_context().add_class("ag-compact-sub")
            cx_lbl.get_style_context().add_class("ag-status-ok")
            sub_box.pack_start(cx_lbl, False, False, 0)
        if plan:
            p_lbl = Gtk.Label(label=f"{plan} ·", xalign=0)
            p_lbl.get_style_context().add_class("ag-compact-sub")
            sub_box.pack_start(p_lbl, False, False, 0)
        s_lbl = Gtk.Label(label=st_txt, xalign=0)
        s_lbl.get_style_context().add_class("ag-compact-sub")
        s_lbl.get_style_context().add_class(st_cls)
        sub_box.pack_start(s_lbl, False, False, 0)
        if is_active_local:
            al_lbl = Gtk.Label(label="· Ativa", xalign=0)
            al_lbl.get_style_context().add_class("ag-compact-sub")
            al_lbl.get_style_context().add_class("ag-popup-best")
            sub_box.pack_start(al_lbl, False, False, 0)
        if rst:
            r_lbl = Gtk.Label(label=f"· {rst}", xalign=0)
            r_lbl.get_style_context().add_class("ag-compact-sub")
            sub_box.pack_start(r_lbl, False, False, 0)
        id_col.pack_start(sub_box, False, False, 0)
        main_row.pack_start(id_col, True, True, 0)

        if is_codex:
            codex_metrics = _extract_group_metrics(groups.get("codex") or {}, show_argon=False, compact=True, table_mode=(style == "table"))
            gem_metrics = codex_metrics
            c3p_metrics = []
        else:
            gem_metrics = _extract_group_metrics(groups.get("gemini") or {}, show_argon=show_argon, compact=True, table_mode=(style == "table"))
            c3p_metrics = _extract_group_metrics(groups.get("claude_gpt") or {}, show_argon=False, compact=True, table_mode=(style == "table"))

        if style == "table":
            if is_codex:
                all_m = (gem_metrics[:2] + [("", None, "", ""), ("", None, "", "")])[:4]
            else:
                all_m = (gem_metrics[:2] + c3p_metrics[:2])[:4]
            main_row.pack_start(charts.build_group_widget("table", all_m, compact=True), False, False, 0)
        else:
            gem_widget = charts.build_group_widget(style, gem_metrics, compact=True)
            main_row.pack_start(gem_widget, False, False, 0)
            if c3p_metrics:
                c3p_widget = charts.build_group_widget(style, c3p_metrics, compact=True)
                main_row.pack_start(c3p_widget, False, False, 0)
            else:
                spacer = Gtk.Box()
                spacer.set_size_request(104 if charts.is_stacked_style(style) else 94, -1)
                main_row.pack_start(spacer, False, False, 0)

        is_exp = email in self._expanded
        exp_btn = Gtk.Button(label="▴" if is_exp else "▾")
        exp_btn.get_style_context().add_class("ag-btn")
        exp_btn.get_style_context().add_class("ag-btn-ghost")
        exp_btn.set_size_request(22, 24)
        exp_btn.get_accessible().set_name(f"Expandir detalhes de {email}" if not is_exp else f"Recolher detalhes de {email}")
        exp_btn.connect("clicked", lambda _b, em=email: self._toggle_expand(em))
        main_row.pack_end(exp_btn, False, False, 0)
        outer.pack_start(main_row, False, False, 0)

        if is_exp:
            det = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            det.set_margin_top(4)
            em_full = Gtk.Label(label=f"{email} | Fonte: {acc.get('data_source') or 'N/D'} | Leitura: {format_short_time(acc.get('last_fetched_at'))}", xalign=0)
            em_full.get_style_context().add_class("ag-muted")
            em_full.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
            det.pack_start(em_full, False, False, 0)
            if acc.get("error_message"):
                er = Gtk.Label(label=str(acc["error_message"]), xalign=0)
                er.get_style_context().add_class("ag-compact-sub")
                er.set_line_wrap(True)
                det.pack_start(er, False, False, 0)
            for m in _summarize_models_for_popup(acc.get("models") or []):
                mrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                name_txt = str(m["display_name"])
                if int(m.get("variants", 1)) > 1:
                    name_txt = f"{name_txt} ({m['variants']} niveis)"
                ml = Gtk.Label(label=name_txt, xalign=0)
                ml.get_style_context().add_class("ag-model-row")
                ml.set_ellipsize(Pango.EllipsizeMode.END)
                mv = Gtk.Label(label=charts.fmt_pct(m.get("remaining_pct")), xalign=1)
                mv.get_style_context().add_class("ag-compact-sub")
                mrow.pack_start(ml, True, True, 0)
                mrow.pack_end(mv, False, False, 0)
                det.pack_start(mrow, False, False, 0)
            if not self.demo_mode:
                act = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                b_ref = Gtk.Button(label="Atualizar")
                b_ref.get_style_context().add_class("ag-btn")
                b_ref.get_style_context().add_class("ag-btn-small")
                b_ref.connect("clicked", lambda _b, em=email: self.on_refresh_one(em))
                act.pack_start(b_ref, False, False, 0)
                if status == "needs_relogin":
                    b_rel = Gtk.Button(label="Relogar conta")
                    b_rel.get_style_context().add_class("ag-btn")
                    b_rel.get_style_context().add_class("ag-btn-primary")
                    b_rel.get_style_context().add_class("ag-btn-small")
                    b_rel.connect("clicked", lambda _b, em=email: (self.hide(), self.on_add_account(em)))
                    act.pack_start(b_rel, False, False, 0)
                det.pack_start(act, False, False, 0)
            outer.pack_start(det, False, False, 0)

        return outer

    def _render(self) -> None:
        if not self._payload:
            return
        self._update_summary()
        style = str(self._settings.get("tray_chart_style", "circular"))
        self._render_col_header(style)
        _clear_box(self._list_box)

        accounts = store.sort_account_snapshots(
            list(self._payload.get("accounts") or []),
            str(self._settings.get("sort_by", "best_quota")),
        )
        if not accounts:
            empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            empty.get_style_context().add_class("ag-empty")
            empty.set_margin_top(16)
            t = Gtk.Label(label="Nenhuma conta cadastrada")
            t.get_style_context().add_class("ag-section-title")
            s = Gtk.Label(label="Clique em + Conta ou abra o Painel completo.")
            s.get_style_context().add_class("ag-subtitle")
            empty.pack_start(t, False, False, 0)
            empty.pack_start(s, False, False, 0)
            self._list_box.pack_start(empty, False, False, 0)
        else:
            for idx, acc in enumerate(accounts):
                self._list_box.pack_start(self._render_row(acc, idx, style), False, False, 0)
        self._list_box.show_all()


class MainDashboardWindow(Gtk.Window):
    """UI 2: Janela normal redimensionavel com Sidebar, Contas, Configuracoes e OTA."""

    def __init__(
        self,
        *,
        on_refresh: Callable[[], None],
        on_refresh_one: Callable[[str], None],
        on_add_account: Callable[[Optional[str]], None],
        on_cancel_oauth: Callable[[], None],
        on_import_local: Callable[[], None],
        on_import_codex: Callable[[], None],
        on_remove_account: Callable[[str], None],
        on_set_label: Callable[[str, str], None],
        on_set_account_meta: Callable[[str, Dict[str, Any]], None],
        on_export_vault: Callable[[str, str], None],
        on_import_vault: Callable[[str, str], None],
        on_settings_change: Callable[[Dict[str, Any]], None],
        on_open_quotas_json: Callable[[], None],
        on_open_popup: Callable[[], None],
        on_check_updates: Callable[[], None],
        on_install_update: Callable[[], None],
        on_theme_change: Callable[[str, str], None],
        on_quit: Callable[[], None],
        initial_settings: Dict[str, Any],
        export_path: Path,
        theme_catalog: Dict[str, Any],
        demo_mode: bool = False,
        on_liquid_glass_change: Optional[Callable[[bool], None]] = None,
    ):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.on_refresh = on_refresh
        self.on_refresh_one = on_refresh_one
        self.on_add_account = on_add_account
        self.on_cancel_oauth = on_cancel_oauth
        self.on_import_local = on_import_local
        self.on_import_codex = on_import_codex
        self.on_remove_account = on_remove_account
        self.on_set_label = on_set_label
        self.on_set_account_meta = on_set_account_meta
        self.on_export_vault = on_export_vault
        self.on_import_vault = on_import_vault
        self.on_settings_change = on_settings_change
        self.on_open_quotas_json = on_open_quotas_json
        self.on_open_popup = on_open_popup
        self.on_check_updates = on_check_updates
        self.on_install_update = on_install_update
        self.on_theme_change = on_theme_change
        self.on_liquid_glass_change = on_liquid_glass_change
        self.on_quit = on_quit
        self.export_path = export_path
        self.theme_catalog = theme_catalog
        self.demo_mode = demo_mode

        self._mode_btns: Dict[str, Gtk.Button] = {}
        self._theme_cards: Dict[str, Gtk.Button] = {}

        self._settings = dict(initial_settings)
        self._payload: Optional[Dict[str, Any]] = None
        self._active_page = "accounts"
        self._status_filter = "all"
        self._search_text = ""
        self._selected_email: Optional[str] = None
        self._editing_label = False
        self._confirm_delete = False
        self._busy = False
        self._last_cols = 0
        self._banner_state: Optional[Tuple[str, str, bool]] = None
        self._release_info: Optional[updater.ReleaseInfo] = None
        self._ota_status_text = "Clique em Verificar atualizacoes para consultar o GitHub Releases."
        self._ota_busy = False
        self._style_cards_same: Dict[str, Gtk.Button] = {}
        self._style_cards_tray: Dict[str, Gtk.Button] = {}
        self._style_cards_win: Dict[str, Gtk.Button] = {}
        self._style_grids: Dict[str, Gtk.Grid] = {}
        self._style_cat_btns: Dict[str, Gtk.Button] = {}
        self._style_layout_btns: Dict[str, Gtk.Button] = {}
        self._style_category = "all"
        self._style_layout = "all"
        self._style_search = ""
        self._style_page = 0
        self._style_page_size = 24
        self._style_summary_lbl: Optional[Gtk.Label] = None
        self._style_search_entry: Optional[Gtk.SearchEntry] = None
        self._style_pager_lbl: Optional[Gtk.Label] = None
        self._style_prev_btn: Optional[Gtk.Button] = None
        self._style_next_btn: Optional[Gtk.Button] = None
        self._style_live_box: Optional[Gtk.Box] = None
        self._style_live_lbl: Optional[Gtk.Label] = None
        self._style_fav_btn: Optional[Gtk.Button] = None
        self._style_split_tray_lbl: Optional[Gtk.Label] = None
        self._style_split_win_lbl: Optional[Gtk.Label] = None
        self._gallery_win: Optional[MeterGalleryWindow] = None
        self._glass_chk: Optional[Gtk.CheckButton] = None
        self._last_margins: Dict[str, int] = {}
        self._accounts_main: Optional[Gtk.Box] = None
        self._settings_wrap: Optional[Gtk.Box] = None
        self._about_wrap: Optional[Gtk.Box] = None

        w = max(760, int(self._settings.get("window_width", 1040)))
        h = max(520, int(self._settings.get("window_height", 700)))
        self.set_title(constants.APP_NAME + (" (Demo Painel)" if demo_mode else ""))
        self.set_default_size(w, h)
        self.set_size_request(760, 520)
        self.set_icon(tray.render_tray_pixbuf("ok", 0.85, 64))
        self.get_style_context().add_class("ag-window")

        self.connect("delete-event", self._on_delete)
        self.connect("key-press-event", self._on_key_press)
        self.connect("size-allocate", self._on_size_allocate)

        self._build_ui()
        GLib.timeout_add_seconds(30, self._on_tick)

    def _on_delete(self, _w: Gtk.Widget, _e: Gdk.Event) -> bool:
        w, h = self.get_size()
        if w >= 760 and h >= 520 and not self.demo_mode:
            self.on_settings_change({"window_width": w, "window_height": h})
        self.hide()
        return True

    def _on_key_press(self, _w: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            if self._selected_email and self._active_page == "accounts":
                self._selected_email = None
                self._editing_label = False
                self._confirm_delete = False
                self._render_detail_pane()
                self._render_accounts_grid()
                return True
            self.hide()
            return True
        return False

    def _on_tick(self) -> bool:
        if not self.get_visible() or not self._payload:
            return True
        if self._editing_label or self._confirm_delete:
            return True
        focused = self.get_focus()
        if isinstance(focused, Gtk.Entry) and focused is not self._search_entry:
            return True
        if self._active_page == "accounts":
            self._render_accounts_grid()
            if self._selected_email:
                self._render_detail_pane()
        return True

    _MAX_ACCOUNTS_WIDTH = 1480
    _MAX_FORM_WIDTH = 920

    def _compute_cols(self) -> int:
        alloc = self._accounts_scroll.get_allocation()
        width = alloc.width if alloc.width > 100 else 800
        if self._settings.get("window_chart_style") == "table":
            return 1
        # Evita cards gigantes e esticados em monitores ultrawide / maximizados.
        return max(1, min(4, (width + 10) // 370))

    def _apply_centered_margin(self, key: str, widget: Optional[Gtk.Widget], pane_width: int, max_width: int) -> None:
        if widget is None or pane_width < 200:
            return
        extra = max(0, (pane_width - max_width) // 2)
        if abs(extra - self._last_margins.get(key, -1)) >= 2:
            self._last_margins[key] = extra
            widget.set_margin_start(extra)
            widget.set_margin_end(extra)

    def _update_responsive_layout(self) -> None:
        stack_w = self._stack.get_allocation().width
        if stack_w > 200:
            detail_w = self._detail_pane.get_allocation().width if self._detail_pane.get_visible() else 0
            self._apply_centered_margin("accounts", self._accounts_main, stack_w - detail_w, self._MAX_ACCOUNTS_WIDTH)
            self._apply_centered_margin("settings", self._settings_wrap, stack_w, self._MAX_FORM_WIDTH)
            self._apply_centered_margin("about", self._about_wrap, stack_w, self._MAX_FORM_WIDTH)
        if self._active_page == "accounts" and self._payload:
            cols = self._compute_cols()
            if cols != self._last_cols:
                self._last_cols = cols
                self._flow_box.set_min_children_per_line(cols)
                self._flow_box.set_max_children_per_line(cols)

    def _on_size_allocate(self, _w: Gtk.Widget, _alloc: Gdk.Rectangle) -> None:
        self._update_responsive_layout()

    def _build_ui(self) -> None:
        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(root)

        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        sidebar.set_size_request(196, -1)
        sidebar.get_style_context().add_class("ag-sidebar")

        brand_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        brand_row.set_margin_bottom(12)
        brand_row.pack_start(Gtk.Image.new_from_pixbuf(tray.render_tray_pixbuf("ok", 0.85, 28)), False, False, 0)
        b_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        bt = Gtk.Label(label="Antigravity Cotas", xalign=0)
        bt.get_style_context().add_class("ag-brand-title")
        bs = Gtk.Label(label=f"Skuld v{constants.APP_VERSION}", xalign=0)
        bs.get_style_context().add_class("ag-brand-sub")
        b_col.pack_start(bt, False, False, 0)
        b_col.pack_start(bs, False, False, 0)
        brand_row.pack_start(b_col, True, True, 0)
        sidebar.pack_start(brand_row, False, False, 0)

        self._nav_buttons: Dict[str, Gtk.Button] = {}
        for key, text in (
            ("accounts", "Contas"),
            ("settings", "Configuracoes"),
            ("about", "Sobre e OTA"),
        ):
            btn = Gtk.Button(label=text, xalign=0)
            btn.get_style_context().add_class("ag-nav-btn")
            btn.connect("clicked", lambda _b, k=key: self.show_page(k))
            sidebar.pack_start(btn, False, False, 0)
            self._nav_buttons[key] = btn

        sidebar.pack_start(Gtk.Box(), True, True, 0)

        self._sidebar_ota_lbl = Gtk.Label(label="", xalign=0)
        self._sidebar_ota_lbl.get_style_context().add_class("ag-compact-sub")
        self._sidebar_ota_lbl.get_style_context().add_class("ag-status-ok")
        sidebar.pack_start(self._sidebar_ota_lbl, False, False, 2)

        self._sidebar_status_lbl = Gtk.Label(label="0 contas", xalign=0)
        self._sidebar_status_lbl.get_style_context().add_class("ag-brand-sub")
        sidebar.pack_start(self._sidebar_status_lbl, False, False, 4)

        btn_popup = Gtk.Button(label="Abrir popup compacto")
        btn_popup.get_style_context().add_class("ag-btn")
        btn_popup.get_style_context().add_class("ag-btn-small")
        btn_popup.connect("clicked", lambda _b: self.on_open_popup())
        sidebar.pack_start(btn_popup, False, False, 0)

        root.pack_start(sidebar, False, False, 0)

        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.NONE)
        root.pack_start(self._stack, True, True, 0)

        self._stack.add_named(self._build_accounts_page(), "accounts")
        self._stack.add_named(self._build_settings_page(), "settings")
        self._stack.add_named(self._build_about_page(), "about")
        self.show_page("accounts")

    def _build_accounts_page(self) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)

        pane_bg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        pane_bg.get_style_context().add_class("ag-main-pane")
        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._accounts_main = main
        pane_bg.pack_start(main, True, True, 0)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.set_margin_bottom(10)
        title = Gtk.Label(label="Contas", xalign=0)
        title.get_style_context().add_class("ag-page-title")
        header.pack_start(title, True, True, 0)

        self._add_btn = Gtk.Button(label="+ Adicionar conta")
        self._add_btn.get_style_context().add_class("ag-btn")
        self._add_btn.get_style_context().add_class("ag-btn-primary")
        self._add_btn.set_sensitive(not self.demo_mode)
        self._add_btn.connect("clicked", lambda _b: self.on_add_account(None))
        header.pack_start(self._add_btn, False, False, 0)

        self._import_btn = Gtk.Button(label="Importar local")
        self._import_btn.get_style_context().add_class("ag-btn")
        self._import_btn.set_sensitive(not self.demo_mode)
        self._import_btn.connect("clicked", lambda _b: self.on_import_local())
        header.pack_start(self._import_btn, False, False, 0)

        self._codex_btn = Gtk.Button(label="Importar Codex")
        self._codex_btn.get_style_context().add_class("ag-btn")
        self._codex_btn.set_sensitive(not self.demo_mode)
        self._codex_btn.connect("clicked", lambda _b: self.on_import_codex())
        header.pack_start(self._codex_btn, False, False, 0)

        self._refresh_btn = Gtk.Button(label="Atualizar agora")
        self._refresh_btn.get_style_context().add_class("ag-btn")
        self._refresh_btn.set_sensitive(not self.demo_mode)
        self._refresh_btn.connect("clicked", lambda _b: self.on_refresh())
        header.pack_start(self._refresh_btn, False, False, 0)
        main.pack_start(header, False, False, 0)

        self._banner_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._banner_box.get_style_context().add_class("ag-banner")
        self._banner_lbl = Gtk.Label(label="", xalign=0)
        self._banner_lbl.set_line_wrap(True)
        self._banner_box.pack_start(self._banner_lbl, True, True, 0)
        self._banner_cancel_btn = Gtk.Button(label="Cancelar")
        self._banner_cancel_btn.get_style_context().add_class("ag-btn")
        self._banner_cancel_btn.get_style_context().add_class("ag-btn-small")
        self._banner_cancel_btn.connect("clicked", lambda _b: self.on_cancel_oauth())
        self._banner_box.pack_end(self._banner_cancel_btn, False, False, 0)
        self._banner_box.set_no_show_all(True)
        self._banner_box.hide()
        main.pack_start(self._banner_box, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar.set_margin_bottom(10)
        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Filtrar por e-mail, apelido ou plano...")
        self._search_entry.get_style_context().add_class("ag-search")
        self._search_entry.connect("search-changed", self._on_search_changed)
        toolbar.pack_start(self._search_entry, True, True, 0)

        self._filter_btns: Dict[str, Gtk.Button] = {}
        for key, label in FILTER_OPTIONS:
            fb = Gtk.Button(label=label)
            fb.get_style_context().add_class("ag-filter-chip")
            fb.connect("clicked", lambda _b, k=key: self._set_filter(k))
            toolbar.pack_start(fb, False, False, 0)
            self._filter_btns[key] = fb
        self._sync_filter_buttons()

        self._sort_combo = Gtk.ComboBoxText()
        cur_sort = str(self._settings.get("sort_by", "best_quota"))
        s_idx = 0
        for i, (k, t) in enumerate(SORT_OPTIONS):
            self._sort_combo.append(k, t)
            if k == cur_sort:
                s_idx = i
        self._sort_combo.set_active(s_idx)
        self._sort_combo.connect("changed", self._on_sort_changed)
        toolbar.pack_end(self._sort_combo, False, False, 0)
        main.pack_start(toolbar, False, False, 0)

        self._best_strip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._best_strip.get_style_context().add_class("ag-best-strip")
        self._best_strip_lbl = Gtk.Label(label="", xalign=0)
        self._best_strip_lbl.get_style_context().add_class("ag-subtitle")
        self._best_strip_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        self._best_strip.pack_start(self._best_strip_lbl, True, True, 0)
        btn_ver_melhor = Gtk.Button(label="Ver modelos")
        btn_ver_melhor.get_style_context().add_class("ag-btn")
        btn_ver_melhor.get_style_context().add_class("ag-btn-small")
        btn_ver_melhor.connect("clicked", self._select_best_account)
        self._best_strip.pack_end(btn_ver_melhor, False, False, 0)
        self._best_strip.set_no_show_all(True)
        main.pack_start(self._best_strip, False, False, 0)

        self._table_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._table_header.get_style_context().add_class("ag-col-header")
        self._table_header.set_no_show_all(True)
        main.pack_start(self._table_header, False, False, 0)

        self._accounts_scroll = Gtk.ScrolledWindow()
        self._accounts_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._accounts_scroll.set_vexpand(True)
        self._accounts_scroll.get_style_context().add_class("ag-scroll")

        self._flow_box = Gtk.FlowBox()
        self._flow_box.set_valign(Gtk.Align.START)
        self._flow_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self._flow_box.set_column_spacing(10)
        self._flow_box.set_row_spacing(10)
        self._flow_box.set_homogeneous(True)
        self._accounts_scroll.add(self._flow_box)
        main.pack_start(self._accounts_scroll, True, True, 0)

        wrapper.pack_start(pane_bg, True, True, 0)

        self._detail_pane = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._detail_pane.set_size_request(300, -1)
        self._detail_pane.get_style_context().add_class("ag-detail-pane")
        self._detail_pane.set_no_show_all(True)
        self._detail_pane.hide()
        wrapper.pack_end(self._detail_pane, False, False, 0)
        return wrapper

    @staticmethod
    def _norm_txt(text: str) -> str:
        import unicodedata

        return "".join(
            ch for ch in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(ch)
        )

    def _filtered_style_entries(self) -> List[Tuple[str, str, str]]:
        q = self._norm_txt(self._style_search)
        cat = self._style_category
        lay = self._style_layout
        favs = set(self._settings.get("favorite_chart_styles") or [])
        recs = set(self._settings.get("recent_chart_styles") or [])
        recmd = set(constants.RECOMMENDED_CHART_STYLES)
        out: List[Tuple[str, str, str]] = []
        for key, title, desc in constants.CHART_STYLES:
            if cat == "fav" and key not in favs:
                continue
            if cat == "recent" and key not in recs:
                continue
            if cat == "recommended" and key not in recmd:
                continue
            if cat not in ("all", "fav", "recent", "recommended") and constants.CHART_STYLE_CATEGORY.get(key) != cat:
                continue
            if lay != "all" and constants.CHART_STYLE_LAYOUT.get(key) != lay:
                continue
            if q:
                hay = self._norm_txt(f"{key} {title} {desc} {constants.CHART_STYLE_CATEGORY.get(key, '')}")
                if q not in hay:
                    continue
            out.append((key, title, desc))
        return out

    def _refresh_live_preview(self) -> None:
        if self._style_live_box is None:
            return
        cur = str(self._settings.get("window_chart_style", "circular"))
        names = {k: (t, d) for k, t, d in constants.CHART_STYLES}
        t, _ = names.get(cur, (cur, ""))
        cat = constants.CHART_STYLE_CATEGORY.get(cur, "")
        lay = "Linha" if constants.CHART_STYLE_LAYOUT.get(cur) == "row" else "44px"
        if self._style_live_lbl is not None:
            self._style_live_lbl.set_text(f"{t}  ·  {cat}  ·  {lay}")
        favs = set(self._settings.get("favorite_chart_styles") or [])
        if self._style_fav_btn is not None:
            self._style_fav_btn.set_label("★ Favorito" if cur in favs else "☆ Favoritar")
        _clear_box(self._style_live_box)
        sample = [
            ("5h", 78.0, "2h14", "78% OK"),
            ("Sem", 34.0, "3d05", "34% Alerta"),
            ("Crit", 12.0, "18m", "12% Critico"),
            ("Off", None, "", "Sem leitura"),
        ]
        self._style_live_box.pack_start(charts.build_group_widget(cur, sample, compact=False), False, False, 0)
        self._style_live_box.show_all()

    def _populate_style_grid(self, target: str) -> None:
        grid = self._style_grids.get(target)
        if grid is None:
            return
        for child in grid.get_children():
            grid.remove(child)
        store_map = {
            "same": self._style_cards_same,
            "tray": self._style_cards_tray,
            "win": self._style_cards_win,
        }[target]
        store_map.clear()

        entries = self._filtered_style_entries()
        total = len(entries)
        total_pages = max(1, (total + self._style_page_size - 1) // self._style_page_size)
        if self._style_page >= total_pages:
            self._style_page = total_pages - 1
        start = self._style_page * self._style_page_size
        page_entries = entries[start : start + self._style_page_size]

        if self._style_pager_lbl is not None:
            self._style_pager_lbl.set_text(f"Pagina {self._style_page + 1}/{total_pages}  ({total} estilos)")
        if self._style_prev_btn is not None:
            self._style_prev_btn.set_sensitive(self._style_page > 0)
        if self._style_next_btn is not None:
            self._style_next_btn.set_sensitive(self._style_page < total_pages - 1)

        if not page_entries:
            empty = Gtk.Label(label="Nenhum estilo encontrado para esse filtro.")
            empty.get_style_context().add_class("ag-muted")
            empty.set_margin_top(16)
            grid.attach(empty, 0, 0, 3, 1)
            grid.show_all()
            return

        favs = set(self._settings.get("favorite_chart_styles") or [])
        for idx, (key, title, desc) in enumerate(page_entries):
            btn = Gtk.Button()
            btn.get_style_context().add_class("ag-style-card")
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            inner.pack_start(charts.build_style_preview_widget(key), False, False, 0)
            tl = Gtk.Label(label=("★ " if key in favs else "") + title, xalign=0)
            tl.get_style_context().add_class("ag-compact-name")
            tl.set_ellipsize(Pango.EllipsizeMode.END)
            dl = Gtk.Label(label=desc, xalign=0)
            dl.get_style_context().add_class("ag-muted")
            dl.set_line_wrap(True)
            dl.set_max_width_chars(24)
            inner.pack_start(tl, False, False, 0)
            inner.pack_start(dl, False, False, 0)
            btn.add(inner)
            btn.connect("clicked", lambda _b, k=key, t=target: self._on_pick_style(t, k))
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
            store_map[key] = btn
        grid.show_all()

    def _build_style_grid(self, target: str) -> Gtk.Widget:
        grid = Gtk.Grid()
        grid.set_row_spacing(8)
        grid.set_column_spacing(8)
        grid.set_column_homogeneous(True)
        grid.set_margin_end(6)
        self._style_grids[target] = grid
        self._populate_style_grid(target)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_size_request(-1, 320)
        scroll.get_style_context().add_class("ag-scroll")
        scroll.add(grid)
        return scroll

    def _refresh_style_grids(self) -> None:
        for t in ("same", "tray", "win"):
            self._populate_style_grid(t)
        self._sync_style_visibility()
        self._refresh_live_preview()

    def _sync_style_cat_buttons(self) -> None:
        for ck, btn in self._style_cat_btns.items():
            ctx = btn.get_style_context()
            if ck == self._style_category:
                ctx.add_class("ag-filter-chip-active")
            else:
                ctx.remove_class("ag-filter-chip-active")
        for lk, btn in self._style_layout_btns.items():
            ctx = btn.get_style_context()
            if lk == self._style_layout:
                ctx.add_class("ag-filter-chip-active")
            else:
                ctx.remove_class("ag-filter-chip-active")

    def _on_pick_style_category(self, cat_key: str) -> None:
        self._style_category = cat_key
        self._style_page = 0
        self._sync_style_cat_buttons()
        self._refresh_style_grids()

    def _on_pick_style_layout(self, lay_key: str) -> None:
        self._style_layout = lay_key
        self._style_page = 0
        self._sync_style_cat_buttons()
        self._refresh_style_grids()

    def _on_style_page_delta(self, delta: int) -> None:
        self._style_page = max(0, self._style_page + delta)
        self._refresh_style_grids()

    def _on_toggle_current_favorite(self) -> None:
        cur = str(self._settings.get("window_chart_style", "circular"))
        favs = list(self._settings.get("favorite_chart_styles") or [])
        if cur in favs:
            favs.remove(cur)
        else:
            favs.insert(0, cur)
        self._settings["favorite_chart_styles"] = favs
        self.on_settings_change({"favorite_chart_styles": favs})
        if "fav" in self._style_cat_btns:
            self._style_cat_btns["fav"].set_label(f"Favoritos ({len(favs)})")
        self._refresh_style_grids()

    def _on_pick_random_style(self) -> None:
        import random

        entries = self._filtered_style_entries()
        if not entries:
            return
        key = random.choice(entries)[0]
        target = "same" if bool(self._settings.get("same_chart_style", True)) else "win"
        self._on_pick_style(target, key)

    def _on_style_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._style_search = entry.get_text().strip()
        self._style_page = 0
        self._refresh_style_grids()

    def _build_settings_page(self) -> Gtk.Widget:
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        pane_bg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        pane_bg.get_style_context().add_class("ag-main-pane")
        wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._settings_wrap = wrap
        pane_bg.pack_start(wrap, True, True, 0)

        title = Gtk.Label(label="Configuracoes", xalign=0)
        title.get_style_context().add_class("ag-page-title")
        title.set_margin_bottom(12)
        wrap.pack_start(title, False, False, 0)

        # Secao Aparencia: Claro | Escuro | Seguir sistema + grade 4x2 de paletas
        card_theme = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card_theme.get_style_context().add_class("ag-settings-card")
        th_lbl = Gtk.Label(label="Aparencia e tema", xalign=0)
        th_lbl.get_style_context().add_class("ag-section-title")
        card_theme.pack_start(th_lbl, False, False, 0)

        mode_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        mode_row.pack_start(Gtk.Label(label="Modo:", xalign=0), False, False, 4)
        self._mode_btns.clear()
        for mkey, mlabel in MODE_OPTIONS:
            mb = Gtk.Button(label=mlabel)
            mb.get_style_context().add_class("ag-filter-chip")
            mb.connect("clicked", lambda _b, mk=mkey: self._on_pick_mode(mk))
            mode_row.pack_start(mb, False, False, 0)
            self._mode_btns[mkey] = mb
        card_theme.pack_start(mode_row, False, False, 0)

        t_grid = Gtk.Grid()
        t_grid.set_row_spacing(8)
        t_grid.set_column_spacing(8)
        t_grid.set_column_homogeneous(True)
        self._theme_cards.clear()
        for idx, entry in enumerate(self.theme_catalog.get("themes") or []):
            tid = str(entry["id"])
            tname = str(entry.get("name") or tid)
            ttag = str(entry.get("tag") or "")
            d_pal = entry.get("dark") or {}
            btn = Gtk.Button()
            btn.get_style_context().add_class("ag-style-card")
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

            swatches = Gtk.DrawingArea()
            swatches.set_size_request(110, 18)

            def _draw_swatch(_w: Gtk.Widget, cr: Any, pal: Dict[str, str] = d_pal) -> bool:
                cols = [pal.get("bg_root", "#0b1120"), pal.get("bg_best", "#0d2137"), pal.get("accent", "#0369a1"), pal.get("ok", "#10b981"), pal.get("warn", "#f59e0b"), pal.get("crit", "#f43f5e")]
                for ci, hx in enumerate(cols):
                    r, g, b = themes.hex_to_rgb_float(hx)
                    cr.set_source_rgb(r, g, b)
                    cr.rectangle(ci * 18.0, 2.0, 15.0, 14.0)
                    cr.fill()
                return False

            swatches.connect("draw", _draw_swatch)
            inner.pack_start(swatches, False, False, 0)
            nl = Gtk.Label(label=tname, xalign=0)
            nl.get_style_context().add_class("ag-compact-name")
            nl.set_ellipsize(Pango.EllipsizeMode.END)
            inner.pack_start(nl, False, False, 0)
            if ttag:
                gl = Gtk.Label(label=ttag, xalign=0)
                gl.get_style_context().add_class("ag-muted")
                inner.pack_start(gl, False, False, 0)
            btn.add(inner)
            btn.connect("clicked", lambda _b, k=tid: self._on_pick_theme(k))
            t_grid.attach(btn, idx % 4, idx // 4, 1, 1)
            self._theme_cards[tid] = btn
        card_theme.pack_start(t_grid, False, False, 0)
        self._glass_chk = Gtk.CheckButton(
            label="Vidro Liquido (superficies translucidas, brilho especular e bordas direcionais)"
        )
        self._glass_chk.set_active(bool(self._settings.get("liquid_glass", True)))
        self._glass_chk.connect("toggled", self._on_liquid_glass_toggled)
        card_theme.pack_start(self._glass_chk, False, False, 0)
        wrap.pack_start(card_theme, False, False, 0)
        self._sync_theme_controls()

        card_style = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        card_style.get_style_context().add_class("ag-settings-card")
        st_head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        st_lbl = Gtk.Label(label=f"Estilo de medidor ({len(constants.CHART_STYLES)} opcoes)", xalign=0)
        st_lbl.get_style_context().add_class("ag-section-title")
        st_head.pack_start(st_lbl, True, True, 0)
        self._style_summary_lbl = Gtk.Label(label="", xalign=1)
        self._style_summary_lbl.get_style_context().add_class("ag-compact-sub")
        st_head.pack_end(self._style_summary_lbl, False, False, 0)
        card_style.pack_start(st_head, False, False, 0)

        self._same_style_chk = Gtk.CheckButton(label="Usar o mesmo estilo no popup da bandeja e na janela principal")
        self._same_style_chk.set_active(bool(self._settings.get("same_chart_style", True)))
        self._same_style_chk.connect("toggled", self._on_same_style_toggled)
        card_style.pack_start(self._same_style_chk, False, False, 0)

        # Card compacto com preview ao vivo dos 4 estados + botao para abrir a Galeria grande
        live_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        live_card.get_style_context().add_class("ag-reset-box")
        live_left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._style_live_lbl = Gtk.Label(label="", xalign=0)
        self._style_live_lbl.get_style_context().add_class("ag-compact-name")
        live_left.pack_start(self._style_live_lbl, False, False, 0)

        self._style_same_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_gallery = Gtk.Button(label=f"Abrir Galeria de Medidores ({len(constants.CHART_STYLES)})")
        btn_gallery.get_style_context().add_class("ag-btn")
        btn_gallery.get_style_context().add_class("ag-btn-primary")
        btn_gallery.set_halign(Gtk.Align.START)
        btn_gallery.connect("clicked", lambda _b: self._open_style_gallery("same"))
        self._style_same_box.pack_start(btn_gallery, False, False, 0)
        live_left.pack_start(self._style_same_box, False, False, 0)

        self._style_split_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_gal_tray = Gtk.Button(label="Galeria: Bandeja")
        btn_gal_tray.get_style_context().add_class("ag-btn")
        btn_gal_tray.get_style_context().add_class("ag-btn-primary")
        btn_gal_tray.connect("clicked", lambda _b: self._open_style_gallery("tray"))
        self._style_split_box.pack_start(btn_gal_tray, False, False, 0)
        btn_gal_win = Gtk.Button(label="Galeria: Janela")
        btn_gal_win.get_style_context().add_class("ag-btn")
        btn_gal_win.connect("clicked", lambda _b: self._open_style_gallery("win"))
        self._style_split_box.pack_start(btn_gal_win, False, False, 0)
        live_left.pack_start(self._style_split_box, False, False, 0)

        live_acts = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._style_fav_btn = Gtk.Button(label="☆ Favoritar")
        self._style_fav_btn.get_style_context().add_class("ag-btn")
        self._style_fav_btn.get_style_context().add_class("ag-btn-small")
        self._style_fav_btn.connect("clicked", lambda _b: self._on_toggle_current_favorite())
        live_acts.pack_start(self._style_fav_btn, False, False, 0)
        b_rand = Gtk.Button(label="Aleatorio")
        b_rand.get_style_context().add_class("ag-btn")
        b_rand.get_style_context().add_class("ag-btn-small")
        b_rand.connect("clicked", lambda _b: self._on_pick_random_style())
        live_acts.pack_start(b_rand, False, False, 0)
        live_left.pack_start(live_acts, False, False, 0)

        live_card.pack_start(live_left, True, True, 0)
        self._style_live_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._style_live_box.set_valign(Gtk.Align.CENTER)
        live_card.pack_end(self._style_live_box, False, False, 0)
        card_style.pack_start(live_card, False, False, 0)
        self._refresh_live_preview()
        wrap.pack_start(card_style, False, False, 0)

        card_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card_col.get_style_context().add_class("ag-settings-card")
        cl = Gtk.Label(label="Coleta automatica", xalign=0)
        cl.get_style_context().add_class("ag-section-title")
        card_col.pack_start(cl, False, False, 0)

        row_int = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row_int.pack_start(Gtk.Label(label="Intervalo de atualizacao:", xalign=0), True, True, 0)
        self._cfg_interval = Gtk.ComboBoxText()
        cur_int = int(self._settings.get("refresh_interval_sec", 120))
        a_idx = 1
        for i, (s, t) in enumerate(INTERVAL_OPTIONS):
            self._cfg_interval.append(str(s), t)
            if s == cur_int:
                a_idx = i
        self._cfg_interval.set_active(a_idx)
        self._cfg_interval.connect("changed", self._on_cfg_interval_changed)
        row_int.pack_end(self._cfg_interval, False, False, 0)
        card_col.pack_start(row_int, False, False, 0)

        self._argon_chk = Gtk.CheckButton(label="Exibir janela Argon Wk em contas Pro")
        self._argon_chk.set_active(bool(self._settings.get("show_argon_in_pro", True)))
        self._argon_chk.connect("toggled", self._on_argon_toggled)
        card_col.pack_start(self._argon_chk, False, False, 0)
        wrap.pack_start(card_col, False, False, 0)

        card_sys = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card_sys.get_style_context().add_class("ag-settings-card")
        sl = Gtk.Label(label="Sistema e dados locais", xalign=0)
        sl.get_style_context().add_class("ag-section-title")
        card_sys.pack_start(sl, False, False, 0)

        self._autostart_chk = Gtk.CheckButton(label="Iniciar minimizado na bandeja junto com o sistema")
        self._autostart_chk.set_active(autostart.is_autostart_enabled())
        self._autostart_chk.set_sensitive(not self.demo_mode)
        self._autostart_chk.connect("toggled", self._on_autostart_toggled)
        card_sys.pack_start(self._autostart_chk, False, False, 0)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_json = Gtk.Button(label="Abrir quotas.json")
        b_json.get_style_context().add_class("ag-btn")
        b_json.connect("clicked", lambda _b: self.on_open_quotas_json())
        btn_row.pack_start(b_json, False, False, 0)
        b_dir = Gtk.Button(label="Abrir pasta de dados")
        b_dir.get_style_context().add_class("ag-btn")
        b_dir.connect("clicked", lambda _b: open_path_in_desktop(self.export_path.parent))
        btn_row.pack_start(b_dir, False, False, 0)
        card_sys.pack_start(btn_row, False, False, 0)
        wrap.pack_start(card_sys, False, False, 0)

        card_vault = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card_vault.get_style_context().add_class("ag-settings-card")
        vl = Gtk.Label(label="Cofre E2EE (.agvault)", xalign=0)
        vl.get_style_context().add_class("ag-section-title")
        card_vault.pack_start(vl, False, False, 0)
        vdesc = Gtk.Label(
            label="Exporte ou importe logins Google e Codex cifrados com Scrypt + AES-256-GCM para levar ao Windows ou Android.",
            xalign=0,
        )
        vdesc.get_style_context().add_class("ag-muted")
        vdesc.set_line_wrap(True)
        card_vault.pack_start(vdesc, False, False, 0)
        vrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b_vexp = Gtk.Button(label="Exportar logins (.agvault)")
        b_vexp.get_style_context().add_class("ag-btn")
        b_vexp.set_sensitive(not self.demo_mode)
        b_vexp.connect("clicked", lambda _b: self._prompt_vault_export())
        vrow.pack_start(b_vexp, False, False, 0)
        b_vimp = Gtk.Button(label="Importar logins (.agvault)")
        b_vimp.get_style_context().add_class("ag-btn")
        b_vimp.set_sensitive(not self.demo_mode)
        b_vimp.connect("clicked", lambda _b: self._prompt_vault_import())
        vrow.pack_start(b_vimp, False, False, 0)
        card_vault.pack_start(vrow, False, False, 0)
        wrap.pack_start(card_vault, False, False, 0)

        self._sync_style_visibility()
        scroll.add(pane_bg)
        return scroll

    def _build_about_page(self) -> Gtk.Widget:
        pane_bg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        pane_bg.get_style_context().add_class("ag-main-pane")
        wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._about_wrap = wrap
        pane_bg.pack_start(wrap, True, True, 0)

        title = Gtk.Label(label="Sobre e Atualizacoes", xalign=0)
        title.get_style_context().add_class("ag-page-title")
        title.set_margin_bottom(12)
        wrap.pack_start(title, False, False, 0)

        card_app = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card_app.get_style_context().add_class("ag-settings-card")
        at = Gtk.Label(label=f"{constants.APP_NAME} v{constants.APP_VERSION}", xalign=0)
        at.get_style_context().add_class("ag-section-title")
        card_app.pack_start(at, False, False, 0)
        repo_str = str(self._settings.get("github_repo") or constants.GITHUB_REPO)
        card_app.pack_start(Gtk.Label(label=f"Repositorio oficial: github.com/{repo_str}", xalign=0), False, False, 0)
        card_app.pack_start(Gtk.Label(label="Protocolo: API Cloud Code somente leitura (zero geracao ou wakeup)", xalign=0), False, False, 0)
        card_app.pack_start(Gtk.Label(label="Tokens salvos localmente com chmod 600. Zero segredos no repositorio.", xalign=0), False, False, 0)
        gpu = Path(__file__).resolve().parents[2] / "gpu" / "ag_quota_monitor"
        if gpu.is_file():
            open_gpu = Gtk.Button(label="Abrir painel Liquid Glass • 500 medidores")
            open_gpu.get_style_context().add_class("ag-btn-primary")
            open_gpu.connect("clicked", lambda _: subprocess.Popen([str(gpu)], start_new_session=True))
            card_app.pack_start(open_gpu, False, False, 0)
        wrap.pack_start(card_app, False, False, 0)

        card_ota = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card_ota.get_style_context().add_class("ag-settings-card")
        ot = Gtk.Label(label="Atualizações do Linux • painel GPU e gerenciador GTK (GitHub Releases)", xalign=0)
        ot.get_style_context().add_class("ag-section-title")
        card_ota.pack_start(ot, False, False, 0)

        self._ota_auto_chk = Gtk.CheckButton(label="Verificar novas releases automaticamente ao iniciar")
        self._ota_auto_chk.set_active(bool(self._settings.get("check_updates_on_start", True)))
        self._ota_auto_chk.connect("toggled", self._on_ota_auto_toggled)
        card_ota.pack_start(self._ota_auto_chk, False, False, 0)

        self._ota_status_lbl = Gtk.Label(label=self._ota_status_text, xalign=0)
        self._ota_status_lbl.get_style_context().add_class("ag-subtitle")
        self._ota_status_lbl.set_line_wrap(True)
        card_ota.pack_start(self._ota_status_lbl, False, False, 0)

        self._ota_notes_lbl = Gtk.Label(label="", xalign=0)
        self._ota_notes_lbl.get_style_context().add_class("ag-muted")
        self._ota_notes_lbl.set_line_wrap(True)
        self._ota_notes_lbl.set_no_show_all(True)
        card_ota.pack_start(self._ota_notes_lbl, False, False, 0)

        ota_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._ota_check_btn = Gtk.Button(label="Verificar atualizacoes")
        self._ota_check_btn.get_style_context().add_class("ag-btn")
        self._ota_check_btn.connect("clicked", lambda _b: self.on_check_updates())
        ota_btns.pack_start(self._ota_check_btn, False, False, 0)

        self._ota_install_btn = Gtk.Button(label="Baixar e instalar atualizacao")
        self._ota_install_btn.get_style_context().add_class("ag-btn")
        self._ota_install_btn.get_style_context().add_class("ag-btn-primary")
        self._ota_install_btn.set_no_show_all(True)
        self._ota_install_btn.connect("clicked", lambda _b: self.on_install_update())
        ota_btns.pack_start(self._ota_install_btn, False, False, 0)
        card_ota.pack_start(ota_btns, False, False, 0)

        wrap.pack_start(card_ota, False, False, 0)

        b_quit = Gtk.Button(label="Encerrar aplicativo")
        b_quit.get_style_context().add_class("ag-btn")
        b_quit.get_style_context().add_class("ag-btn-danger")
        b_quit.set_halign(Gtk.Align.START)
        b_quit.connect("clicked", lambda _b: self.on_quit())
        wrap.pack_start(b_quit, False, False, 6)
        return pane_bg

    def show_page(self, page: str) -> None:
        self._active_page = page
        self._stack.set_visible_child_name(page)
        for key, btn in self._nav_buttons.items():
            ctx = btn.get_style_context()
            if key == page:
                ctx.add_class("ag-nav-btn-active")
            else:
                ctx.remove_class("ag-nav-btn-active")

    def present_page(self, page: str = "accounts") -> None:
        self.show_all()
        if not self._banner_state:
            self._banner_box.hide()
        if not self._selected_email:
            self._detail_pane.hide()
        if not (self._payload and len(self._payload.get("accounts") or []) >= 2):
            self._best_strip.hide()
        if self._settings.get("window_chart_style") != "table":
            self._table_header.hide()
        if self._release_info and self._release_info.has_update:
            self._ota_install_btn.set_no_show_all(False)
            self._ota_install_btn.show_all()
            if self._release_info.notes:
                self._ota_notes_lbl.set_no_show_all(False)
                self._ota_notes_lbl.show()
        else:
            self._ota_install_btn.hide()
            self._ota_notes_lbl.hide()
        self._sync_style_visibility()
        self.show_page(page)
        self.present()

    def _sync_filter_buttons(self) -> None:
        for key, btn in self._filter_btns.items():
            ctx = btn.get_style_context()
            if key == self._status_filter:
                ctx.add_class("ag-filter-chip-active")
            else:
                ctx.remove_class("ag-filter-chip-active")

    def _sync_theme_controls(self) -> None:
        cur_mode = str(self._settings.get("appearance_mode", "system"))
        cur_theme = str(self._settings.get("theme_id", "antigravity-slate"))
        for mk, btn in self._mode_btns.items():
            ctx = btn.get_style_context()
            if mk == cur_mode:
                ctx.add_class("ag-filter-chip-active")
            else:
                ctx.remove_class("ag-filter-chip-active")
        for tk, btn in self._theme_cards.items():
            ctx = btn.get_style_context()
            if tk == cur_theme:
                ctx.add_class("ag-style-card-active")
            else:
                ctx.remove_class("ag-style-card-active")

    def _on_pick_mode(self, mode_key: str) -> None:
        self._settings["appearance_mode"] = mode_key
        self._sync_theme_controls()
        self.on_theme_change(str(self._settings.get("theme_id", "antigravity-slate")), mode_key)

    def _on_pick_theme(self, theme_id: str) -> None:
        self._settings["theme_id"] = theme_id
        self._sync_theme_controls()
        self.on_theme_change(theme_id, str(self._settings.get("appearance_mode", "system")))

    def sync_appearance_settings(self, theme_id: str, mode: str) -> None:
        self._settings["theme_id"] = theme_id
        self._settings["appearance_mode"] = mode
        self._sync_theme_controls()
        self.queue_draw()

    def _on_liquid_glass_toggled(self, chk: Gtk.CheckButton) -> None:
        enabled = chk.get_active()
        self._settings["liquid_glass"] = enabled
        if self.on_liquid_glass_change is not None:
            self.on_liquid_glass_change(enabled)
        else:
            self.on_settings_change({"liquid_glass": enabled})
        self.queue_draw()

    def _open_style_gallery(self, target: str) -> None:
        if self._gallery_win is not None:
            try:
                self._gallery_win.destroy()
            except Exception:
                pass
        cur_key = str(
            self._settings.get("tray_chart_style" if target == "tray" else "window_chart_style", "circular")
        )

        def _on_favs(next_favs: List[str]) -> None:
            self._settings["favorite_chart_styles"] = next_favs
            self.on_settings_change({"favorite_chart_styles": next_favs})
            self._refresh_live_preview()

        self._gallery_win = MeterGalleryWindow(
            self,
            target=target,
            current_style=cur_key,
            favorite_styles=list(self._settings.get("favorite_chart_styles") or []),
            recent_styles=list(self._settings.get("recent_chart_styles") or []),
            on_apply=self._on_pick_style,
            on_favorites_change=_on_favs,
        )

    def _sync_style_visibility(self) -> None:
        same = bool(self._settings.get("same_chart_style", True))
        self._style_same_box.set_visible(same)
        self._style_split_box.set_visible(not same)
        if same:
            self._style_same_box.show_all()
        else:
            self._style_split_box.show_all()
        cur_tray = str(self._settings.get("tray_chart_style", "circular"))
        cur_win = str(self._settings.get("window_chart_style", "circular"))
        if self._style_summary_lbl is not None:
            names = {k: t for k, t, _ in constants.CHART_STYLES}
            if same:
                self._style_summary_lbl.set_text(f"Atual: {names.get(cur_win, cur_win)}")
            else:
                self._style_summary_lbl.set_text(f"Tray: {names.get(cur_tray, cur_tray)} · Janela: {names.get(cur_win, cur_win)}")
        for mapping, active_key in (
            (self._style_cards_same, cur_win),
            (self._style_cards_tray, cur_tray),
            (self._style_cards_win, cur_win),
        ):
            for key, btn in mapping.items():
                ctx = btn.get_style_context()
                if key == active_key:
                    ctx.add_class("ag-style-card-active")
                else:
                    ctx.remove_class("ag-style-card-active")

    def _on_same_style_toggled(self, chk: Gtk.CheckButton) -> None:
        same = chk.get_active()
        updates: Dict[str, Any] = {"same_chart_style": same}
        if same:
            updates["tray_chart_style"] = self._settings.get("window_chart_style", "circular")
        self._settings.update(updates)
        self._sync_style_visibility()
        self.on_settings_change(updates)
        self._render_accounts_grid()

    def _on_pick_style(self, target: str, style_key: str) -> None:
        recs = [style_key] + [x for x in (self._settings.get("recent_chart_styles") or []) if x != style_key]
        recs = recs[:6]
        updates: Dict[str, Any] = {"recent_chart_styles": recs}
        if target == "same":
            updates.update({"tray_chart_style": style_key, "window_chart_style": style_key})
        elif target == "tray":
            updates["tray_chart_style"] = style_key
        else:
            updates["window_chart_style"] = style_key
        self._settings.update(updates)
        if "recent" in self._style_cat_btns:
            self._style_cat_btns["recent"].set_label(f"Recentes ({len(recs)})")
        self._last_cols = 0
        self._sync_style_visibility()
        self._refresh_live_preview()
        self.on_settings_change(updates)
        self._render_accounts_grid()

    def _on_cfg_interval_changed(self, combo: Gtk.ComboBoxText) -> None:
        aid = combo.get_active_id()
        if aid:
            secs = int(aid)
            self._settings["refresh_interval_sec"] = secs
            self.on_settings_change({"refresh_interval_sec": secs})

    def _on_argon_toggled(self, chk: Gtk.CheckButton) -> None:
        val = chk.get_active()
        self._settings["show_argon_in_pro"] = val
        self.on_settings_change({"show_argon_in_pro": val})
        self._render_accounts_grid()

    def _on_autostart_toggled(self, chk: Gtk.CheckButton) -> None:
        enabled = chk.get_active()
        autostart.set_autostart_enabled(enabled)
        self._settings["autostart"] = enabled
        self.on_settings_change({"autostart": enabled})

    def _ask_vault_password(self, title: str, confirm: bool) -> Optional[str]:
        dlg = Gtk.Dialog(title=title, transient_for=self, flags=Gtk.DialogFlags.MODAL)
        dlg.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OK, Gtk.ResponseType.OK)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_border_width(12)
        lbl = Gtk.Label(label="Informe a senha mestra do cofre .agvault (min. 6 caracteres):", xalign=0)
        box.pack_start(lbl, False, False, 0)
        e1 = Gtk.Entry()
        e1.set_visibility(False)
        e1.set_activates_default(True)
        e1.set_placeholder_text("Senha mestra")
        box.pack_start(e1, False, False, 0)
        e2: Optional[Gtk.Entry] = None
        if confirm:
            e2 = Gtk.Entry()
            e2.set_visibility(False)
            e2.set_activates_default(True)
            e2.set_placeholder_text("Confirme a senha mestra")
            box.pack_start(e2, False, False, 0)
        dlg.set_default_response(Gtk.ResponseType.OK)
        dlg.show_all()
        resp = dlg.run()
        p1 = e1.get_text()
        p2 = e2.get_text() if e2 is not None else p1
        dlg.destroy()
        if resp != Gtk.ResponseType.OK:
            return None
        if confirm and p1 != p2:
            self.show_banner("error", "As senhas do cofre nao conferem.", auto_hide_sec=6)
            return None
        return p1

    def _prompt_vault_export(self) -> None:
        fc = Gtk.FileChooserDialog(
            title="Exportar cofre E2EE (.agvault)",
            parent=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        fc.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        fc.set_do_overwrite_confirmation(True)
        fc.set_current_name("nexus-quotas.agvault")
        flt = Gtk.FileFilter()
        flt.set_name("Cofre Antigravity (.agvault)")
        flt.add_pattern("*.agvault")
        fc.add_filter(flt)
        resp = fc.run()
        path = fc.get_filename()
        fc.destroy()
        if resp != Gtk.ResponseType.OK or not path:
            return
        pwd = self._ask_vault_password("Proteger cofre .agvault", confirm=True)
        if pwd is not None:
            self.on_export_vault(path, pwd)

    def _prompt_vault_import(self) -> None:
        fc = Gtk.FileChooserDialog(
            title="Importar cofre E2EE (.agvault)",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
        )
        fc.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        flt = Gtk.FileFilter()
        flt.set_name("Cofre Antigravity (.agvault)")
        flt.add_pattern("*.agvault")
        fc.add_filter(flt)
        resp = fc.run()
        path = fc.get_filename()
        fc.destroy()
        if resp != Gtk.ResponseType.OK or not path:
            return
        pwd = self._ask_vault_password("Abrir cofre .agvault", confirm=False)
        if pwd is not None:
            self.on_import_vault(path, pwd)

    def _on_ota_auto_toggled(self, chk: Gtk.CheckButton) -> None:
        val = chk.get_active()
        self._settings["check_updates_on_start"] = val
        self.on_settings_change({"check_updates_on_start": val})

    def _on_sort_changed(self, combo: Gtk.ComboBoxText) -> None:
        key = combo.get_active_id()
        if key:
            self._settings["sort_by"] = key
            self.on_settings_change({"sort_by": key})
            self._render_accounts_grid()

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._search_text = entry.get_text().strip().lower()
        self._render_accounts_grid()

    def _set_filter(self, key: str) -> None:
        self._status_filter = key
        self._sync_filter_buttons()
        self._render_accounts_grid()

    def sync_sort_setting(self, sort_by: str) -> None:
        self._settings["sort_by"] = sort_by
        for i, (k, _) in enumerate(SORT_OPTIONS):
            if k == sort_by:
                self._sort_combo.set_active(i)
                break
        self._render_accounts_grid()

    def _select_best_account(self, _btn: Gtk.Button) -> None:
        if not self._payload:
            return
        target = _find_active_local_account(self._payload.get("accounts") or [])
        email = str(target["email"]) if target else str(self._payload.get("best_account") or "")
        if email:
            self._selected_email = email
            self._render_detail_pane()
            self._render_accounts_grid()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        if not self.demo_mode:
            self._refresh_btn.set_sensitive(not busy)
            self._refresh_btn.set_label("Atualizando..." if busy else "Atualizar agora")

    def show_banner(self, kind: str, text: str, *, show_cancel: bool = False, auto_hide_sec: int = 0) -> None:
        self._banner_state = (kind, text, show_cancel)
        ctx = self._banner_box.get_style_context()
        ctx.remove_class("ag-banner-error")
        ctx.remove_class("ag-banner-ok")
        if kind == "error":
            ctx.add_class("ag-banner-error")
        elif kind == "ok":
            ctx.add_class("ag-banner-ok")
        self._banner_lbl.set_text(text)
        self._banner_cancel_btn.set_visible(show_cancel)
        self._banner_box.show()
        self._banner_lbl.show()
        if auto_hide_sec > 0:
            expected = text
            GLib.timeout_add_seconds(
                auto_hide_sec,
                lambda: (self.clear_banner() if self._banner_state and self._banner_state[1] == expected else None, False)[1],
            )

    def clear_banner(self) -> None:
        self._banner_state = None
        self._banner_box.hide()

    def set_ota_status(self, message: str, *, busy: bool = False, release: Optional[updater.ReleaseInfo] = None) -> None:
        self._ota_busy = busy
        self._ota_status_text = message
        self._ota_status_lbl.set_text(message)
        self._ota_check_btn.set_sensitive(not busy)
        if release is not None:
            self._release_info = release
        if self._release_info and self._release_info.has_update:
            self._sidebar_ota_lbl.set_text(f"Nova versao: v{self._release_info.version}")
            self._ota_install_btn.set_sensitive(not busy and bool(self._release_info.deb_url))
            self._ota_install_btn.set_no_show_all(False)
            self._ota_install_btn.show_all()
            if self._release_info.notes:
                clean_notes = self._release_info.notes.replace("\\n", "\n")
                self._ota_notes_lbl.set_text(clean_notes[:480])
                self._ota_notes_lbl.set_no_show_all(False)
                self._ota_notes_lbl.show()
        else:
            self._sidebar_ota_lbl.set_text("")
            self._ota_install_btn.hide()
            self._ota_notes_lbl.hide()

    def update_payload(self, payload: Dict[str, Any]) -> None:
        self._payload = payload
        s = payload.get("summary") or {}
        self._sidebar_status_lbl.set_text(f"{s.get('total', 0)} contas · {s.get('ok', 0)} OK")
        self._render_accounts_grid()
        if self._selected_email:
            self._render_detail_pane()

    def _filtered_accounts(self) -> List[Dict[str, Any]]:
        if not self._payload:
            return []
        accs = store.sort_account_snapshots(
            list(self._payload.get("accounts") or []),
            str(self._settings.get("sort_by", "best_quota")),
        )
        out: List[Dict[str, Any]] = []
        for a in accs:
            st = a.get("status", "")
            is_stale = bool(a.get("is_stale"))
            if self._status_filter == "ok" and st != "ok":
                continue
            if self._status_filter == "cache" and not is_stale:
                continue
            if self._status_filter == "no_quota" and st != "no_quota":
                continue
            if self._status_filter == "relogin" and st != "needs_relogin":
                continue
            if self._search_text:
                q = self._search_text
                hay = f"{a.get('email','')} {a.get('label','')} {a.get('plan_name','')} {a.get('provider','')} {a.get('family_group','')} {_family_role_label(a.get('family_role'))} {st}".lower()
                if q not in hay:
                    continue
            out.append(a)
        return out

    def _render_account_card(self, acc: Dict[str, Any], style: str) -> Gtk.Widget:
        email = str(acc.get("email") or "")
        is_codex = acc.get("provider") == "codex"
        is_highlight = bool(acc.get("is_active_local")) and not is_codex
        is_sel = email == self._selected_email
        status = acc.get("status", "pending")
        groups = acc.get("groups") or {}
        show_argon = bool(self._settings.get("show_argon_in_pro", True))
        sort_by = str(self._settings.get("sort_by", "best_quota"))

        if style == "table":
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            row.set_hexpand(True)
            row.get_style_context().add_class("ag-compact-table-row")
            if is_highlight:
                row.get_style_context().add_class("ag-compact-table-row-best")
            if is_sel:
                row.get_style_context().add_class("ag-card-selected")

            nm = Gtk.Label(label=short_email_name(acc), xalign=0)
            nm.get_style_context().add_class("ag-compact-name")
            nm.set_ellipsize(Pango.EllipsizeMode.END)
            nm.set_tooltip_text(email)
            row.pack_start(nm, True, True, 0)

            pl = Gtk.Label(label=short_plan_name(acc.get("plan_name"), acc.get("tier")) or "N/D", xalign=0.5)
            pl.get_style_context().add_class("ag-compact-sub")
            pl.set_size_request(52, -1)
            row.pack_start(pl, False, False, 0)

            st_txt, st_cls, _ = status_info(acc)
            sl = Gtk.Label(label=st_txt, xalign=0.5)
            sl.get_style_context().add_class("ag-compact-sub")
            sl.get_style_context().add_class(st_cls)
            sl.set_size_request(62, -1)
            row.pack_start(sl, False, False, 0)

            if is_codex:
                cxm = _extract_group_metrics(groups.get("codex") or {}, show_argon=False, compact=False, table_mode=True)
                tbl_m = (cxm[:2] + [("", None, "", ""), ("", None, "", "")])[:4]
            else:
                gm = _extract_group_metrics(groups.get("gemini") or {}, show_argon=False, compact=False, table_mode=True)
                cm = _extract_group_metrics(groups.get("claude_gpt") or {}, show_argon=False, compact=False, table_mode=True)
                tbl_m = (gm[:2] + cm[:2])[:4]
            row.pack_start(charts.build_group_widget("table", tbl_m, compact=False), False, False, 0)

            rst = Gtk.Label(label=_earliest_reset_for_account(acc, sort_by=sort_by) or "N/D", xalign=1)
            rst.get_style_context().add_class("ag-compact-sub")
            rst.set_size_request(52, -1)
            row.pack_end(rst, False, False, 0)

            ev = Gtk.EventBox()
            ev.add(row)
            ev.connect("button-press-event", lambda _w, _e, em=email: self._select_account(em))
            return ev

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        ctx = card.get_style_context()
        ctx.add_class("ag-card")
        if is_highlight:
            ctx.add_class("ag-card-best")
        if is_sel:
            ctx.add_class("ag-card-selected")
        elif status in ("needs_relogin", "location_unsupported"):
            ctx.add_class("ag-card-err")

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        em_lbl = Gtk.Label(label=str(acc.get("label") or email), xalign=0)
        em_lbl.get_style_context().add_class("ag-email")
        em_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        em_lbl.set_tooltip_text(email)
        top.pack_start(em_lbl, True, True, 0)

        if acc.get("is_active_local"):
            top.pack_start(_make_chip("Ativa aqui", "ag-chip-active"), False, False, 0)
        if is_codex:
            top.pack_start(_make_chip("Codex", "ag-chip-codex"), False, False, 0)
        role_txt = _family_role_label(acc.get("family_role"))
        if role_txt:
            top.pack_start(_make_chip(role_txt, "ag-chip-role"), False, False, 0)
        trial_info = _trial_chip_info(acc)
        if trial_info:
            top.pack_start(_make_chip(trial_info[0], trial_info[1]), False, False, 0)
        plan = short_plan_name(acc.get("plan_name"), acc.get("tier"))
        if plan:
            top.pack_start(_make_chip(plan, "ag-chip-plan"), False, False, 0)
        st_txt, _, st_chip = status_info(acc)
        top.pack_start(_make_chip(st_txt, st_chip), False, False, 0)
        card.pack_start(top, False, False, 0)

        if groups:
            grid_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            grid_box.set_homogeneous(True)
            if is_codex:
                cx_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                cxt = Gtk.Label(label="CHATGPT / CODEX", xalign=0)
                cxt.get_style_context().add_class("ag-group-title")
                cx_col.pack_start(cxt, False, False, 0)
                cx_m = _extract_group_metrics(groups.get("codex") or {}, show_argon=False, compact=False)
                cx_col.pack_start(charts.build_group_widget(style, cx_m, compact=False), False, False, 0)
                grid_box.pack_start(cx_col, True, True, 0)

                rst_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                rst_box.get_style_context().add_class("ag-reset-box")
                rst_box.set_valign(Gtk.Align.CENTER)
                rt_title = Gtk.Label(label="PROXIMO RESET", xalign=0)
                rt_title.get_style_context().add_class("ag-group-title")
                rst_box.pack_start(rt_title, False, False, 0)
                cdx_g = groups.get("codex") or {}
                for slot_key, slot_lbl in (("window_5h", "5h"), ("window_weekly", "Sem")):
                    w = cdx_g.get(slot_key)
                    rtxt = format_reset_short(w.get("reset_time")) if isinstance(w, dict) else ""
                    rr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                    rl = Gtk.Label(label=slot_lbl, xalign=0)
                    rl.get_style_context().add_class("ag-muted")
                    rv = Gtk.Label(label=rtxt or "N/D", xalign=1)
                    rv.get_style_context().add_class("ag-compact-sub")
                    rr.pack_start(rl, True, True, 0)
                    rr.pack_end(rv, False, False, 0)
                    rst_box.pack_start(rr, False, False, 0)
                grid_box.pack_start(rst_box, True, True, 0)
            else:
                gem_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                gt = Gtk.Label(label="GEMINI", xalign=0)
                gt.get_style_context().add_class("ag-group-title")
                gem_col.pack_start(gt, False, False, 0)
                gem_m = _extract_group_metrics(groups.get("gemini") or {}, show_argon=show_argon, compact=False)
                gem_col.pack_start(charts.build_group_widget(style, gem_m, compact=False), False, False, 0)
                grid_box.pack_start(gem_col, True, True, 0)

                c3p_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                ct = Gtk.Label(label="CLAUDE / GPT", xalign=0)
                ct.get_style_context().add_class("ag-group-title")
                c3p_col.pack_start(ct, False, False, 0)
                c3p_m = _extract_group_metrics(groups.get("claude_gpt") or {}, show_argon=False, compact=False)
                c3p_col.pack_start(charts.build_group_widget(style, c3p_m, compact=False), False, False, 0)
                grid_box.pack_start(c3p_col, True, True, 0)
            card.pack_start(grid_box, False, False, 0)
        elif acc.get("error_message"):
            er = Gtk.Label(label=str(acc["error_message"]), xalign=0)
            er.get_style_context().add_class("ag-subtitle")
            er.set_line_wrap(True)
            card.pack_start(er, False, False, 0)

        ev = Gtk.EventBox()
        ev.add(card)
        ev.connect("button-press-event", lambda _w, _e, em=email: self._select_account(em))
        return ev

    def _select_account(self, email: str) -> None:
        self._selected_email = email
        self._editing_label = False
        self._confirm_delete = False
        self._render_detail_pane()
        self._render_accounts_grid()

    def _render_accounts_grid(self) -> None:
        if not self._payload:
            return
        style = str(self._settings.get("window_chart_style", "circular"))
        cols = self._compute_cols()
        self._last_cols = cols
        self._flow_box.set_min_children_per_line(cols)
        self._flow_box.set_max_children_per_line(cols)
        self._flow_box.set_row_spacing(0 if style == "table" else 10)
        self._flow_box.set_column_spacing(0 if style == "table" else 10)

        # Atualiza contagem nos chips de filtro.
        s = self._payload.get("summary") or {}
        counts = {
            "all": s.get("total", 0),
            "ok": s.get("ok", 0),
            "cache": s.get("stale", 0),
            "no_quota": s.get("no_quota", 0),
            "relogin": s.get("needs_relogin", 0),
        }
        for key, lbl in FILTER_OPTIONS:
            self._filter_btns[key].set_label(f"{lbl} ({counts[key]})" if key in ("all", "ok") or counts[key] else lbl)

        all_accs = self._payload.get("accounts") or []
        active_acc = _find_active_local_account(all_accs)
        if active_acc and len(all_accs) >= 2:
            a_em = str(active_acc.get("email") or "")
            g = active_acc.get("groups") or {}
            g5 = (g.get("gemini") or {}).get("window_5h", {}).get("remaining_pct")
            gw = (g.get("gemini") or {}).get("window_weekly", {}).get("remaining_pct")
            c5 = (g.get("claude_gpt") or {}).get("window_5h", {}).get("remaining_pct")
            self._best_strip_lbl.set_markup(
                f"<b>Conectada neste PC:</b> {GLib.markup_escape_text(a_em)}  ·  "
                f"Gemini 5h: {charts.fmt_pct(g5)}  ·  Sem: {charts.fmt_pct(gw)}  ·  Claude 5h: {charts.fmt_pct(c5)}"
            )
            self._best_strip.show_all()
        else:
            self._best_strip.hide()

        _clear_box(self._table_header)
        if style == "table":
            lbl_a = Gtk.Label(label="CONTA", xalign=0)
            lbl_a.get_style_context().add_class("ag-group-title")
            self._table_header.pack_start(lbl_a, True, True, 0)
            for txt, width in (("PLANO", 52), ("STATUS", 62), ("G 5h", 54), ("G Sem", 54), ("C 5h", 54), ("C Sem", 54), ("RESET", 52)):
                lb = Gtk.Label(label=txt, xalign=0.5)
                lb.get_style_context().add_class("ag-group-title")
                lb.set_size_request(width, -1)
                self._table_header.pack_start(lb, False, False, 0)
            self._table_header.show_all()
        else:
            self._table_header.hide()

        _clear_box(self._flow_box)
        accounts = self._filtered_accounts()
        if not accounts:
            msg = "Nenhuma conta cadastrada ainda. Clique em + Adicionar conta." if not all_accs else "Nenhuma conta corresponde ao filtro atual."
            empty = Gtk.Label(label=msg)
            empty.get_style_context().add_class("ag-subtitle")
            empty.set_margin_top(24)
            self._flow_box.add(empty)
        else:
            for acc in accounts:
                self._flow_box.add(self._render_account_card(acc, style))
        self._flow_box.show_all()

    def _render_detail_pane(self) -> None:
        _clear_box(self._detail_pane)
        if not self._selected_email or not self._payload:
            self._detail_pane.hide()
            return
        acc = next((a for a in self._payload.get("accounts") or [] if a.get("email") == self._selected_email), None)
        if not acc:
            self._selected_email = None
            self._detail_pane.hide()
            return
        email = str(acc["email"])

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        ht = Gtk.Label(label="Detalhes da conta", xalign=0)
        ht.get_style_context().add_class("ag-section-title")
        head.pack_start(ht, True, True, 0)
        btn_x = _make_icon_button("window-close-symbolic", "Fechar painel de detalhes", "ag-btn-ghost")
        btn_x.connect("clicked", lambda _b: (setattr(self, "_selected_email", None), self._detail_pane.hide(), self._render_accounts_grid()))
        head.pack_end(btn_x, False, False, 0)
        self._detail_pane.pack_start(head, False, False, 0)

        em_lbl = Gtk.Label(label=email, xalign=0)
        em_lbl.get_style_context().add_class("ag-email")
        em_lbl.set_line_wrap(True)
        em_lbl.set_selectable(True)
        self._detail_pane.pack_start(em_lbl, False, False, 0)

        st_txt, _, st_cls = status_info(acc)
        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        if acc.get("plan_name"):
            chips.pack_start(_make_chip(str(acc["plan_name"]), "ag-chip-plan"), False, False, 0)
        chips.pack_start(_make_chip(st_txt, st_cls), False, False, 0)
        self._detail_pane.pack_start(chips, False, False, 0)

        meta_lines = [
            f"Fonte: {acc.get('data_source') or 'N/D'}",
            f"Leitura: {format_short_time(acc.get('last_fetched_at'))}",
            f"Auth: {acc.get('auth_source') or 'oauth'}",
        ]
        if acc.get("is_active_local"):
            meta_lines.append("Status local: Ativa neste PC")
        r_txt = _family_role_label(acc.get("family_role"))
        if r_txt:
            fg_txt = f" ({acc['family_group']})" if acc.get("family_group") else ""
            meta_lines.append(f"Plano: {r_txt}{fg_txt}")
        if acc.get("is_trial"):
            end_s = acc.get("trial_ends_at") or "data nao informada"
            meta_lines.append(f"Teste gratis: ate {end_s}")
        meta = Gtk.Label(label="\n".join(meta_lines), xalign=0)
        meta.get_style_context().add_class("ag-muted")
        self._detail_pane.pack_start(meta, False, False, 0)

        if acc.get("error_message"):
            er = Gtk.Label(label=str(acc["error_message"]), xalign=0)
            er.get_style_context().add_class("ag-subtitle")
            er.set_line_wrap(True)
            self._detail_pane.pack_start(er, False, False, 0)

        if not self.demo_mode:
            if self._editing_label:
                form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                ent = Gtk.Entry()
                ent.set_text(str(acc.get("label") or ""))
                ent.set_placeholder_text("Apelido opcional")
                ent.get_style_context().add_class("ag-search")
                form.pack_start(ent, False, False, 0)

                role_combo = Gtk.ComboBoxText()
                role_opts = (("unknown", "Papel: nao informado"), ("owner", "Titular do plano"), ("member", "Membro da familia"))
                cur_role = str(acc.get("family_role") or "unknown")
                r_idx = 0
                for idx, (rk, rl) in enumerate(role_opts):
                    role_combo.append(rk, rl)
                    if rk == cur_role:
                        r_idx = idx
                role_combo.set_active(r_idx)
                form.pack_start(role_combo, False, False, 0)

                grp_ent = Gtk.Entry()
                grp_ent.set_text(str(acc.get("family_group") or ""))
                grp_ent.set_placeholder_text("Grupo / vinculo (ex.: Familia 01)")
                grp_ent.get_style_context().add_class("ag-search")
                form.pack_start(grp_ent, False, False, 0)

                chk_trial = Gtk.CheckButton(label="Conta em teste gratis (manual)")
                chk_trial.set_active(bool(acc.get("is_trial", False)))
                form.pack_start(chk_trial, False, False, 0)

                trial_ent = Gtk.Entry()
                trial_ent.set_text(str(acc.get("trial_ends_at") or ""))
                trial_ent.set_placeholder_text("Fim do teste: AAAA-MM-DD")
                trial_ent.get_style_context().add_class("ag-search")
                form.pack_start(trial_ent, False, False, 0)

                frow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                bsave = Gtk.Button(label="Salvar dados")
                bsave.get_style_context().add_class("ag-btn")
                bsave.get_style_context().add_class("ag-btn-primary")
                bsave.get_style_context().add_class("ag-btn-small")

                def _save_meta(_b: Gtk.Button, em: str = email) -> None:
                    self._editing_label = False
                    self.on_set_account_meta(
                        em,
                        {
                            "label": ent.get_text(),
                            "family_role": role_combo.get_active_id() or "unknown",
                            "family_group": grp_ent.get_text(),
                            "is_trial": chk_trial.get_active(),
                            "trial_ends_at": trial_ent.get_text(),
                        },
                    )

                bsave.connect("clicked", _save_meta)
                bcanc = Gtk.Button(label="Cancelar")
                bcanc.get_style_context().add_class("ag-btn")
                bcanc.get_style_context().add_class("ag-btn-small")
                bcanc.connect("clicked", lambda _b: (setattr(self, "_editing_label", False), self._render_detail_pane()))
                frow.pack_start(bsave, True, True, 0)
                frow.pack_end(bcanc, False, False, 0)
                form.pack_start(frow, False, False, 0)
                self._detail_pane.pack_start(form, False, False, 0)
            else:
                arow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                b_ref = Gtk.Button(label="Atualizar")
                b_ref.get_style_context().add_class("ag-btn")
                b_ref.get_style_context().add_class("ag-btn-small")
                b_ref.connect("clicked", lambda _b, em=email: self.on_refresh_one(em))
                arow.pack_start(b_ref, False, False, 0)

                b_lbl = Gtk.Button(label="Editar")
                b_lbl.get_style_context().add_class("ag-btn")
                b_lbl.get_style_context().add_class("ag-btn-small")
                b_lbl.connect("clicked", lambda _b: (setattr(self, "_editing_label", True), self._render_detail_pane()))
                arow.pack_start(b_lbl, False, False, 0)

                if acc.get("provider") != "codex":
                    b_rel = Gtk.Button(label="Relogar")
                    b_rel.get_style_context().add_class("ag-btn")
                    b_rel.get_style_context().add_class("ag-btn-small")
                    b_rel.connect("clicked", lambda _b, em=email: self.on_add_account(em))
                    arow.pack_start(b_rel, False, False, 0)
                self._detail_pane.pack_start(arow, False, False, 0)

        m_title = Gtk.Label(label="Modelos individuais", xalign=0)
        m_title.get_style_context().add_class("ag-group-title")
        m_title.set_margin_top(6)
        self._detail_pane.pack_start(m_title, False, False, 0)

        m_scroll = Gtk.ScrolledWindow()
        m_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        m_scroll.set_vexpand(True)
        m_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        models = acc.get("models") or []
        if models:
            for m in models:
                mr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                ml = Gtk.Label(label=str(m.get("display_name") or m.get("model_id")), xalign=0)
                ml.get_style_context().add_class("ag-model-row")
                ml.set_ellipsize(Pango.EllipsizeMode.END)
                mv = Gtk.Label(label=charts.fmt_pct(m.get("remaining_pct")), xalign=1)
                mv.get_style_context().add_class("ag-compact-sub")
                mr.pack_start(ml, True, True, 0)
                mr.pack_end(mv, False, False, 0)
                m_box.pack_start(mr, False, False, 0)
        else:
            m_box.pack_start(Gtk.Label(label="Sem detalhe por modelo nesta leitura.", xalign=0), False, False, 0)
        m_scroll.add(m_box)
        self._detail_pane.pack_start(m_scroll, True, True, 0)

        if not self.demo_mode:
            if self._confirm_delete:
                crow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                by = Gtk.Button(label="Confirmar remocao")
                by.get_style_context().add_class("ag-btn")
                by.get_style_context().add_class("ag-btn-danger")
                by.get_style_context().add_class("ag-btn-small")
                by.connect("clicked", lambda _b, em=email: (setattr(self, "_confirm_delete", False), setattr(self, "_selected_email", None), self.on_remove_account(em)))
                bn = Gtk.Button(label="Cancelar")
                bn.get_style_context().add_class("ag-btn")
                bn.get_style_context().add_class("ag-btn-small")
                bn.connect("clicked", lambda _b: (setattr(self, "_confirm_delete", False), self._render_detail_pane()))
                crow.pack_start(by, True, True, 0)
                crow.pack_end(bn, False, False, 0)
                self._detail_pane.pack_end(crow, False, False, 0)
            else:
                b_del = Gtk.Button(label="Remover conta")
                b_del.get_style_context().add_class("ag-btn")
                b_del.get_style_context().add_class("ag-btn-danger")
                b_del.get_style_context().add_class("ag-btn-small")
                b_del.connect("clicked", lambda _b: (setattr(self, "_confirm_delete", True), self._render_detail_pane()))
                self._detail_pane.pack_end(b_del, False, False, 0)

        self._detail_pane.show_all()
