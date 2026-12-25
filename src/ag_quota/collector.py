"""Coletor paralelo em background com refresh OAuth e respeito a backoff/429."""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, Optional

from . import cloudcode, codex, constants, local_detect, oauth, security, store, sync_client

logger = security.get_logger("ag_quota.collector")


class QuotaCollector:
    """Agenda e executa coletas somente leitura para 20+ contas sem bloquear a UI."""

    def __init__(
        self,
        account_store: store.AccountStore,
        on_update: Optional[Callable[[Dict[str, Any]], None]] = None,
        on_busy_change: Optional[Callable[[bool], None]] = None,
    ):
        self.store = account_store
        self.on_update = on_update
        self.on_busy_change = on_busy_change
        self._stop_event = threading.Event()
        self._trigger_event = threading.Event()
        self._collect_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._backoff_until: Dict[str, float] = {}
        self.is_busy = False
        self.next_refresh_ts: float = 0.0

    def start(self, run_immediately: bool = True) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        if run_immediately:
            self._trigger_event.set()
        self._thread = threading.Thread(target=self._loop, name="ag-quota-collector", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._trigger_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def trigger_refresh(self) -> None:
        self._trigger_event.set()

    def refresh_single_async(self, email: str) -> None:
        def _run() -> None:
            self._set_busy(True)
            try:
                rec = self.store.get_account_record(email)
                if rec:
                    self._collect_one(rec, force=True)
                    payload = self.store.export_quotas()
                    if self.on_update:
                        self.on_update(payload)
            finally:
                self._set_busy(False)

        threading.Thread(target=_run, name="ag-quota-single", daemon=True).start()

    def _set_busy(self, busy: bool) -> None:
        self.is_busy = busy
        if self.on_busy_change:
            self.on_busy_change(busy)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            settings = self.store.get_settings()
            interval = int(settings.get("refresh_interval_sec", constants.DEFAULT_REFRESH_INTERVAL_SEC))
            if self._trigger_event.is_set():
                self._trigger_event.clear()
                self.collect_all(force=True)
                self.next_refresh_ts = time.time() + interval
            elif time.time() >= self.next_refresh_ts:
                self.collect_all(force=False)
                self.next_refresh_ts = time.time() + interval
            self._trigger_event.wait(timeout=1.0)

    def _collect_one(self, rec: Dict[str, Any], *, force: bool = False) -> None:
        email = rec["email"]
        provider = str(rec.get("provider") or "google").strip().lower()
        now = time.time()
        until = self._backoff_until.get(email, 0.0)
        if not force and now < until:
            return

        if provider == "codex":
            self._collect_codex(rec)
            return

        access_token = str(rec.get("access_token") or "")
        refresh_token = str(rec.get("refresh_token") or "")
        expires_at = rec.get("expires_at")
        client_id = rec.get("oauth_client_id") or constants.DEFAULT_OAUTH_CLIENT_ID
        project_id = rec.get("project_id")
        ua = str(self.store.get_settings().get("user_agent") or constants.DEFAULT_USER_AGENT)

        # Renova token proativamente se ausente ou prestes a expirar (< 90s).
        needs_refresh = not access_token or not expires_at or float(expires_at) <= (now + 90)
        if needs_refresh:
            try:
                tok = oauth.refresh_access_token(refresh_token, oauth_client_id=client_id)
                access_token = tok["access_token"]
                self.store.update_tokens(
                    email,
                    access_token=access_token,
                    expires_at=tok["expires_at"],
                    refresh_token=tok.get("refresh_token"),
                )
            except oauth.OAuthError as exc:
                status_kind = "network_error" if exc.retryable else "needs_relogin"
                self.store.record_quota_result(
                    email,
                    {
                        "status": status_kind,
                        "error_code": exc.code,
                        "error_message": str(exc),
                    },
                )
                logger.warning("Refresh falhou para %s: %s", security.mask_email(email), exc.code)
                return

        res = cloudcode.fetch_account_quota(access_token, project_id=project_id, user_agent=ua)

        # Se 401 mesmo com token aparentemente válido, tenta um único refresh reativo.
        if res.get("status") == "needs_relogin" and res.get("error_code") == "unauthenticated" and refresh_token:
            try:
                tok = oauth.refresh_access_token(refresh_token, oauth_client_id=client_id, max_retries=1)
                access_token = tok["access_token"]
                self.store.update_tokens(
                    email,
                    access_token=access_token,
                    expires_at=tok["expires_at"],
                    refresh_token=tok.get("refresh_token"),
                )
                res = cloudcode.fetch_account_quota(access_token, project_id=project_id, user_agent=ua)
            except oauth.OAuthError as exc:
                res = {
                    "status": "network_error" if exc.retryable else "needs_relogin",
                    "error_code": exc.code,
                    "error_message": str(exc),
                }

        if res.get("status") == "rate_limited":
            wait_sec = int(res.get("retry_after_sec") or 120)
            self._backoff_until[email] = time.time() + wait_sec
        elif res.get("status") == "ok":
            self._backoff_until.pop(email, None)

        self.store.record_quota_result(email, res)

    def _collect_codex(self, rec: Dict[str, Any]) -> None:
        email = rec["email"]
        access_token = str(rec.get("access_token") or "")
        account_id = rec.get("account_id")
        res = codex.fetch_codex_quota(access_token, account_id=account_id)
        # Se 401/403 e a conta veio de ~/.codex/auth.json, relê somente leitura caso o Codex CLI tenha renovado.
        if res.get("status") == "needs_relogin" and rec.get("source") == "codex_local":
            try:
                fresh = codex.read_local_codex_auth()
                if fresh.get("access_token") and fresh["access_token"] != access_token:
                    access_token = fresh["access_token"]
                    account_id = fresh.get("account_id") or account_id
                    self.store.update_tokens(
                        email,
                        access_token=access_token,
                        expires_at=fresh.get("expires_at"),
                        refresh_token=fresh.get("refresh_token"),
                    )
                    res = codex.fetch_codex_quota(access_token, account_id=account_id)
            except codex.CodexError:
                pass
        if res.get("status") == "rate_limited":
            wait_sec = int(res.get("retry_after_sec") or 120)
            self._backoff_until[email] = time.time() + wait_sec
        elif res.get("status") == "ok":
            self._backoff_until.pop(email, None)
        self.store.record_quota_result(email, res)

    def collect_all(self, *, force: bool = False) -> Dict[str, Any]:
        if not self._collect_lock.acquire(blocking=False):
            return self.store.build_public_export()
        self._set_busy(True)
        try:
            self.store.set_active_local(local_detect.detect_local_active_accounts())
            records = self.store.list_account_records()
            if records:
                workers = min(constants.MAX_COLLECT_WORKERS, max(1, len(records)))
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = [pool.submit(self._collect_one, rec, force=force) for rec in records]
                    for fut in as_completed(futures):
                        try:
                            fut.result()
                        except Exception as exc:
                            logger.error("Erro inesperado em worker de coleta: %s", security.redact_secrets(str(exc)))
            payload = self.store.export_quotas()
            settings = self.store.get_settings()
            if settings.get("sync_enabled") and settings.get("sync_url") and settings.get("sync_write_token"):
                try:
                    sync_client.push_quotas_if_needed(
                        str(settings["sync_url"]),
                        str(settings["sync_write_token"]),
                        payload,
                        min_interval_sec=int(settings.get("sync_min_interval_sec", constants.DEFAULT_SYNC_MIN_INTERVAL_SEC)),
                        heartbeat_sec=int(settings.get("sync_heartbeat_sec", constants.DEFAULT_SYNC_HEARTBEAT_SEC)),
                    )
                except sync_client.SyncError as exc:
                    logger.warning("Push Cloudflare ignorado: %s", exc)
            if self.on_update:
                self.on_update(payload)
            return payload
        finally:
            self._set_busy(False)
            self._collect_lock.release()
