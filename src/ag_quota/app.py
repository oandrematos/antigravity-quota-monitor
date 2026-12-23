"""Ponto de entrada principal (GUI tray + CLI + IPC de instância única)."""

from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
from typing import Any, Dict, Optional, Tuple

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from . import collector, constants, oauth, security, store, tray, ui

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
    """Orquestra store, coletor paralelo, OAuth em background, tray e janela popup."""

    def __init__(self, *, start_minimized: bool = False, demo_20: bool = False):
        self.demo_20 = demo_20
        self.start_minimized = start_minimized
        self._oauth_cancel: Optional[threading.Event] = None
        self._oauth_running = False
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
            initial_settings = self.store.get_settings()
            export_path = self.store.export_path
            self._latest_payload = self.store.export_quotas()
            self.collector = collector.QuotaCollector(
                self.store,
                on_update=lambda p: GLib.idle_add(self._on_collector_update, p),
                on_busy_change=lambda b: GLib.idle_add(self._on_collector_busy, b),
            )

        self.window = ui.QuotaPopupWindow(
            on_refresh=self.handle_refresh,
            on_refresh_one=self.handle_refresh_one,
            on_add_account=self.handle_add_account,
            on_cancel_oauth=self.handle_cancel_oauth,
            on_import_local=self.handle_import_local,
            on_remove_account=self.handle_remove_account,
            on_set_label=self.handle_set_label,
            on_settings_change=self.handle_settings_change,
            on_open_quotas_json=self.handle_open_quotas_json,
            on_quit=self.handle_quit,
            initial_settings=initial_settings,
            export_path=export_path,
            demo_mode=demo_20,
        )
        self.window.update_payload(self._latest_payload)

        self.tray = None
        if not demo_20:
            self.tray = tray.TrayController(
                on_toggle_popup=self.handle_toggle_popup,
                on_refresh=self.handle_refresh,
                on_add_account=self.handle_add_account,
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
        nxt = self.collector.next_refresh_ts if self.collector else 0.0
        self.window.update_payload(payload, next_refresh_ts=nxt)
        self._update_tray(busy=False)
        return False

    def _on_collector_busy(self, busy: bool) -> bool:
        nxt = self.collector.next_refresh_ts if self.collector else 0.0
        self.window.set_busy(busy, next_refresh_ts=nxt)
        if busy:
            self._update_tray(busy=True)
        return False

    def handle_toggle_popup(self, anchor: Optional[Tuple[int, int]] = None) -> None:
        if not self.window.get_visible() and anchor is None and self.tray:
            anchor = self.tray.get_anchor()
        self.window.toggle_at(anchor)

    def handle_refresh(self) -> None:
        if self.collector:
            self.collector.trigger_refresh()

    def handle_refresh_one(self, email: str) -> None:
        if self.collector:
            self.collector.refresh_single_async(email)

    def handle_add_account(self, login_hint: Optional[str] = None) -> None:
        if self.demo_20 or not self.store:
            return
        if not self.window.get_visible():
            self.window.show_all()
            self.window.position_near(self.tray.get_anchor() if self.tray else None)
            self.window.present()
        if self._oauth_running:
            self.window.show_banner("info", "Já existe um login Google em andamento no navegador.", show_cancel=True)
            return

        self._oauth_running = True
        cancel_ev = threading.Event()
        self._oauth_cancel = cancel_ev
        hint_msg = f" Selecione a conta {login_hint}." if login_hint else ""
        self.window.show_banner(
            "info",
            f"Abrindo login Google no navegador.{hint_msg} Conclua a autorização na aba aberta.",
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
        self.window.show_banner("info", msg, show_cancel=True)
        return False

    def _on_oauth_success(self, email: str, payload: Dict[str, Any]) -> bool:
        self._oauth_running = False
        self._oauth_cancel = None
        self._latest_payload = payload
        self.window.update_payload(payload)
        self.window.show_banner("ok", f"Conta {email} conectada! Coletando cotas…", auto_hide_sec=6)
        self._update_tray(busy=True)
        if self.collector:
            self.collector.refresh_single_async(email)
        return False

    def _on_oauth_error(self, msg: str) -> bool:
        self._oauth_running = False
        self._oauth_cancel = None
        self.window.show_banner("error", msg, auto_hide_sec=10)
        return False

    def handle_cancel_oauth(self) -> None:
        if self._oauth_cancel:
            self._oauth_cancel.set()

    def handle_import_local(self) -> None:
        if self.demo_20 or not self.store:
            return
        if not self.window.get_visible():
            self.window.show_all()
            self.window.position_near(self.tray.get_anchor() if self.tray else None)
            self.window.present()
        self.window.show_banner("info", "Lendo sessão local do Antigravity (somente leitura)...")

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

    def handle_remove_account(self, email: str) -> None:
        if not self.store:
            return
        if self.store.remove_account(email):
            payload = self.store.export_quotas()
            self._latest_payload = payload
            self.window.update_payload(payload)
            self._update_tray(busy=False)
            self.window.show_banner("ok", f"Conta {email} removida.", auto_hide_sec=4)

    def handle_set_label(self, email: str, label: str) -> None:
        if not self.store:
            return
        self.store.set_label(email, label)
        payload = self.store.build_public_export()
        self._latest_payload = payload
        self.window.update_payload(payload)

    def handle_settings_change(self, updates: Dict[str, Any]) -> None:
        if not self.store:
            return
        self.store.update_settings(**updates)
        if "refresh_interval_sec" in updates and self.collector:
            self.collector.next_refresh_ts = 0.0
            self.collector.trigger_refresh()

    def handle_open_quotas_json(self) -> None:
        path = self.store.export_path if self.store else constants.quotas_export_file()
        ui.open_path_in_desktop(path if path.exists() else path.parent)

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
            if cmd == "show":
                if not self.window.get_visible():
                    self.window.show_all()
                    self.window.position_near(self.tray.get_anchor() if self.tray else None)
                self.window.present()
            elif cmd == "toggle":
                self.handle_toggle_popup(self.tray.get_anchor() if self.tray else None)
            elif cmd == "refresh":
                self.handle_refresh()
            elif cmd == "add-account":
                self.handle_add_account()
            elif cmd == "import-local":
                self.handle_import_local()
            elif cmd == "quit":
                self.handle_quit()
            return False

        GLib.idle_add(_dispatch)

    def run(self) -> int:
        if not self.demo_20:
            if not self._lock.acquire():
                logger.info("Instância já ativa; enviando comando IPC 'show'.")
                security.send_ipc_command("show")
                return 0
            self._lock.start_ipc(self._on_ipc_command)

        signal.signal(signal.SIGINT, lambda *_a: GLib.idle_add(self.handle_quit))
        signal.signal(signal.SIGTERM, lambda *_a: GLib.idle_add(self.handle_quit))

        if self.collector:
            self.collector.start(run_immediately=bool(self.store and self.store.list_account_records()))

        if not self.start_minimized:
            self.window.show_all()
            self.window.position_near(self.tray.get_anchor() if self.tray else None)
            self.window.present()

        Gtk.main()
        return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=constants.APP_NAME)
    parser.add_argument("--minimized", action="store_true", help="Inicia apenas no system tray.")
    parser.add_argument("--show", action="store_true", help="Abre a janela popup da instância ativa.")
    parser.add_argument("--refresh", action="store_true", help="Força atualização das cotas agora.")
    parser.add_argument("--add-account", action="store_true", help="Inicia login Google de nova conta.")
    parser.add_argument("--import-local", action="store_true", help="Importa sessão local do Antigravity (read-only) e sai ou abre.")
    parser.add_argument("--once", action="store_true", help="Executa uma coleta em CLI, atualiza quotas.json e sai.")
    parser.add_argument("--print-json", action="store_true", help="Com --once, imprime o JSON sanitizado na saída.")
    parser.add_argument("--demo-20", action="store_true", help="Abre visualização isolada com 24 contas sintéticas (não altera dados reais).")
    args = parser.parse_args(argv)

    # Comandos IPC rápidos quando instância já estiver em execução.
    if not args.demo_20 and not args.once:
        if args.refresh and security.send_ipc_command("refresh"):
            return 0
        if args.add_account and security.send_ipc_command("add-account"):
            return 0
        if args.import_local and security.send_ipc_command("import-local"):
            return 0
        if args.show and security.send_ipc_command("show"):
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
        col = collector.QuotaCollector(st)
        payload = col.collect_all(force=True)
        if args.print_json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    app = QuotaMonitorApp(start_minimized=args.minimized, demo_20=args.demo_20)
    if args.add_account and not args.demo_20:
        GLib.idle_add(app.handle_add_account)
    elif args.import_local and not args.demo_20:
        GLib.idle_add(app.handle_import_local)
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
