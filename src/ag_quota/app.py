"""Ponto de entrada principal: Tray Popup compacto + Janela redimensionavel + OTA."""

from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from . import codex, collector, constants, local_detect, oauth, security, store, sync_client, themes, tray, ui, updater, vault

logger = security.get_logger("ag_quota.app")


def _summarize_for_tray(payload: Dict[str, Any], busy: bool) -> Tuple[str, Optional[float], str]:
    summary = payload.get("summary") or {}
    total = int(summary.get("total", 0))
    ok_cnt = int(summary.get("ok", 0))
    relogin = int(summary.get("needs_relogin", 0))
    best_email = payload.get("best_account")

    if busy:
        return ("sync", 0.72, f"{constants.APP_NAME}: atualizando {total} conta(s)...")
    if total == 0:
        return ("empty", 0.35, f"{constants.APP_NAME}: clique para adicionar contas")

    best_score: Optional[float] = None
    if best_email:
        for acc in payload.get("accounts") or []:
            if acc.get("email") == best_email:
                sc = acc.get("best_score")
                if sc is not None and float(sc) >= 0:
                    best_score = float(sc) / 100.0
                break

    if relogin > 0 and ok_cnt == 0:
        state = "error"
    elif best_score is not None and best_score < 0.20:
        state = "error"
    elif relogin > 0 or (best_score is not None and best_score < 0.50):
        state = "warn"
    else:
        state = "ok"

    pct_txt = f"{best_score * 100:.0f}%" if best_score is not None else "N/D"
    tip_lines = [
        f"{constants.APP_NAME} ({total} conta{'s' if total != 1 else ''})",
        f"OK: {ok_cnt}  |  Relogar: {relogin}",
    ]
    if best_email:
        tip_lines.append(f"Melhor livre: {best_email} ({pct_txt})")
    return (state, best_score, "\n".join(tip_lines))


class QuotaMonitorApp:
    """Orquestra store, coletor paralelo, OAuth, OTA, tray popup e janela principal."""

    def __init__(
        self,
        *,
        start_minimized: bool = False,
        open_window: bool = False,
        demo_20: bool = False,
    ):
        self.demo_20 = demo_20
        self.start_minimized = start_minimized
        self.open_window = open_window
        self._oauth_cancel: Optional[threading.Event] = None
        self._oauth_running = False
        self._latest_release: Optional[updater.ReleaseInfo] = None
        self._latest_payload: Dict[str, Any] = {}
        self._lock = security.SingleInstanceLock()

        if demo_20:
            self.store = None
            self.collector = None
            self._latest_payload = store.demo_payload_20plus(24)
            initial_settings = dict(store.DEFAULT_SETTINGS)
            export_path = constants.quotas_export_file()
        else:
            self.store = store.AccountStore()
            self.store.set_active_local(local_detect.detect_local_active_accounts(force=True))
            initial_settings = self.store.get_settings()
            export_path = self.store.export_path
            self._latest_payload = self.store.export_quotas()
            self.collector = collector.QuotaCollector(
                self.store,
                on_update=lambda p: GLib.idle_add(self._on_collector_update, p),
                on_busy_change=lambda b: GLib.idle_add(self._on_collector_busy, b),
            )

        self.theme_mgr = themes.ThemeManager(
            theme_id=str(initial_settings.get("theme_id", "antigravity-slate")),
            mode=str(initial_settings.get("appearance_mode", "system")),
            liquid_glass=bool(initial_settings.get("liquid_glass", True)),
        )
        self.theme_mgr.add_listener(lambda _p, _v: self._on_theme_updated())

        self.popup = ui.CompactTrayPopup(
            on_refresh=self.handle_refresh,
            on_refresh_one=self.handle_refresh_one,
            on_open_main=self.handle_open_main,
            on_add_account=self.handle_add_account,
            on_cycle_mode=self.handle_cycle_mode,
            on_sort_change=self.handle_sort_change_from_popup,
            on_refresh_active=self.handle_refresh_active_local,
            on_quit=self.handle_quit,
            initial_settings=initial_settings,
            demo_mode=demo_20,
        )
        self.popup.update_payload(self._latest_payload)

        self.main_window = ui.MainDashboardWindow(
            on_refresh=self.handle_refresh,
            on_refresh_one=self.handle_refresh_one,
            on_add_account=self.handle_add_account,
            on_cancel_oauth=self.handle_cancel_oauth,
            on_import_local=self.handle_import_local,
            on_import_codex=self.handle_import_codex,
            on_remove_account=self.handle_remove_account,
            on_set_label=self.handle_set_label,
            on_set_account_meta=self.handle_set_account_meta,
            on_export_vault=self.handle_export_vault,
            on_import_vault=self.handle_import_vault,
            on_settings_change=self.handle_settings_change,
            on_open_quotas_json=self.handle_open_quotas_json,
            on_open_popup=lambda: self.handle_toggle_popup(self.tray.get_anchor() if self.tray else None),
            on_check_updates=self.handle_check_updates,
            on_install_update=self.handle_install_update,
            on_theme_change=self.handle_theme_change,
            on_liquid_glass_change=self.handle_liquid_glass_change,
            on_quit=self.handle_quit,
            initial_settings=initial_settings,
            export_path=export_path,
            theme_catalog=self.theme_mgr.catalog,
            demo_mode=demo_20,
        )
        self.main_window.update_payload(self._latest_payload)

        self.tray = None
        if not demo_20:
            self.tray = tray.TrayController(
                on_toggle_popup=self.handle_toggle_popup,
                on_refresh=self.handle_refresh,
                on_add_account=lambda: self.handle_add_account(None),
                on_import_local=self.handle_import_local,
                on_open_quotas_json=self.handle_open_quotas_json,
                on_quit=self.handle_quit,
            )
            self._update_tray(busy=False)

    def _update_tray(self, busy: bool = False) -> None:
        if not self.tray:
            return
        state, fill, tip = _summarize_for_tray(self._latest_payload, busy=busy)
        self.tray.update(state=state, fill_fraction=fill, tooltip=tip)

    def _on_collector_update(self, payload: Dict[str, Any]) -> bool:
        self._latest_payload = payload
        self.popup.update_payload(payload)
        self.main_window.update_payload(payload)
        self._update_tray(busy=False)
        return False

    def _on_collector_busy(self, busy: bool) -> bool:
        self.popup.set_busy(busy)
        self.main_window.set_busy(busy)
        if busy:
            self._update_tray(busy=True)
        return False

    def handle_sort_change_from_popup(self, sort_by: str) -> None:
        self.handle_settings_change({"sort_by": sort_by})
        self.main_window.sync_sort_setting(sort_by)

    def handle_refresh_active_local(self) -> None:
        if self.demo_20 or not self.store:
            return
        active = local_detect.detect_local_active_accounts(force=True)
        prev = getattr(self, "_last_active_local", None)
        if active != prev:
            self._last_active_local = dict(active)
            self.store.set_active_local(active)
            payload = self.store.build_public_export()
            self._latest_payload = payload
            self.popup.update_payload(payload)
            self.main_window.update_payload(payload)

    def _active_local_tick(self) -> bool:
        self.handle_refresh_active_local()
        return True

    def handle_toggle_popup(self, anchor: Optional[Tuple[int, int]] = None) -> None:
        if not self.popup.get_visible() and anchor is None and self.tray:
            anchor = self.tray.get_anchor()
        self.popup.toggle_at(anchor)

    def _on_theme_updated(self) -> None:
        self.popup.queue_draw()
        self.main_window.queue_draw()

    def handle_theme_change(self, theme_id: str, mode: str) -> None:
        self.theme_mgr.apply(theme_id, mode)
        self.handle_settings_change({"theme_id": theme_id, "appearance_mode": mode})
        self.main_window.sync_appearance_settings(theme_id, mode)

    def handle_liquid_glass_change(self, enabled: bool) -> None:
        self.theme_mgr.apply(self.theme_mgr.theme_id, self.theme_mgr.mode, liquid_glass=enabled)
        self.handle_settings_change({"liquid_glass": bool(enabled)})

    def handle_cycle_mode(self) -> None:
        new_mode = self.theme_mgr.cycle_mode()
        self.handle_settings_change({"appearance_mode": new_mode})
        self.main_window.sync_appearance_settings(self.theme_mgr.theme_id, new_mode)

    def handle_open_main(self, page: str = "accounts") -> None:
        self.main_window.present_page(page)

    def handle_refresh(self) -> None:
        if self.collector:
            self.collector.trigger_refresh()

    def handle_refresh_one(self, email: str) -> None:
        if self.collector:
            self.collector.refresh_single_async(email)

    def handle_add_account(self, login_hint: Optional[str] = None) -> None:
        if self.demo_20 or not self.store:
            return
        self.main_window.present_page("accounts")
        if self._oauth_running:
            self.main_window.show_banner("info", "Ja existe um login Google em andamento no navegador.", show_cancel=True)
            return

        self._oauth_running = True
        cancel_ev = threading.Event()
        self._oauth_cancel = cancel_ev
        hint_msg = f" Selecione a conta {login_hint}." if login_hint else ""
        self.main_window.show_banner(
            "info",
            f"Abrindo login Google no navegador.{hint_msg} Conclua a autorizacao na aba aberta.",
            show_cancel=True,
        )

        def _worker() -> None:
            try:
                tok = oauth.start_oauth_flow(
                    cancel_event=cancel_ev,
                    on_status=lambda msg: GLib.idle_add(self._show_oauth_status, msg),
                    open_browser=True,
                    login_hint=login_hint,
                )
                assert self.store is not None
                self.store.upsert_account(
                    email=tok["email"],
                    access_token=tok["access_token"],
                    refresh_token=tok["refresh_token"],
                    expires_at=tok["expires_at"],
                    source=tok.get("source", "oauth"),
                    oauth_client_id=tok.get("oauth_client_id"),
                )
                payload = self.store.export_quotas()
                GLib.idle_add(self._on_oauth_success, tok["email"], payload)
            except oauth.OAuthError as exc:
                GLib.idle_add(self._on_oauth_error, str(exc))
            except Exception as exc:
                GLib.idle_add(self._on_oauth_error, security.redact_secrets(str(exc)))

        threading.Thread(target=_worker, name="ag-quota-oauth", daemon=True).start()

    def _show_oauth_status(self, msg: str) -> bool:
        self.main_window.show_banner("info", msg, show_cancel=True)
        return False

    def _on_oauth_success(self, email: str, payload: Dict[str, Any]) -> bool:
        self._oauth_running = False
        self._oauth_cancel = None
        self._latest_payload = payload
        self.popup.update_payload(payload)
        self.main_window.update_payload(payload)
        self.main_window.show_banner("ok", f"Conta {email} conectada! Coletando cotas...", auto_hide_sec=6)
        self._update_tray(busy=True)
        if self.collector:
            self.collector.refresh_single_async(email)
        return False

    def _on_oauth_error(self, msg: str) -> bool:
        self._oauth_running = False
        self._oauth_cancel = None
        self.main_window.show_banner("error", msg, auto_hide_sec=10)
        return False

    def handle_cancel_oauth(self) -> None:
        if self._oauth_cancel:
            self._oauth_cancel.set()

    def handle_import_local(self) -> None:
        if self.demo_20 or not self.store:
            return
        self.main_window.present_page("accounts")
        self.main_window.show_banner("info", "Lendo sessao local do Antigravity (somente leitura)...")

        def _worker() -> None:
            try:
                tok = oauth.import_local_keyring_account()
                assert self.store is not None
                self.store.upsert_account(
                    email=tok["email"],
                    access_token=tok["access_token"],
                    refresh_token=tok["refresh_token"],
                    expires_at=tok["expires_at"],
                    source="local_keyring",
                    oauth_client_id=tok.get("oauth_client_id"),
                )
                payload = self.store.export_quotas()
                GLib.idle_add(self._on_oauth_success, tok["email"], payload)
            except oauth.OAuthError as exc:
                GLib.idle_add(self._on_oauth_error, str(exc))
            except Exception as exc:
                GLib.idle_add(self._on_oauth_error, security.redact_secrets(str(exc)))

        threading.Thread(target=_worker, name="ag-quota-import", daemon=True).start()

    def handle_import_codex(self) -> None:
        if self.demo_20 or not self.store:
            return
        self.main_window.present_page("accounts")
        self.main_window.show_banner("info", "Lendo sessao local do ChatGPT / Codex (~/.codex/auth.json)...")

        def _worker() -> None:
            try:
                tok, quota = codex.import_local_codex_account()
                assert self.store is not None
                self.store.upsert_account(
                    email=tok["email"],
                    access_token=tok["access_token"],
                    refresh_token=tok.get("refresh_token") or "",
                    expires_at=tok.get("expires_at"),
                    account_id=tok.get("account_id"),
                    provider="codex",
                    source="codex_local",
                )
                self.store.record_quota_result(tok["email"], quota)
                self.store.set_active_local(local_detect.detect_local_active_accounts(force=True))
                payload = self.store.export_quotas()
                GLib.idle_add(self._on_vault_or_codex_done, f"Conta Codex {tok['email']} importada!", payload)
            except codex.CodexError as exc:
                GLib.idle_add(self._on_oauth_error, str(exc))
            except Exception as exc:
                GLib.idle_add(self._on_oauth_error, security.redact_secrets(str(exc)))

        threading.Thread(target=_worker, name="ag-quota-codex", daemon=True).start()

    def _on_vault_or_codex_done(self, msg: str, payload: Dict[str, Any]) -> bool:
        self._latest_payload = payload
        self.popup.update_payload(payload)
        self.main_window.update_payload(payload)
        self._update_tray(busy=False)
        self.main_window.show_banner("ok", msg, auto_hide_sec=6)
        return False

    def handle_set_account_meta(self, email: str, meta: Dict[str, Any]) -> None:
        if not self.store:
            return
        self.store.set_account_meta(
            email,
            label=meta.get("label"),
            is_trial=meta.get("is_trial"),
            trial_ends_at=meta.get("trial_ends_at"),
            family_role=meta.get("family_role"),
            family_group=meta.get("family_group"),
        )
        payload = self.store.build_public_export()
        self._latest_payload = payload
        self.popup.update_payload(payload)
        self.main_window.update_payload(payload)
        self.main_window.show_banner("ok", f"Dados de {email} salvos.", auto_hide_sec=4)

    def handle_export_vault(self, out_path: str, password: str) -> None:
        if self.demo_20 or not self.store:
            return
        try:
            records = self.store.list_account_records()
            count = vault.export_vault_file(
                Path(out_path),
                records,
                password,
                settings_meta={"sort_by": self.store.get_settings().get("sort_by")},
            )
            self.main_window.show_banner("ok", f"Cofre E2EE salvo com {count} conta(s) (chmod 600).", auto_hide_sec=6)
        except vault.VaultError as exc:
            self.main_window.show_banner("error", str(exc), auto_hide_sec=8)
        except Exception as exc:
            self.main_window.show_banner("error", security.redact_secrets(str(exc)), auto_hide_sec=8)

    def handle_import_vault(self, in_path: str, password: str) -> None:
        if self.demo_20 or not self.store:
            return
        try:
            inner = vault.import_vault_file(Path(in_path), password)
            count = self.store.import_vault_records(inner["accounts"])
            payload = self.store.export_quotas()
            self._latest_payload = payload
            self.popup.update_payload(payload)
            self.main_window.update_payload(payload)
            self.main_window.show_banner("ok", f"Cofre importado: {count} conta(s) mesclada(s). Atualizando...", auto_hide_sec=6)
            if self.collector:
                self.collector.trigger_refresh()
        except vault.VaultError as exc:
            self.main_window.show_banner("error", str(exc), auto_hide_sec=8)
        except Exception as exc:
            self.main_window.show_banner("error", security.redact_secrets(str(exc)), auto_hide_sec=8)

    def handle_remove_account(self, email: str) -> None:
        if not self.store:
            return
        if self.store.remove_account(email):
            payload = self.store.export_quotas()
            self._latest_payload = payload
            self.popup.update_payload(payload)
            self.main_window.update_payload(payload)
            self._update_tray(busy=False)
            self.main_window.show_banner("ok", f"Conta {email} removida.", auto_hide_sec=4)

    def handle_set_label(self, email: str, label: str) -> None:
        if not self.store:
            return
        self.store.set_label(email, label)
        payload = self.store.build_public_export()
        self._latest_payload = payload
        self.popup.update_payload(payload)
        self.main_window.update_payload(payload)

    def handle_settings_change(self, updates: Dict[str, Any]) -> None:
        if not self.store:
            self.popup.set_settings({**self.popup._settings, **updates})
            return
        new_settings = self.store.update_settings(**updates)
        self.popup.set_settings(new_settings)
        if "refresh_interval_sec" in updates and self.collector:
            self.collector.next_refresh_ts = 0.0
            self.collector.trigger_refresh()

    def handle_open_quotas_json(self) -> None:
        path = self.store.export_path if self.store else constants.quotas_export_file()
        ui.open_path_in_desktop(path if path.exists() else path.parent)

    def handle_check_updates(self, *, silent: bool = False) -> None:
        repo = constants.GITHUB_REPO
        if self.store:
            repo = str(self.store.get_settings().get("github_repo") or constants.GITHUB_REPO)
        if not silent:
            self.main_window.set_ota_status("Consultando releases no GitHub...", busy=True)

        def _worker() -> None:
            try:
                rel = updater.check_latest_release(repo=repo, current_version=constants.APP_VERSION)
                self._latest_release = rel
                if rel.has_update:
                    msg = f"Nova versao disponivel: v{rel.version} (instalada: v{constants.APP_VERSION})."
                else:
                    msg = f"Voce ja esta na versao mais recente (v{constants.APP_VERSION})."
                GLib.idle_add(lambda m=msg, r=rel: self.main_window.set_ota_status(m, busy=False, release=r))
            except Exception as exc:
                if not silent:
                    err_s = str(exc)
                    GLib.idle_add(lambda m=err_s: self.main_window.set_ota_status(m, busy=False, release=None))

        threading.Thread(target=_worker, name="ag-quota-ota-check", daemon=True).start()

    def handle_install_update(self) -> None:
        rel = self._latest_release
        if not rel or not rel.has_update:
            return
        repo = constants.GITHUB_REPO
        if self.store:
            repo = str(self.store.get_settings().get("github_repo") or constants.GITHUB_REPO)
        self.main_window.set_ota_status(f"Baixando v{rel.version}...", busy=True)

        def _worker() -> None:
            try:
                deb_path = updater.download_release_deb(
                    rel,
                    repo=repo,
                    on_progress=lambda m: GLib.idle_add(lambda txt=m: self.main_window.set_ota_status(txt, busy=True)),
                )
                GLib.idle_add(lambda: self.main_window.set_ota_status("Instalando pacote .deb...", busy=True))
                ok, msg = updater.install_deb_package(deb_path)
                GLib.idle_add(lambda m=msg: self.main_window.set_ota_status(m, busy=False))
                if ok:
                    GLib.idle_add(lambda m=msg: self.main_window.show_banner("ok", m, show_cancel=False, auto_hide_sec=12))
            except Exception as exc:
                err_s = str(exc)
                GLib.idle_add(lambda m=err_s: self.main_window.set_ota_status(m, busy=False))

        threading.Thread(target=_worker, name="ag-quota-ota-install", daemon=True).start()

    def handle_quit(self) -> None:
        if self._oauth_cancel:
            self._oauth_cancel.set()
        if self.collector:
            self.collector.stop()
        if not self.demo_20:
            self._lock.release()
        Gtk.main_quit()

    def _on_ipc_command(self, cmd: str) -> None:
        def _dispatch() -> bool:
            if cmd == "show" or cmd == "window":
                self.main_window.present_page("accounts")
            elif cmd == "settings":
                self.main_window.present_page("settings")
            elif cmd == "popup" or cmd == "toggle":
                self.handle_toggle_popup(self.tray.get_anchor() if self.tray else None)
            elif cmd == "refresh":
                self.handle_refresh()
            elif cmd == "add-account":
                self.handle_add_account(None)
            elif cmd == "import-local":
                self.handle_import_local()
            elif cmd == "import-codex":
                self.handle_import_codex()
            elif cmd == "quit":
                self.handle_quit()
            return False

        GLib.idle_add(_dispatch)

    def run(self) -> int:
        if not self.demo_20:
            if not self._lock.acquire():
                logger.info("Instancia ja ativa; enviando comando IPC '%s'.", "window" if self.open_window else "popup")
                security.send_ipc_command("window" if self.open_window else "popup")
                return 0
            self._lock.start_ipc(self._on_ipc_command)

        signal.signal(signal.SIGINT, lambda *_a: GLib.idle_add(self.handle_quit))
        signal.signal(signal.SIGTERM, lambda *_a: GLib.idle_add(self.handle_quit))

        if self.collector:
            self.collector.start(run_immediately=bool(self.store and self.store.list_account_records()))

        if self.store and bool(self.store.get_settings().get("check_updates_on_start", True)):
            GLib.timeout_add_seconds(5, lambda: (self.handle_check_updates(silent=True), False)[1])

        if self.store and not self.demo_20:
            self._last_active_local = local_detect.detect_local_active_accounts(force=True)
            GLib.timeout_add_seconds(15, self._active_local_tick)

        if self.open_window:
            self.main_window.present_page("accounts")
        elif not self.start_minimized:
            self.popup.show_all()
            self.popup.position_near(self.tray.get_anchor() if self.tray else None)
            self.popup.present()
            self.popup.set_focus(None)

        Gtk.main()
        return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=constants.APP_NAME)
    parser.add_argument("--minimized", action="store_true", help="Inicia apenas no system tray.")
    parser.add_argument("--popup", action="store_true", help="Abre o popup compacto do system tray.")
    parser.add_argument("--window", action="store_true", help="Abre a janela normal redimensionavel.")
    parser.add_argument("--show", action="store_true", help="Abre a janela principal da instancia ativa.")
    parser.add_argument("--settings", action="store_true", help="Abre a janela principal na aba Configuracoes.")
    parser.add_argument("--refresh", action="store_true", help="Forca atualizacao das cotas agora.")
    parser.add_argument("--add-account", action="store_true", help="Inicia login Google de nova conta.")
    parser.add_argument("--import-local", action="store_true", help="Importa sessao local do Antigravity (read-only).")
    parser.add_argument("--import-codex", action="store_true", help="Importa sessao local do ChatGPT / Codex (~/.codex/auth.json).")
    parser.add_argument("--export-vault", metavar="ARQUIVO", help="Exporta contas em cofre E2EE (.agvault) pedindo senha no terminal.")
    parser.add_argument("--import-vault", metavar="ARQUIVO", help="Importa contas de cofre E2EE (.agvault) pedindo senha no terminal.")
    parser.add_argument("--sync-push", action="store_true", help="Envia quotas.json atual para o Cloudflare Worker configurado.")
    parser.add_argument("--sync-pull", action="store_true", help="Consulta e imprime resumo do ultimo snapshot no Cloudflare Worker.")
    parser.add_argument("--check-update", action="store_true", help="Verifica releases OTA no GitHub e imprime resultado.")
    parser.add_argument("--once", action="store_true", help="Executa coleta unica em CLI, atualiza quotas.json e sai.")
    parser.add_argument("--print-json", action="store_true", help="Com --once, imprime o JSON sanitizado.")
    parser.add_argument("--demo-20", action="store_true", help="Abre demonstracao isolada com 24 contas sinteticas.")
    args = parser.parse_args(argv)

    if args.check_update:
        rel = updater.check_latest_release()
        print(
            json.dumps(
                {
                    "current_version": constants.APP_VERSION,
                    "latest_version": rel.version,
                    "has_update": rel.has_update,
                    "tag": rel.tag,
                    "deb_name": rel.deb_name,
                    "url": rel.html_url,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.export_vault:
        import getpass
        from pathlib import Path

        st = store.AccountStore()
        pwd = getpass.getpass("Senha mestra do novo cofre .agvault: ")
        pwd2 = getpass.getpass("Confirme a senha mestra: ")
        if pwd != pwd2:
            print("Erro: as senhas nao conferem.", file=sys.stderr)
            return 2
        n = vault.export_vault_file(Path(args.export_vault), st.list_account_records(), pwd)
        print(f"Cofre E2EE salvo em {args.export_vault} ({n} conta(s), chmod 600).")
        return 0

    if args.import_vault:
        import getpass
        from pathlib import Path

        st = store.AccountStore()
        pwd = getpass.getpass("Senha mestra do cofre .agvault: ")
        inner = vault.import_vault_file(Path(args.import_vault), pwd)
        n = st.import_vault_records(inner["accounts"])
        st.export_quotas()
        print(f"Cofre importado com sucesso: {n} conta(s) mesclada(s).")
        return 0

    if args.sync_push:
        st = store.AccountStore()
        cfg = st.get_settings()
        payload = st.build_public_export()
        res = sync_client.push_quotas(str(cfg.get("sync_url") or ""), str(cfg.get("sync_write_token") or ""), payload)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.sync_pull:
        st = store.AccountStore()
        cfg = st.get_settings()
        tok = str(cfg.get("sync_read_token") or cfg.get("sync_write_token") or "")
        data = sync_client.pull_quotas(str(cfg.get("sync_url") or ""), tok)
        print(json.dumps({"summary": data.get("summary"), "synced_at": data.get("synced_at"), "accounts": len(data.get("accounts") or [])}, ensure_ascii=False, indent=2))
        return 0

    if not args.demo_20 and not args.once:
        if args.refresh and security.send_ipc_command("refresh"):
            return 0
        if args.add_account and security.send_ipc_command("add-account"):
            return 0
        if args.import_local and security.send_ipc_command("import-local"):
            return 0
        if args.import_codex and security.send_ipc_command("import-codex"):
            return 0
        if args.settings and security.send_ipc_command("settings"):
            return 0
        if args.popup and security.send_ipc_command("popup"):
            return 0
        if (args.window or args.show) and security.send_ipc_command("window"):
            return 0

    if args.once:
        st = store.AccountStore()
        if args.import_local:
            tok = oauth.import_local_keyring_account()
            st.upsert_account(
                email=tok["email"],
                access_token=tok["access_token"],
                refresh_token=tok["refresh_token"],
                expires_at=tok["expires_at"],
                source="local_keyring",
                oauth_client_id=tok.get("oauth_client_id"),
            )
        if args.import_codex:
            tok, quota = codex.import_local_codex_account()
            st.upsert_account(
                email=tok["email"],
                access_token=tok["access_token"],
                refresh_token=tok.get("refresh_token") or "",
                expires_at=tok.get("expires_at"),
                account_id=tok.get("account_id"),
                provider="codex",
                source="codex_local",
            )
            st.record_quota_result(tok["email"], quota)
        st.set_active_local(local_detect.detect_local_active_accounts(force=True))
        col = collector.QuotaCollector(st)
        payload = col.collect_all(force=True)
        if args.print_json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    app = QuotaMonitorApp(
        start_minimized=args.minimized,
        open_window=(args.window or args.show or args.settings),
        demo_20=args.demo_20,
    )
    if args.settings:
        GLib.idle_add(app.handle_open_main, "settings")
    elif args.add_account and not args.demo_20:
        GLib.idle_add(app.handle_add_account, None)
    elif args.import_local and not args.demo_20:
        GLib.idle_add(app.handle_import_local)
    elif args.import_codex and not args.demo_20:
        GLib.idle_add(app.handle_import_codex)
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
