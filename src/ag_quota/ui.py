"""Janela popup GTK 3 (dark glass) para visualização de 20+ contas Antigravity."""

from __future__ import annotations

import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from . import autostart, constants, store, tray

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
    ("next_reset", "Reset mais próximo"),
    ("email", "E-mail A–Z"),
)


def format_reset_text(reset_iso: Optional[str]) -> str:
    """Formata reset ISO 8601 como horário local + contagem regressiva curta."""
    if not reset_iso:
        return "Sem reset"
    ts = store.parse_iso_timestamp(reset_iso)
    if ts is None:
        return "N/D"
    now = time.time()
    diff = int(ts - now)
    local_dt = datetime.fromtimestamp(ts)
    now_dt = datetime.fromtimestamp(now)
    if local_dt.date() == now_dt.date():
        clock = local_dt.strftime("%H:%M")
    else:
        clock = local_dt.strftime("%d/%m %H:%M")

    if diff <= 0:
        return f"agora ({clock})"
    if diff < 3600:
        mins = max(1, diff // 60)
        return f"em {mins}m ({clock})"
    if diff < 86400:
        hours = diff // 3600
        mins = (diff % 3600) // 60
        return f"em {hours}h{mins:02d} ({clock})"
    days = diff // 86400
    hours = (diff % 86400) // 3600
    return f"em {days}d{hours:02d}h ({clock})"


def format_short_time(iso_str: Optional[str]) -> str:
    if not iso_str:
        return "N/D"
    ts = store.parse_iso_timestamp(iso_str)
    if ts is None:
        return "N/D"
    dt = datetime.fromtimestamp(ts)
    now = datetime.now()
    if dt.date() == now.date():
        return dt.strftime("%H:%M:%S")
    return dt.strftime("%d/%m %H:%M")


def _bar_style_class(pct: Optional[float]) -> str:
    if pct is None:
        return "ag-bar-empty"
    if pct >= 50.0:
        return "ag-bar-high"
    if pct >= 20.0:
        return "ag-bar-mid"
    return "ag-bar-low"


def _status_badge(account: Dict[str, Any]) -> Tuple[str, str]:
    status = account.get("status", "pending")
    is_stale = bool(account.get("is_stale"))
    if status == "ok":
        if account.get("data_source") == "fetchAvailableModels":
            return ("Por modelo", "ag-chip-plan")
        return ("OK", "ag-chip-ok")
    if status == "needs_relogin":
        return ("Relogar", "ag-chip-err")
    if status == "no_quota":
        return ("Sem cota", "ag-chip-warn")
    if status == "rate_limited":
        return ("429 · Cache" if is_stale else "Limite 429", "ag-chip-warn")
    if status == "network_error":
        return ("Offline · Cache" if is_stale else "Sem rede", "ag-chip-warn")
    if status == "location_unsupported":
        return ("Região", "ag-chip-err")
    if status == "pending":
        return ("Coletando…", "ag-chip")
    return ("Erro", "ag-chip-err")


class QuotaPopupWindow(Gtk.Window):
    """Janela popup principal exibindo todas as contas cadastradas de uma vez."""

    def __init__(
        self,
        *,
        on_refresh: Callable[[], None],
        on_refresh_one: Callable[[str], None],
        on_add_account: Callable[[Optional[str]], None],
        on_cancel_oauth: Callable[[], None],
        on_import_local: Callable[[], None],
        on_remove_account: Callable[[str], None],
        on_set_label: Callable[[str, str], None],
        on_settings_change: Callable[[Dict[str, Any]], None],
        on_open_quotas_json: Callable[[], None],
        on_quit: Callable[[], None],
        initial_settings: Dict[str, Any],
        export_path: Path,
        demo_mode: bool = False,
    ):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.on_refresh = on_refresh
        self.on_refresh_one = on_refresh_one
        self.on_add_account = on_add_account
        self.on_cancel_oauth = on_cancel_oauth
        self.on_import_local = on_import_local
        self.on_remove_account = on_remove_account
        self.on_set_label = on_set_label
        self.on_settings_change = on_settings_change
        self.on_open_quotas_json = on_open_quotas_json
        self.on_quit = on_quit
        self.export_path = export_path
        self.demo_mode = demo_mode

        self._settings = dict(initial_settings)
        self._payload: Optional[Dict[str, Any]] = None
        self._expanded: set[str] = set()
        self._confirm_delete: Optional[str] = None
        self._editing_label: Optional[str] = None
        self._busy = False
        self._next_refresh_ts = 0.0
        self._search_text = ""
        self._suppress_combo_signals = False
        self._banner_state: Optional[Tuple[str, str, bool]] = None  # (kind, text, show_cancel)

        self.set_title(constants.APP_NAME + (" (Demo 24 contas)" if demo_mode else ""))
        self.set_default_size(580, 660)
        self.set_resizable(True)
        self.set_skip_taskbar_hint(False)
        self.set_position(Gtk.WindowPosition.NONE)
        self.set_role(constants.APP_ID)
        self.set_icon(tray.render_tray_pixbuf("ok", 0.82, 64))
        self.get_style_context().add_class("ag-popup")

        self.connect("delete-event", self._on_delete_event)
        self.connect("key-press-event", self._on_key_press)

        self._load_css()
        self._build_ui()
        # Atualiza contadores de reset a cada 30s sem bater na API.
        GLib.timeout_add_seconds(30, self._on_countdown_tick)

    def _load_css(self) -> None:
        css_path = Path(__file__).resolve().parent / "style.css"
        if css_path.exists():
            provider = Gtk.CssProvider()
            provider.load_from_path(str(css_path))
            screen = Gdk.Screen.get_default()
            if screen is not None:
                Gtk.StyleContext.add_provider_for_screen(
                    screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
                )

    def _build_ui(self) -> None:
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.get_style_context().add_class("ag-root")
        self.add(root)

        # Cabeçalho
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        header.get_style_context().add_class("ag-header")

        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        icon_img = Gtk.Image.new_from_pixbuf(tray.render_tray_pixbuf("ok", 0.82, 34))
        top_row.pack_start(icon_img, False, False, 0)

        title_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        title_lbl = Gtk.Label(label=constants.APP_NAME, xalign=0)
        title_lbl.get_style_context().add_class("ag-title")
        subtitle_text = "Monitor somente leitura (Skuld)"
        if self.demo_mode:
            subtitle_text += " · MODO DEMO (24 contas sintéticas)"
        self._subtitle_lbl = Gtk.Label(label=subtitle_text, xalign=0)
        self._subtitle_lbl.get_style_context().add_class("ag-subtitle")
        title_col.pack_start(title_lbl, False, False, 0)
        title_col.pack_start(self._subtitle_lbl, False, False, 0)
        top_row.pack_start(title_col, True, True, 0)

        btn_hide = Gtk.Button(label="−")
        btn_hide.get_style_context().add_class("ag-btn")
        btn_hide.get_style_context().add_class("ag-btn-ghost")
        btn_hide.set_tooltip_text("Recolher para a bandeja")
        btn_hide.get_accessible().set_name("Recolher para a bandeja")
        btn_hide.connect("clicked", lambda _b: self.hide())
        top_row.pack_end(btn_hide, False, False, 0)

        self._refresh_btn = Gtk.Button(label="↻ Atualizar")
        self._refresh_btn.get_style_context().add_class("ag-btn")
        self._refresh_btn.set_tooltip_text("Atualizar cotas agora (somente leitura)")
        self._refresh_btn.get_accessible().set_name("Atualizar cotas agora")
        self._refresh_btn.connect("clicked", lambda _b: self.on_refresh())
        top_row.pack_end(self._refresh_btn, False, False, 0)

        header.pack_start(top_row, False, False, 0)

        self._summary_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._summary_box.get_style_context().add_class("ag-summary-row")
        header.pack_start(self._summary_box, False, False, 0)

        self._timing_lbl = Gtk.Label(label="Aguardando primeira leitura…", xalign=0)
        self._timing_lbl.get_style_context().add_class("ag-subtitle")
        header.pack_start(self._timing_lbl, False, False, 0)

        root.pack_start(header, False, False, 0)

        # Banner de status e login OAuth
        self._banner_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._banner_box.get_style_context().add_class("ag-banner")
        self._banner_lbl = Gtk.Label(label="", xalign=0)
        self._banner_lbl.set_line_wrap(True)
        self._banner_lbl.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self._banner_box.pack_start(self._banner_lbl, True, True, 0)
        self._banner_cancel_btn = Gtk.Button(label="Cancelar")
        self._banner_cancel_btn.get_style_context().add_class("ag-btn")
        self._banner_cancel_btn.get_style_context().add_class("ag-btn-small")
        self._banner_cancel_btn.connect("clicked", lambda _b: self.on_cancel_oauth())
        self._banner_box.pack_end(self._banner_cancel_btn, False, False, 0)
        self._banner_box.set_no_show_all(True)
        self._banner_box.hide()
        root.pack_start(self._banner_box, False, False, 0)

        # Barra de ações
        action_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        action_row.get_style_context().add_class("ag-toolbar")

        self._add_btn = Gtk.Button(label="+ Adicionar conta")
        self._add_btn.get_style_context().add_class("ag-btn")
        self._add_btn.get_style_context().add_class("ag-btn-primary")
        self._add_btn.set_tooltip_text("Abrir login Google no navegador (OAuth local)")
        self._add_btn.connect("clicked", lambda _b: self.on_add_account(None))
        action_row.pack_start(self._add_btn, False, False, 0)

        self._import_btn = Gtk.Button(label="Importar local")
        self._import_btn.get_style_context().add_class("ag-btn")
        self._import_btn.set_tooltip_text("Importar conta já logada no Antigravity (somente leitura)")
        self._import_btn.connect("clicked", lambda _b: self.on_import_local())
        action_row.pack_start(self._import_btn, False, False, 0)

        spacer = Gtk.Box()
        action_row.pack_start(spacer, True, True, 0)

        lbl_int = Gtk.Label(label="Auto:")
        lbl_int.get_style_context().add_class("ag-subtitle")
        action_row.pack_start(lbl_int, False, False, 0)

        self._interval_combo = Gtk.ComboBoxText()
        current_int = int(self._settings.get("refresh_interval_sec", constants.DEFAULT_REFRESH_INTERVAL_SEC))
        active_idx = 1
        for idx, (secs, text) in enumerate(INTERVAL_OPTIONS):
            self._interval_combo.append(str(secs), text)
            if secs == current_int:
                active_idx = idx
        self._interval_combo.set_active(active_idx)
        self._interval_combo.connect("changed", self._on_interval_changed)
        action_row.pack_start(self._interval_combo, False, False, 0)

        root.pack_start(action_row, False, False, 0)

        # Busca e ordenação
        filter_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        filter_row.set_margin_bottom(8)

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Filtrar por e-mail, apelido ou plano…")
        self._search_entry.get_style_context().add_class("ag-search")
        self._search_entry.connect("search-changed", self._on_search_changed)
        filter_row.pack_start(self._search_entry, True, True, 0)

        self._sort_combo = Gtk.ComboBoxText()
        current_sort = str(self._settings.get("sort_by", "best_quota"))
        sort_idx = 0
        for idx, (key, text) in enumerate(SORT_OPTIONS):
            self._sort_combo.append(key, text)
            if key == current_sort:
                sort_idx = idx
        self._sort_combo.set_active(sort_idx)
        self._sort_combo.connect("changed", self._on_sort_changed)
        filter_row.pack_end(self._sort_combo, False, False, 0)

        root.pack_start(filter_row, False, False, 0)

        # Lista rolável com todas as contas
        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroll.set_propagate_natural_height(False)
        self._scroll.set_vexpand(True)
        self._scroll.get_style_context().add_class("ag-scroll")

        self._list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._scroll.add(self._list_box)
        root.pack_start(self._scroll, True, True, 0)

        # Rodapé
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        footer.get_style_context().add_class("ag-footer")

        self._autostart_chk = Gtk.CheckButton(label="Iniciar com o sistema")
        self._autostart_chk.set_active(autostart.is_autostart_enabled())
        self._autostart_chk.set_sensitive(not self.demo_mode)
        self._autostart_chk.connect("toggled", self._on_autostart_toggled)
        footer.pack_start(self._autostart_chk, False, False, 0)

        btn_quit = Gtk.Button(label="Sair")
        btn_quit.get_style_context().add_class("ag-btn")
        btn_quit.get_style_context().add_class("ag-btn-ghost")
        btn_quit.connect("clicked", lambda _b: self.on_quit())
        footer.pack_end(btn_quit, False, False, 0)

        btn_json = Gtk.Button(label="quotas.json")
        btn_json.get_style_context().add_class("ag-btn")
        btn_json.get_style_context().add_class("ag-btn-ghost")
        btn_json.set_tooltip_text(str(self.export_path))
        btn_json.connect("clicked", lambda _b: self.on_open_quotas_json())
        footer.pack_end(btn_json, False, False, 0)

        if self.demo_mode:
            self._add_btn.set_sensitive(False)
            self._import_btn.set_sensitive(False)
            self._refresh_btn.set_sensitive(False)

        root.pack_start(footer, False, False, 0)

    def _on_delete_event(self, _widget: Gtk.Widget, _event: Gdk.Event) -> bool:
        self.hide()
        return True

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def _on_interval_changed(self, combo: Gtk.ComboBoxText) -> None:
        if self._suppress_combo_signals:
            return
        aid = combo.get_active_id()
        if aid:
            secs = int(aid)
            self._settings["refresh_interval_sec"] = secs
            self.on_settings_change({"refresh_interval_sec": secs})

    def _on_sort_changed(self, combo: Gtk.ComboBoxText) -> None:
        if self._suppress_combo_signals:
            return
        key = combo.get_active_id()
        if key:
            self._settings["sort_by"] = key
            self.on_settings_change({"sort_by": key})
            if self._payload:
                self._render_payload()

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._search_text = entry.get_text().strip().lower()
        if self._payload:
            self._render_payload()

    def _on_autostart_toggled(self, chk: Gtk.CheckButton) -> None:
        enabled = chk.get_active()
        autostart.set_autostart_enabled(enabled)
        self.on_settings_change({"autostart": enabled})

    def _on_countdown_tick(self) -> bool:
        if not self.get_visible() or not self._payload:
            return True
        # Evita destruir widgets durante edição de apelido ou confirmação de remoção.
        if self._editing_label or self._confirm_delete:
            self._update_timing_label()
            return True
        focused = self.get_focus()
        if isinstance(focused, Gtk.Entry) and focused is not self._search_entry:
            self._update_timing_label()
            return True
        self._render_payload()
        return True

    def set_busy(self, busy: bool, next_refresh_ts: float = 0.0) -> None:
        self._busy = busy
        if next_refresh_ts:
            self._next_refresh_ts = next_refresh_ts
        if not self.demo_mode:
            self._refresh_btn.set_sensitive(not busy)
            self._refresh_btn.set_label("⟳ Coletando…" if busy else "↻ Atualizar")
        self._update_timing_label()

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
            expected_text = text

            def _hide() -> bool:
                if self._banner_state and self._banner_state[1] == expected_text:
                    self.clear_banner()
                return False

            GLib.timeout_add_seconds(auto_hide_sec, _hide)

    def clear_banner(self) -> None:
        self._banner_state = None
        self._banner_box.hide()

    def update_payload(self, payload: Dict[str, Any], next_refresh_ts: float = 0.0) -> None:
        self._payload = payload
        if next_refresh_ts:
            self._next_refresh_ts = next_refresh_ts
        self._render_payload()

    def position_near(self, anchor: Optional[Tuple[int, int]]) -> None:
        display = Gdk.Display.get_default()
        if display is None:
            return
        win_w, win_h = self.get_size()
        if win_w < 200:
            win_w, win_h = 580, 660

        if anchor:
            ax, ay = anchor
            monitor = display.get_monitor_at_point(ax, ay)
        else:
            monitor = display.get_primary_monitor() or display.get_monitor(0)
        if monitor is None:
            return
        wa = monitor.get_workarea()

        if anchor:
            x = anchor[0] - win_w // 2
            # Painel embaixo (Zorin padrão) -> abre acima; painel em cima -> abre abaixo.
            if anchor[1] > wa.y + wa.height // 2:
                y = anchor[1] - win_h - 10
            else:
                y = anchor[1] + 28
        else:
            x = wa.x + wa.width - win_w - 16
            y = wa.y + wa.height - win_h - 16

        x = max(wa.x + 8, min(x, wa.x + wa.width - win_w - 8))
        y = max(wa.y + 8, min(y, wa.y + wa.height - win_h - 8))
        self.move(x, y)

    def toggle_at(self, anchor: Optional[Tuple[int, int]] = None) -> None:
        if self.get_visible():
            self.hide()
        else:
            self.show_all()
            if not self._banner_state:
                self._banner_box.hide()
            self.position_near(anchor)
            self.present()

    def _clear_box(self, box: Gtk.Box) -> None:
        for child in box.get_children():
            box.remove(child)

    def _make_chip(self, text: str, css_class: str = "") -> Gtk.Label:
        lbl = Gtk.Label(label=text)
        lbl.set_valign(Gtk.Align.CENTER)
        lbl.set_halign(Gtk.Align.CENTER)
        ctx = lbl.get_style_context()
        ctx.add_class("ag-chip")
        if css_class:
            ctx.add_class(css_class)
        return lbl

    def _update_timing_label(self) -> None:
        if not self._payload:
            self._timing_lbl.set_text("Aguardando primeira leitura…")
            return
        last_str = format_short_time(self._payload.get("last_refresh_at") or self._payload.get("generated_at"))
        parts = [f"Última leitura: {last_str}"]
        if self._busy:
            parts.append("Atualizando…")
        elif self._next_refresh_ts > time.time():
            rem = max(0, int(self._next_refresh_ts - time.time()))
            mins, secs = divmod(rem, 60)
            parts.append(f"Próxima em {mins}:{secs:02d}")
        best = self._payload.get("best_account")
        if best:
            parts.append(f"Melhor livre: {best}")
        self._timing_lbl.set_text("  ·  ".join(parts))

    def _make_window_bar(self, title: str, win_data: Optional[Dict[str, Any]]) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        lbl = Gtk.Label(label=title, xalign=0)
        lbl.get_style_context().add_class("ag-bar-label")
        head.pack_start(lbl, True, True, 0)

        pct: Optional[float] = None
        reset_txt = "N/D"
        if isinstance(win_data, dict):
            raw_pct = win_data.get("remaining_pct")
            if raw_pct is not None:
                pct = float(raw_pct)
            reset_txt = format_reset_text(win_data.get("reset_time"))

        val_lbl = Gtk.Label(label=f"{pct:.0f}%" if pct is not None else "N/D", xalign=1)
        val_lbl.get_style_context().add_class("ag-bar-value")
        head.pack_end(val_lbl, False, False, 0)
        box.pack_start(head, False, False, 0)

        bar = Gtk.ProgressBar()
        bar.set_fraction(0.0 if pct is None else max(0.0, min(1.0, pct / 100.0)))
        bar.get_style_context().add_class(_bar_style_class(pct))
        box.pack_start(bar, False, False, 0)

        rst = Gtk.Label(label=reset_txt, xalign=0)
        rst.get_style_context().add_class("ag-meta")
        rst.set_ellipsize(Pango.EllipsizeMode.END)
        box.pack_start(rst, False, False, 0)
        return box

    def _render_account_card(self, acc: Dict[str, Any]) -> Gtk.Widget:
        email = str(acc.get("email") or "")
        label = str(acc.get("label") or "").strip()
        status = acc.get("status", "pending")
        is_best = bool(acc.get("is_best"))
        groups = acc.get("groups") or {}
        err_msg = acc.get("error_message")

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        ctx = card.get_style_context()
        ctx.add_class("ag-card")
        if is_best:
            ctx.add_class("ag-card-best")
        elif status in ("needs_relogin", "location_unsupported"):
            ctx.add_class("ag-card-err")

        # Linha superior: apelido/e-mail + chips + expand
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        name_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        display_title = f"{label}  ({email})" if label else email
        email_lbl = Gtk.Label(label=display_title, xalign=0)
        email_lbl.get_style_context().add_class("ag-email")
        email_lbl.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        name_col.pack_start(email_lbl, False, False, 0)
        top.pack_start(name_col, True, True, 0)

        if is_best:
            top.pack_start(self._make_chip("Melhor livre", "ag-chip-best"), False, False, 0)
        if acc.get("plan_name"):
            top.pack_start(self._make_chip(str(acc["plan_name"]), "ag-chip-plan"), False, False, 0)
        badge_txt, badge_cls = _status_badge(acc)
        top.pack_start(self._make_chip(badge_txt, badge_cls), False, False, 0)

        is_expanded = email in self._expanded
        exp_btn = Gtk.Button(label="▴" if is_expanded else "▾")
        exp_btn.get_style_context().add_class("ag-btn")
        exp_btn.get_style_context().add_class("ag-btn-ghost")
        exp_btn.set_tooltip_text("Ver detalhes, modelos e ações da conta")
        exp_btn.get_accessible().set_name(
            f"Recolher detalhes de {email}" if is_expanded else f"Expandir detalhes de {email}"
        )
        exp_btn.connect("clicked", lambda _b, em=email: self._toggle_expand(em))
        top.pack_end(exp_btn, False, False, 0)
        card.pack_start(top, False, False, 0)

        # Barras de cota Gemini e Claude / GPT
        if groups:
            grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            gem = groups.get("gemini") or {}
            c3p = groups.get("claude_gpt") or {}

            gem_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            gem_t = Gtk.Label(label="GEMINI", xalign=0)
            gem_t.get_style_context().add_class("ag-group-title")
            gem_col.pack_start(gem_t, False, False, 0)
            w5_label = "Modelo" if gem.get("window_5h", {}).get("window") == "model" else "5 horas"
            gem_col.pack_start(self._make_window_bar(w5_label, gem.get("window_5h")), False, False, 0)
            if gem.get("window_weekly"):
                gem_col.pack_start(self._make_window_bar("Semanal", gem.get("window_weekly")), False, False, 0)
            if gem.get("argon_weekly"):
                gem_col.pack_start(self._make_window_bar("Argon Wk", gem.get("argon_weekly")), False, False, 0)
            grid.pack_start(gem_col, True, True, 0)

            c3p_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            c3p_t = Gtk.Label(label="CLAUDE / GPT", xalign=0)
            c3p_t.get_style_context().add_class("ag-group-title")
            c3p_col.pack_start(c3p_t, False, False, 0)
            c5_label = "Modelo" if c3p.get("window_5h", {}).get("window") == "model" else "5 horas"
            c3p_col.pack_start(self._make_window_bar(c5_label, c3p.get("window_5h")), False, False, 0)
            if c3p.get("window_weekly"):
                c3p_col.pack_start(self._make_window_bar("Semanal", c3p.get("window_weekly")), False, False, 0)
            grid.pack_start(c3p_col, True, True, 0)

            card.pack_start(grid, False, False, 0)

        # Aviso de erro ou cache por conta sem afetar as demais
        if err_msg:
            note_parts = [str(err_msg)]
            if acc.get("is_stale") and acc.get("last_fetched_at"):
                note_parts.append(f"(última leitura: {format_short_time(acc.get('last_fetched_at'))})")
            err_lbl = Gtk.Label(label=" ".join(note_parts), xalign=0)
            err_lbl.get_style_context().add_class("ag-meta")
            err_lbl.set_line_wrap(True)
            card.pack_start(err_lbl, False, False, 0)

        if status == "needs_relogin" and not self.demo_mode:
            rel_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            relog_btn = Gtk.Button(label="Refazer login desta conta")
            relog_btn.get_style_context().add_class("ag-btn")
            relog_btn.get_style_context().add_class("ag-btn-primary")
            relog_btn.get_style_context().add_class("ag-btn-small")
            relog_btn.connect("clicked", lambda _b, em=email: self.on_add_account(em))
            rel_row.pack_start(relog_btn, False, False, 0)
            card.pack_start(rel_row, False, False, 0)

        # Área expandida (modelos + ações)
        if is_expanded:
            details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            details.get_style_context().add_class("ag-details")

            meta_line = Gtk.Label(
                label=(
                    f"Fonte: {acc.get('data_source') or 'N/D'}  ·  "
                    f"Leitura: {format_short_time(acc.get('last_fetched_at'))}  ·  "
                    f"Auth: {acc.get('auth_source') or 'oauth'}"
                ),
                xalign=0,
            )
            meta_line.get_style_context().add_class("ag-meta")
            details.pack_start(meta_line, False, False, 0)

            models = acc.get("models") or []
            if models:
                mh = Gtk.Label(label=f"Modelos ({len(models)}):", xalign=0)
                mh.get_style_context().add_class("ag-group-title")
                details.pack_start(mh, False, False, 0)
                for m in models[:12]:
                    mrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                    ml = Gtk.Label(label=str(m.get("display_name") or m.get("model_id")), xalign=0)
                    ml.get_style_context().add_class("ag-model-row")
                    ml.set_ellipsize(Pango.EllipsizeMode.END)
                    mp = m.get("remaining_pct")
                    mr = Gtk.Label(label=f"{mp:.0f}%" if mp is not None else "N/D", xalign=1)
                    mr.get_style_context().add_class("ag-bar-value")
                    mrow.pack_start(ml, True, True, 0)
                    mrow.pack_end(mr, False, False, 0)
                    details.pack_start(mrow, False, False, 0)

            if self._editing_label == email and not self.demo_mode:
                edit_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                ent = Gtk.Entry()
                ent.set_text(label)
                ent.set_placeholder_text("Apelido da conta (opcional)")
                ent.get_style_context().add_class("ag-search")
                save_b = Gtk.Button(label="Salvar")
                save_b.get_style_context().add_class("ag-btn")
                save_b.get_style_context().add_class("ag-btn-primary")
                save_b.get_style_context().add_class("ag-btn-small")

                def _save(_w: Gtk.Widget, em: str = email, e: Gtk.Entry = ent) -> None:
                    self._editing_label = None
                    self.on_set_label(em, e.get_text())

                save_b.connect("clicked", _save)
                ent.connect("activate", _save)
                cancel_b = Gtk.Button(label="Cancelar")
                cancel_b.get_style_context().add_class("ag-btn")
                cancel_b.get_style_context().add_class("ag-btn-small")
                cancel_b.connect("clicked", lambda _b: self._cancel_edit_label())
                edit_row.pack_start(ent, True, True, 0)
                edit_row.pack_end(cancel_b, False, False, 0)
                edit_row.pack_end(save_b, False, False, 0)
                details.pack_start(edit_row, False, False, 0)
            elif not self.demo_mode:
                btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                b_ref = Gtk.Button(label="Atualizar")
                b_ref.get_style_context().add_class("ag-btn")
                b_ref.get_style_context().add_class("ag-btn-small")
                b_ref.connect("clicked", lambda _b, em=email: self.on_refresh_one(em))
                btn_row.pack_start(b_ref, False, False, 0)

                b_lbl = Gtk.Button(label="Apelido")
                b_lbl.get_style_context().add_class("ag-btn")
                b_lbl.get_style_context().add_class("ag-btn-small")
                b_lbl.connect("clicked", lambda _b, em=email: self._start_edit_label(em))
                btn_row.pack_start(b_lbl, False, False, 0)

                b_rel = Gtk.Button(label="Relogar")
                b_rel.get_style_context().add_class("ag-btn")
                b_rel.get_style_context().add_class("ag-btn-small")
                b_rel.connect("clicked", lambda _b, em=email: self.on_add_account(em))
                btn_row.pack_start(b_rel, False, False, 0)

                if self._confirm_delete == email:
                    b_yes = Gtk.Button(label="Confirmar remoção")
                    b_yes.get_style_context().add_class("ag-btn")
                    b_yes.get_style_context().add_class("ag-btn-danger")
                    b_yes.get_style_context().add_class("ag-btn-small")
                    b_yes.connect("clicked", lambda _b, em=email: self._do_remove(em))
                    b_no = Gtk.Button(label="Não")
                    b_no.get_style_context().add_class("ag-btn")
                    b_no.get_style_context().add_class("ag-btn-small")
                    b_no.connect("clicked", lambda _b: self._cancel_remove())
                    btn_row.pack_end(b_no, False, False, 0)
                    btn_row.pack_end(b_yes, False, False, 0)
                else:
                    b_del = Gtk.Button(label="Remover")
                    b_del.get_style_context().add_class("ag-btn")
                    b_del.get_style_context().add_class("ag-btn-danger")
                    b_del.get_style_context().add_class("ag-btn-small")
                    b_del.connect("clicked", lambda _b, em=email: self._ask_remove(em))
                    btn_row.pack_end(b_del, False, False, 0)

                details.pack_start(btn_row, False, False, 0)

            card.pack_start(details, False, False, 0)

        return card

    def _toggle_expand(self, email: str) -> None:
        if email in self._expanded:
            self._expanded.remove(email)
            if self._confirm_delete == email:
                self._confirm_delete = None
            if self._editing_label == email:
                self._editing_label = None
        else:
            self._expanded.add(email)
        self._render_payload()

    def _start_edit_label(self, email: str) -> None:
        self._editing_label = email
        self._render_payload()

    def _cancel_edit_label(self) -> None:
        self._editing_label = None
        self._render_payload()

    def _ask_remove(self, email: str) -> None:
        self._confirm_delete = email
        self._render_payload()

    def _cancel_remove(self) -> None:
        self._confirm_delete = None
        self._render_payload()

    def _do_remove(self, email: str) -> None:
        self._confirm_delete = None
        self._expanded.discard(email)
        self.on_remove_account(email)

    def _render_payload(self) -> None:
        if not self._payload:
            return
        self._clear_box(self._summary_box)
        self._clear_box(self._list_box)

        summary = self._payload.get("summary") or {}
        total = int(summary.get("total", 0))
        ok_cnt = int(summary.get("ok", 0))
        relogin_cnt = int(summary.get("needs_relogin", 0))
        no_q_cnt = int(summary.get("no_quota", 0))
        stale_cnt = int(summary.get("stale", 0))
        err_cnt = int(summary.get("error", 0)) + int(summary.get("rate_limited", 0))

        self._summary_box.pack_start(self._make_chip(f"{total} conta{'s' if total != 1 else ''}"), False, False, 0)
        if ok_cnt:
            self._summary_box.pack_start(self._make_chip(f"{ok_cnt} OK", "ag-chip-ok"), False, False, 0)
        if stale_cnt:
            self._summary_box.pack_start(self._make_chip(f"{stale_cnt} cache", "ag-chip-warn"), False, False, 0)
        if no_q_cnt:
            self._summary_box.pack_start(self._make_chip(f"{no_q_cnt} sem cota", "ag-chip-warn"), False, False, 0)
        if relogin_cnt:
            self._summary_box.pack_start(self._make_chip(f"{relogin_cnt} relogar", "ag-chip-err"), False, False, 0)
        elif err_cnt and not stale_cnt:
            self._summary_box.pack_start(self._make_chip(f"{err_cnt} erro", "ag-chip-err"), False, False, 0)

        self._update_timing_label()

        raw_accounts: List[Dict[str, Any]] = list(self._payload.get("accounts") or [])
        sort_by = str(self._settings.get("sort_by", "best_quota"))
        accounts = store.sort_account_snapshots(raw_accounts, sort_by)

        if self._search_text:
            q = self._search_text
            accounts = [
                a
                for a in accounts
                if q in str(a.get("email", "")).lower()
                or q in str(a.get("label", "")).lower()
                or q in str(a.get("plan_name", "")).lower()
                or q in str(a.get("status", "")).lower()
            ]

        if not raw_accounts:
            empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            empty.get_style_context().add_class("ag-empty")
            t = Gtk.Label(label="Nenhuma conta cadastrada ainda")
            t.get_style_context().add_class("ag-title")
            s = Gtk.Label(
                label=(
                    "Clique em '+ Adicionar conta' para conectar cada conta Google via navegador,\n"
                    "ou em 'Importar local' para ler a sessão já aberta no Antigravity."
                )
            )
            s.set_justify(Gtk.Justification.CENTER)
            s.get_style_context().add_class("ag-subtitle")
            empty.pack_start(t, False, False, 0)
            empty.pack_start(s, False, False, 0)
            self._list_box.pack_start(empty, False, False, 8)
        elif not accounts:
            lbl = Gtk.Label(label=f"Nenhuma conta corresponde a '{self._search_text}'.")
            lbl.get_style_context().add_class("ag-subtitle")
            lbl.set_margin_top(24)
            self._list_box.pack_start(lbl, False, False, 0)
        else:
            for acc in accounts:
                self._list_box.pack_start(self._render_account_card(acc), False, False, 0)

        self._summary_box.show_all()
        self._list_box.show_all()


def open_path_in_desktop(path: Path) -> None:
    try:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
