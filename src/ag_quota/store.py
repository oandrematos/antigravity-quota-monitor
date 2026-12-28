"""Persistência segura de 20+ contas, preferências e exportação quotas.json para a Luna."""

from __future__ import annotations

import os
import threading
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.store")

DEFAULT_SETTINGS: Dict[str, Any] = {
    "refresh_interval_sec": constants.DEFAULT_REFRESH_INTERVAL_SEC,
    "sort_by": "best_quota",
    "show_only_issues": False,
    "autostart": True,
    "user_agent": constants.DEFAULT_USER_AGENT,
    "tray_chart_style": "circular",
    "window_chart_style": "circular",
    "same_chart_style": True,
    "favorite_chart_styles": ["circular", "segmented", "altimeter", "saturn_ring"],
    "recent_chart_styles": [],
    "show_argon_in_pro": True,
    "theme_id": "antigravity-slate",
    "appearance_mode": "system",
    "liquid_glass": True,
    "check_updates_on_start": True,
    "github_repo": constants.GITHUB_REPO,
    "window_width": 1040,
    "window_height": 700,
    "sync_enabled": False,
    "sync_url": "",
    "sync_write_token": "",
    "sync_read_token": "",
    "sync_min_interval_sec": constants.DEFAULT_SYNC_MIN_INTERVAL_SEC,
    "sync_heartbeat_sec": constants.DEFAULT_SYNC_HEARTBEAT_SEC,
}

VALID_SORT_KEYS = (
    "best_quota",
    "gemini_5h",
    "claude_gpt_5h",
    "next_reset",
    "reset_5h",
    "reset_weekly",
    "email",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso_timestamp(value: Optional[str]) -> Optional[float]:
    """Converte ISO 8601 (incluindo RFC3339Nano do Go) para epoch seconds UTC."""
    if not value or not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    # Python 3.12 fromisoformat aceita até 6 dígitos fracionários; trunca nanos.
    if "." in s:
        head, rest = s.split(".", 1)
        tz_pos = -1
        for sep in ("+", "-"):
            pos = rest.find(sep)
            if pos != -1:
                tz_pos = pos
                break
        if tz_pos != -1:
            frac = rest[:tz_pos][:6]
            tz = rest[tz_pos:]
            s = f"{head}.{frac}{tz}"
        else:
            s = f"{head}.{rest[:6]}"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except ValueError:
        return None


VALID_FAMILY_ROLES = ("unknown", "owner", "member")


def compute_trial_days_left(trial_ends_at: Optional[str]) -> Optional[int]:
    """Retorna quantos dias restam para o fim do teste gratis (YYYY-MM-DD), ou None."""
    if not trial_ends_at or not isinstance(trial_ends_at, str):
        return None
    s = trial_ends_at.strip()[:10]
    try:
        target = date.fromisoformat(s)
    except ValueError:
        return None
    return (target - date.today()).days


def compute_best_score(snapshot: Optional[Dict[str, Any]]) -> float:
    """Pontuação de cota livre (0..100) usada para destacar e ordenar a melhor conta."""
    if not snapshot:
        return -1.0
    status = snapshot.get("status", "unknown")
    if status in ("needs_relogin", "no_quota"):
        return -1.0
    groups = snapshot.get("groups") or {}
    gem = groups.get("gemini") or {}
    c3p = groups.get("claude_gpt") or {}
    codex_g = groups.get("codex") or {}
    vals_5h: List[float] = []
    vals_wk: List[float] = []
    for grp in (gem, c3p, codex_g):
        b5 = grp.get("window_5h")
        if isinstance(b5, dict) and b5.get("remaining_pct") is not None:
            vals_5h.append(float(b5["remaining_pct"]))
        bw = grp.get("window_weekly")
        if isinstance(bw, dict) and bw.get("remaining_pct") is not None:
            vals_wk.append(float(bw["remaining_pct"]))
    if not vals_5h and not vals_wk:
        return -1.0
    # Prioriza folga nas janelas de 5h, usando semanal como desempate/fator.
    score_5h = sum(vals_5h) / len(vals_5h) if vals_5h else 0.0
    score_wk = sum(vals_wk) / len(vals_wk) if vals_wk else score_5h
    base = (0.7 * score_5h) + (0.3 * score_wk)
    # Penaliza levemente snapshot stale (falha de rede transitória) frente a leitura viva.
    if snapshot.get("is_stale"):
        base *= 0.85
    return round(base, 2)


def _group_window_pct(snapshot: Optional[Dict[str, Any]], group_key: str, window_key: str = "window_5h") -> float:
    if not snapshot:
        return -1.0
    grp = (snapshot.get("groups") or {}).get(group_key) or {}
    win = grp.get(window_key)
    if isinstance(win, dict) and win.get("remaining_pct") is not None:
        return float(win["remaining_pct"])
    return -1.0


def _earliest_reset_ts(
    snapshot: Optional[Dict[str, Any]],
    window_keys: Tuple[str, ...] = ("window_5h", "window_weekly", "argon_weekly"),
    group_keys: Optional[Tuple[str, ...]] = None,
) -> float:
    if not snapshot:
        return float("inf")
    now = time.time()
    best = float("inf")
    groups = snapshot.get("groups") or {}
    items = [groups.get(gk) or {} for gk in group_keys] if group_keys else list(groups.values())
    for grp in items:
        for wkey in window_keys:
            win = grp.get(wkey)
            if isinstance(win, dict) and win.get("reset_time"):
                ts = parse_iso_timestamp(win["reset_time"])
                if ts is not None and ts > now and ts < best:
                    best = ts
    return best


def sort_account_snapshots(items: List[Dict[str, Any]], sort_by: str) -> List[Dict[str, Any]]:
    if sort_by == "gemini_5h":
        return sorted(
            items,
            key=lambda a: (
                -_group_window_pct(a, "gemini", "window_5h"),
                -_group_window_pct(a, "gemini", "window_weekly"),
                a.get("email", "").lower(),
            ),
        )
    if sort_by == "claude_gpt_5h":
        return sorted(
            items,
            key=lambda a: (
                -_group_window_pct(a, "claude_gpt", "window_5h"),
                -_group_window_pct(a, "claude_gpt", "window_weekly"),
                a.get("email", "").lower(),
            ),
        )
    if sort_by == "next_reset":
        return sorted(
            items,
            key=lambda a: (
                _earliest_reset_ts(a),
                -compute_best_score(a),
                a.get("email", "").lower(),
            ),
        )
    if sort_by == "reset_5h":
        return sorted(
            items,
            key=lambda a: (
                _earliest_reset_ts(
                    a,
                    ("window_5h",),
                    ("codex",) if a.get("provider") == "codex" else ("gemini",),
                ),
                -compute_best_score(a),
                a.get("email", "").lower(),
            ),
        )
    if sort_by == "reset_weekly":
        return sorted(
            items,
            key=lambda a: (
                _earliest_reset_ts(
                    a,
                    ("window_weekly",),
                    ("codex",) if a.get("provider") == "codex" else ("gemini",),
                ),
                -compute_best_score(a),
                a.get("email", "").lower(),
            ),
        )
    if sort_by == "email":
        return sorted(items, key=lambda a: (a.get("label") or a.get("email") or "").lower())
    return sorted(
        items,
        key=lambda a: (
            -float(a.get("best_score", -1.0)),
            a.get("email", "").lower(),
        ),
    )


class AccountStore:
    """Armazena contas/tokens em chmod 600 e exporta quotas.json sem segredos."""

    def __init__(
        self,
        accounts_path: Optional[Path] = None,
        settings_path: Optional[Path] = None,
        export_path: Optional[Path] = None,
    ):
        self.accounts_path = accounts_path or constants.accounts_file()
        self.settings_path = settings_path or constants.settings_file()
        self.export_path = export_path or constants.quotas_export_file()
        self._lock = threading.RLock()
        self._accounts: Dict[str, Dict[str, Any]] = {}
        self._settings: Dict[str, Any] = dict(DEFAULT_SETTINGS)
        self._last_refresh_at: Optional[str] = None
        self._active_local: Dict[str, Optional[str]] = {"antigravity": None, "codex": None}
        self.load()

    def set_active_local(self, active_local: Dict[str, Optional[str]]) -> None:
        with self._lock:
            self._active_local = {
                "antigravity": (active_local.get("antigravity") or "").strip().lower() or None,
                "codex": (active_local.get("codex") or "").strip().lower() or None,
            }

    def load(self) -> None:
        with self._lock:
            raw_acc = security.read_json_safe(self.accounts_path, default={})
            self._accounts = {}
            if isinstance(raw_acc, dict):
                acc_map = raw_acc.get("accounts")
                if isinstance(acc_map, dict):
                    for email, entry in acc_map.items():
                        if isinstance(email, str) and isinstance(entry, dict):
                            self._accounts[email.lower()] = entry
                self._last_refresh_at = raw_acc.get("last_refresh_at")

            raw_set = security.read_json_safe(self.settings_path, default={})
            merged = dict(DEFAULT_SETTINGS)
            if isinstance(raw_set, dict):
                for k, v in raw_set.items():
                    if k in DEFAULT_SETTINGS:
                        merged[k] = v
            # Garante intervalo no range permitido (1..5 min).
            interval = int(merged.get("refresh_interval_sec", constants.DEFAULT_REFRESH_INTERVAL_SEC))
            merged["refresh_interval_sec"] = max(
                constants.MIN_REFRESH_INTERVAL_SEC,
                min(constants.MAX_REFRESH_INTERVAL_SEC, interval),
            )
            if merged.get("sort_by") not in VALID_SORT_KEYS:
                merged["sort_by"] = "best_quota"
            for style_key in ("tray_chart_style", "window_chart_style"):
                val = merged.get(style_key)
                if val == "dense":
                    val = "table"
                if val not in constants.VALID_CHART_STYLES:
                    val = "circular"
                merged[style_key] = val
            merged["window_width"] = max(760, int(merged.get("window_width", 1040)))
            merged["window_height"] = max(520, int(merged.get("window_height", 700)))
            if merged.get("appearance_mode") not in ("system", "light", "dark"):
                merged["appearance_mode"] = "system"
            self._settings = merged

    def _save_accounts_locked(self) -> None:
        payload = {
            "schema_version": constants.SCHEMA_VERSION,
            "updated_at": utc_now_iso(),
            "last_refresh_at": self._last_refresh_at,
            "accounts": self._accounts,
        }
        security.write_json_atomic(self.accounts_path, payload, mode=0o600)

    def _save_settings_locked(self) -> None:
        security.write_json_atomic(self.settings_path, self._settings, mode=0o600)

    def get_settings(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._settings)

    def update_settings(self, **kwargs: Any) -> Dict[str, Any]:
        with self._lock:
            for k, v in kwargs.items():
                if k == "refresh_interval_sec":
                    v = max(
                        constants.MIN_REFRESH_INTERVAL_SEC,
                        min(constants.MAX_REFRESH_INTERVAL_SEC, int(v)),
                    )
                if k == "sort_by" and v not in VALID_SORT_KEYS:
                    continue
                if k in ("tray_chart_style", "window_chart_style") and v not in constants.VALID_CHART_STYLES:
                    continue
                if k == "appearance_mode" and v not in ("system", "light", "dark"):
                    continue
                if k in DEFAULT_SETTINGS:
                    self._settings[k] = v
            self._save_settings_locked()
            return dict(self._settings)

    def list_account_records(self) -> List[Dict[str, Any]]:
        """Retorna cópias rasas dos registros internos (contém tokens, uso exclusivo interno)."""
        with self._lock:
            return [dict(v) for v in self._accounts.values()]

    def get_account_record(self, email: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            rec = self._accounts.get(email.lower())
            return dict(rec) if rec else None

    def upsert_account(
        self,
        email: str,
        access_token: str,
        refresh_token: str,
        expires_at: Optional[float],
        *,
        label: Optional[str] = None,
        project_id: Optional[str] = None,
        account_id: Optional[str] = None,
        provider: Optional[str] = None,
        source: str = "oauth",
        oauth_client_id: Optional[str] = None,
        is_trial: Optional[bool] = None,
        trial_ends_at: Optional[str] = None,
        family_role: Optional[str] = None,
        family_group: Optional[str] = None,
    ) -> Dict[str, Any]:
        key = email.strip().lower()
        now_iso = utc_now_iso()
        with self._lock:
            existing = self._accounts.get(key, {})
            prov = (provider or existing.get("provider") or "google").strip().lower()
            role = family_role if family_role in VALID_FAMILY_ROLES else existing.get("family_role", "unknown")
            entry = {
                "email": key,
                "label": label if label is not None else existing.get("label", ""),
                "provider": prov,
                "source": source,
                "added_at": existing.get("added_at", now_iso),
                "updated_at": now_iso,
                "access_token": access_token,
                "refresh_token": refresh_token or existing.get("refresh_token", ""),
                "expires_at": expires_at,
                "project_id": project_id if project_id is not None else existing.get("project_id"),
                "account_id": account_id if account_id is not None else existing.get("account_id"),
                "oauth_client_id": oauth_client_id or existing.get("oauth_client_id") or constants.DEFAULT_OAUTH_CLIENT_ID,
                "tier": existing.get("tier"),
                "plan_name": existing.get("plan_name"),
                "is_trial": bool(is_trial) if is_trial is not None else bool(existing.get("is_trial", False)),
                "trial_ends_at": (trial_ends_at.strip()[:10] or None) if trial_ends_at is not None else existing.get("trial_ends_at"),
                "family_role": role,
                "family_group": family_group.strip()[:40] if family_group is not None else str(existing.get("family_group") or ""),
                "last_snapshot": existing.get("last_snapshot"),
                "status": "pending",
                "error_code": None,
                "error_message": None,
            }
            self._accounts[key] = entry
            self._save_accounts_locked()
            return dict(entry)

    def set_account_meta(
        self,
        email: str,
        *,
        label: Optional[str] = None,
        is_trial: Optional[bool] = None,
        trial_ends_at: Optional[str] = None,
        family_role: Optional[str] = None,
        family_group: Optional[str] = None,
    ) -> None:
        key = email.strip().lower()
        with self._lock:
            entry = self._accounts.get(key)
            if not entry:
                return
            if label is not None:
                entry["label"] = label.strip()[:60]
            if is_trial is not None:
                entry["is_trial"] = bool(is_trial)
            if trial_ends_at is not None:
                cleaned = trial_ends_at.strip()[:10]
                if not cleaned:
                    entry["trial_ends_at"] = None
                else:
                    try:
                        date.fromisoformat(cleaned)
                        entry["trial_ends_at"] = cleaned
                    except ValueError:
                        entry["trial_ends_at"] = None
            if family_role in VALID_FAMILY_ROLES:
                entry["family_role"] = family_role
            if family_group is not None:
                entry["family_group"] = family_group.strip()[:40]
            entry["updated_at"] = utc_now_iso()
            self._save_accounts_locked()
            self.export_quotas_locked()

    def import_vault_records(self, records: List[Dict[str, Any]]) -> int:
        """Mescla contas decifradas de um cofre .agvault no armazenamento local."""
        count = 0
        for rec in records:
            if not isinstance(rec, dict) or not rec.get("email"):
                continue
            self.upsert_account(
                email=str(rec["email"]),
                access_token=str(rec.get("access_token") or ""),
                refresh_token=str(rec.get("refresh_token") or ""),
                expires_at=rec.get("expires_at"),
                label=rec.get("label"),
                project_id=rec.get("project_id"),
                account_id=rec.get("account_id"),
                provider=str(rec.get("provider") or "google"),
                source=str(rec.get("source") or "vault_import"),
                oauth_client_id=rec.get("oauth_client_id"),
                is_trial=rec.get("is_trial"),
                trial_ends_at=rec.get("trial_ends_at"),
                family_role=rec.get("family_role"),
                family_group=rec.get("family_group"),
            )
            count += 1
        return count

    def update_tokens(
        self,
        email: str,
        access_token: str,
        expires_at: Optional[float],
        refresh_token: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> None:
        key = email.strip().lower()
        with self._lock:
            entry = self._accounts.get(key)
            if not entry:
                return
            entry["access_token"] = access_token
            entry["expires_at"] = expires_at
            if refresh_token:
                entry["refresh_token"] = refresh_token
            if project_id:
                entry["project_id"] = project_id
            entry["updated_at"] = utc_now_iso()
            self._save_accounts_locked()

    def set_label(self, email: str, label: str) -> None:
        key = email.strip().lower()
        with self._lock:
            entry = self._accounts.get(key)
            if not entry:
                return
            entry["label"] = label.strip()[:60]
            entry["updated_at"] = utc_now_iso()
            self._save_accounts_locked()
            self.export_quotas_locked()

    def remove_account(self, email: str) -> bool:
        key = email.strip().lower()
        with self._lock:
            if key not in self._accounts:
                return False
            del self._accounts[key]
            self._save_accounts_locked()
            self.export_quotas_locked()
            return True

    def record_quota_result(self, email: str, result: Dict[str, Any]) -> None:
        """Persiste resultado de coleta por conta preservando dado stale em erro transitório."""
        key = email.strip().lower()
        now_iso = utc_now_iso()
        with self._lock:
            entry = self._accounts.get(key)
            if not entry:
                return
            status = result.get("status", "error")
            entry["status"] = status
            entry["error_code"] = result.get("error_code")
            entry["error_message"] = security.redact_secrets(result.get("error_message") or "")
            entry["last_attempt_at"] = now_iso

            if result.get("plan_name"):
                entry["plan_name"] = result["plan_name"]
            if result.get("tier"):
                entry["tier"] = result["tier"]
            if result.get("project_id"):
                entry["project_id"] = result["project_id"]

            if status == "ok":
                entry["last_snapshot"] = {
                    "fetched_at": result.get("fetched_at", now_iso),
                    "endpoint": result.get("endpoint"),
                    "source": result.get("source"),
                    "plan_name": result.get("plan_name") or entry.get("plan_name"),
                    "tier": result.get("tier") or entry.get("tier"),
                    "groups": result.get("groups") or {},
                    "models": result.get("models") or [],
                }
            elif status == "no_quota":
                entry["last_snapshot"] = {
                    "fetched_at": result.get("fetched_at", now_iso),
                    "endpoint": result.get("endpoint"),
                    "source": result.get("source"),
                    "plan_name": result.get("plan_name") or entry.get("plan_name"),
                    "tier": result.get("tier") or entry.get("tier"),
                    "groups": {},
                    "models": [],
                }
            # Em erros transitórios ou de auth, preserva last_snapshot.
            self._last_refresh_at = now_iso
            self._save_accounts_locked()

    def build_public_export(self, sort_by: Optional[str] = None) -> Dict[str, Any]:
        """Monta payload público para quotas.json (ZERO tokens, refresh ou segredos)."""
        with self._lock:
            selected_sort = sort_by or self._settings.get("sort_by", "best_quota")
            accounts_out: List[Dict[str, Any]] = []
            counts = {
                "total": 0,
                "ok": 0,
                "stale": 0,
                "needs_relogin": 0,
                "no_quota": 0,
                "rate_limited": 0,
                "error": 0,
            }
            for rec in self._accounts.values():
                snap = rec.get("last_snapshot") or {}
                raw_status = rec.get("status", "pending")
                has_cached_groups = bool(snap.get("groups"))
                is_stale = raw_status in ("network_error", "rate_limited", "server_error", "error") and has_cached_groups

                if raw_status == "ok":
                    counts["ok"] += 1
                elif raw_status == "needs_relogin":
                    counts["needs_relogin"] += 1
                elif raw_status == "no_quota":
                    counts["no_quota"] += 1
                elif raw_status == "rate_limited":
                    counts["rate_limited"] += 1
                    if is_stale:
                        counts["stale"] += 1
                elif raw_status in ("network_error", "server_error", "location_unsupported", "error"):
                    counts["error"] += 1
                    if is_stale:
                        counts["stale"] += 1
                counts["total"] += 1

                provider = str(rec.get("provider") or "google").strip().lower()
                email_low = rec["email"].strip().lower()
                is_active_local = (
                    (provider == "codex" and self._active_local.get("codex") == email_low)
                    or (provider != "codex" and self._active_local.get("antigravity") == email_low)
                )
                is_trial = bool(rec.get("is_trial", False))
                trial_ends_at = rec.get("trial_ends_at") or None
                family_role = str(rec.get("family_role") or "unknown")
                if family_role not in VALID_FAMILY_ROLES:
                    family_role = "unknown"

                public_item: Dict[str, Any] = {
                    "email": rec["email"],
                    "label": rec.get("label") or "",
                    "provider": provider,
                    "auth_source": rec.get("source", "oauth"),
                    "plan_name": rec.get("plan_name") or snap.get("plan_name"),
                    "tier": rec.get("tier") or snap.get("tier"),
                    "is_active_local": is_active_local,
                    "is_trial": is_trial,
                    "trial_ends_at": trial_ends_at,
                    "trial_days_left": compute_trial_days_left(trial_ends_at) if is_trial else None,
                    "family_role": family_role,
                    "family_group": str(rec.get("family_group") or ""),
                    "status": raw_status,
                    "is_stale": is_stale,
                    "error_code": rec.get("error_code"),
                    "error_message": rec.get("error_message") or None,
                    "last_fetched_at": snap.get("fetched_at"),
                    "last_attempt_at": rec.get("last_attempt_at"),
                    "data_source": snap.get("source"),
                    "groups": snap.get("groups") or {},
                    "models": snap.get("models") or [],
                }
                public_item["best_score"] = compute_best_score(public_item)
                public_item["is_best"] = False
                accounts_out.append(public_item)

            accounts_out = sort_account_snapshots(accounts_out, selected_sort)

            best_email: Optional[str] = None
            best_score = -1.0
            for item in accounts_out:
                if item.get("provider", "google") != "google":
                    continue
                if item["status"] in ("ok", "network_error", "rate_limited") and item["best_score"] > best_score:
                    if item["groups"]:
                        best_score = item["best_score"]
                        best_email = item["email"]
            if best_email is not None:
                for item in accounts_out:
                    if item["email"] == best_email:
                        item["is_best"] = True
                        break

            return {
                "schema_version": constants.SCHEMA_VERSION,
                "app": constants.APP_ID,
                "app_version": constants.APP_VERSION,
                "generated_at": utc_now_iso(),
                "last_refresh_at": self._last_refresh_at,
                "refresh_interval_sec": self._settings["refresh_interval_sec"],
                "best_account": best_email,
                "summary": counts,
                "accounts": accounts_out,
            }

    def export_quotas_locked(self) -> Dict[str, Any]:
        payload = self.build_public_export()
        security.write_json_atomic(self.export_path, payload, mode=0o600)
        return payload

    def export_quotas(self) -> Dict[str, Any]:
        with self._lock:
            payload = self.export_quotas_locked()
        logger.info(
            "quotas.json atualizado (%d contas, %d ok)",
            payload["summary"]["total"],
            payload["summary"]["ok"],
        )
        return payload


def demo_payload_20plus(count: int = 24) -> Dict[str, Any]:
    """Gera conjunto realista de 20+ contas sintéticas (uso exclusivo em --demo-20)."""
    now = time.time()
    tiers = [("Ultra", "g1-ultra-tier"), ("Pro", "g1-pro-tier"), ("Free", "free-tier")]
    accounts: List[Dict[str, Any]] = []
    for idx in range(1, count + 1):
        plan_name, tier = tiers[idx % len(tiers)]
        email = f"conta.demo.{idx:02d}@example.com"
        label = f"Demo #{idx:02d}"
        if idx == 7:
            status = "needs_relogin"
            err_code = "invalid_grant"
            err_msg = "Sessão expirada: faça login novamente nesta conta."
            groups = {}
            is_stale = False
        elif idx == 15:
            status = "no_quota"
            err_code = "empty_groups"
            err_msg = "Conta sem cota ativa ou assinatura Antigravity."
            groups = {}
            is_stale = False
        else:
            status = "ok"
            err_code = None
            err_msg = None
            is_stale = False
            g5 = max(0, min(100, (100 - (idx * 7) % 98)))
            gw = max(0, min(100, (96 - (idx * 5) % 85)))
            c5 = max(0, min(100, (100 - (idx * 11) % 100)))
            cw = max(0, min(100, (92 - (idx * 6) % 88)))
            if idx == 1:
                g5, gw, c5, cw = 98.0, 94.0, 100.0, 96.0
            r5 = datetime.fromtimestamp(now + (idx * 720) % 18000 + 600, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            rw = datetime.fromtimestamp(now + (idx * 19000) % (6 * 86400) + 3600, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            gem_group: Dict[str, Any] = {
                "display_name": "Gemini Models",
                "window_5h": {"bucket_id": "gemini-5h", "remaining_fraction": g5 / 100, "remaining_pct": float(g5), "reset_time": r5},
                "window_weekly": {"bucket_id": "gemini-weekly", "remaining_fraction": gw / 100, "remaining_pct": float(gw), "reset_time": rw},
            }
            if plan_name == "Pro":
                gem_group["argon_weekly"] = {
                    "bucket_id": "gemini-argon-wtu-weekly",
                    "remaining_fraction": max(0, gw - 12) / 100,
                    "remaining_pct": float(max(0, gw - 12)),
                    "reset_time": rw,
                }
            groups = {
                "gemini": gem_group,
                "claude_gpt": {
                    "display_name": "Claude and GPT models",
                    "window_5h": {"bucket_id": "3p-5h", "remaining_fraction": c5 / 100, "remaining_pct": float(c5), "reset_time": r5},
                    "window_weekly": {"bucket_id": "3p-weekly", "remaining_fraction": cw / 100, "remaining_pct": float(cw), "reset_time": rw},
                },
            }
            if idx == 12:
                status = "network_error"
                is_stale = True
                err_code = "network_error"
                err_msg = "Sem conexão: exibindo último dado coletado."
        item = {
            "email": email,
            "label": label,
            "auth_source": "demo",
            "plan_name": plan_name,
            "tier": tier,
            "status": status,
            "is_stale": is_stale,
            "error_code": err_code,
            "error_message": err_msg,
            "last_fetched_at": utc_now_iso(),
            "last_attempt_at": utc_now_iso(),
            "data_source": "retrieveUserQuotaSummary",
            "groups": groups,
            "models": [
                {"model_id": "gemini-2.5-pro", "display_name": "Gemini Pro", "remaining_pct": 92.0, "reset_time": None},
                {"model_id": "claude-sonnet-4-6", "display_name": "Claude Sonnet 4.6", "remaining_pct": 88.0, "reset_time": None},
            ] if groups else [],
        }
        item["best_score"] = compute_best_score(item)
        item["is_best"] = False
        accounts.append(item)

    accounts = sort_account_snapshots(accounts, "best_quota")
    best_email = None
    for item in accounts:
        if item["groups"] and item["status"] == "ok":
            item["is_best"] = True
            best_email = item["email"]
            break
    return {
        "schema_version": constants.SCHEMA_VERSION,
        "app": constants.APP_ID,
        "app_version": constants.APP_VERSION,
        "generated_at": utc_now_iso(),
        "last_refresh_at": utc_now_iso(),
        "refresh_interval_sec": 120,
        "best_account": best_email,
        "summary": {
            "total": len(accounts),
            "ok": sum(1 for a in accounts if a["status"] == "ok"),
            "stale": sum(1 for a in accounts if a["is_stale"]),
            "needs_relogin": sum(1 for a in accounts if a["status"] == "needs_relogin"),
            "no_quota": sum(1 for a in accounts if a["status"] == "no_quota"),
            "rate_limited": 0,
            "error": sum(1 for a in accounts if a["status"] == "network_error"),
        },
        "accounts": accounts,
    }
