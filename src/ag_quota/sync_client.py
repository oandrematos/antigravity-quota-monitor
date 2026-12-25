"""Cliente HTTP somente stdlib para sincronizacao eficiente com o Cloudflare Worker.

Otimizacoes para o plano gratis do Cloudflare Workers KV (1.000 writes/dia):
- Calcula hash SHA-256 canonico ignorando timestamps volateis (generated_at, last_refresh_at, etc.).
- Ignora envios quando o conteudo real das cotas nao mudou (0 HTTP, 0 KV writes).
- Respeita intervalo minimo entre pushes (`sync_min_interval_sec`, padrao 5 min)
  e envia heartbeat no maximo 1x/hora (`sync_heartbeat_sec`, padrao 3600s).
- Aplica backoff exponencial em HTTP 429 / 5xx respeitando `Retry-After`.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.sync")

_VOLATILE_KEYS = frozenset({
    "generated_at",
    "last_refresh_at",
    "synced_at",
    "last_attempt_at",
    "last_fetched_at",
    "refresh_interval_sec",
    "content_hash",
})

_DEFAULT_429_BACKOFF_SEC = 900
_MAX_BACKOFF_SEC = 7200


class SyncError(RuntimeError):
    """Erro seguro ao sincronizar com o backend Cloudflare Worker."""


def _sync_state_file() -> Path:
    return constants.state_dir() / "sync_state.json"


def _normalize_base_url(base_url: str) -> str:
    url = base_url.strip().rstrip("/")
    if not url.startswith(("https://", "http://")):
        raise SyncError("URL de sync invalida (use https://...).")
    return url


def _headers(token: str, content_type: Optional[str] = None, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    h = {
        "User-Agent": f"{constants.APP_ID}/{constants.APP_VERSION}",
        "Accept": "application/json",
    }
    if token:
        h["Authorization"] = f"Bearer {token.strip()}"
    if content_type:
        h["Content-Type"] = content_type
    if extra:
        h.update(extra)
    return h


def _canonicalize(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _canonicalize(v) for k, v in sorted(node.items()) if k not in _VOLATILE_KEYS}
    if isinstance(node, list):
        return [_canonicalize(item) for item in node]
    return node


def compute_quotas_hash(payload: Dict[str, Any]) -> str:
    """Hash SHA-256 deterministico do conteudo real das cotas (ignora timestamps)."""
    accounts = list(payload.get("accounts") or [])
    accounts.sort(key=lambda a: str((a or {}).get("email") or "").lower())
    normalized = _canonicalize({**payload, "accounts": accounts})
    raw = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _load_state() -> Dict[str, Any]:
    data = security.read_json_safe(_sync_state_file(), default={})
    return data if isinstance(data, dict) else {}


def _save_state(state: Dict[str, Any]) -> None:
    try:
        security.write_json_atomic(_sync_state_file(), state, mode=0o600)
    except OSError as exc:
        logger.warning("Nao foi possivel salvar sync_state.json: %s", exc)


def _parse_retry_after(header_val: Optional[str]) -> Optional[int]:
    if not header_val:
        return None
    try:
        return max(60, min(_MAX_BACKOFF_SEC, int(float(header_val.strip()))))
    except ValueError:
        return None


def check_health(base_url: str) -> Tuple[bool, str]:
    url = _normalize_base_url(base_url) + "/health"
    req = urllib.request.Request(url, headers=_headers(""), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return (bool(data.get("ok")), "Servidor online")
    except Exception as exc:
        return (False, security.redact_secrets(str(exc)))


def push_quotas(
    base_url: str,
    write_token: str,
    payload: Dict[str, Any],
    *,
    force: bool = False,
) -> Dict[str, Any]:
    """Envia snapshot publico quotas.json (sem segredos) para PUT /v1/quotas."""
    if not write_token.strip():
        raise SyncError("Token de escrita (sync_write_token) nao configurado.")
    url = _normalize_base_url(base_url) + "/v1/quotas"
    if force:
        url += "?force=1"
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=raw,
        headers=_headers(write_token, "application/json"),
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        out = res if isinstance(res, dict) else {"ok": True}
        content_hash = compute_quotas_hash(payload)
        state = _load_state()
        state["last_hash"] = content_hash
        state["last_push_ts"] = time.time()
        state["backoff_until"] = 0.0
        state["consecutive_errors"] = 0
        _save_state(state)
        if out.get("skipped"):
            logger.info("Sync Cloudflare sem mudanca real (skip KV write, %d contas)", len(payload.get("accounts") or []))
        else:
            logger.info("Sync Cloudflare concluido (%d contas, %d bytes)", len(payload.get("accounts") or []), len(raw))
        return out
    except urllib.error.HTTPError as exc:
        state = _load_state()
        errs = int(state.get("consecutive_errors") or 0) + 1
        state["consecutive_errors"] = errs
        if exc.code == 429:
            wait = _parse_retry_after(exc.headers.get("Retry-After")) or _DEFAULT_429_BACKOFF_SEC
            state["backoff_until"] = time.time() + wait
            _save_state(state)
            raise SyncError(f"Limite diario/rate-limit (HTTP 429). Backoff de {wait}s ativado.") from exc
        if exc.code >= 500:
            wait = min(_MAX_BACKOFF_SEC, 120 * (2 ** min(errs - 1, 5)))
            state["backoff_until"] = time.time() + wait
            _save_state(state)
        raise SyncError(f"Erro HTTP {exc.code} ao enviar cotas para sync.") from exc
    except OSError as exc:
        raise SyncError(f"Falha de rede no sync: {security.redact_secrets(str(exc))}") from exc


def push_quotas_if_needed(
    base_url: str,
    write_token: str,
    payload: Dict[str, Any],
    *,
    min_interval_sec: int = constants.DEFAULT_SYNC_MIN_INTERVAL_SEC,
    heartbeat_sec: int = constants.DEFAULT_SYNC_HEARTBEAT_SEC,
    force: bool = False,
) -> Dict[str, Any]:
    """Envia para o Worker somente quando ha mudanca real, respeitando min_interval, heartbeat e backoff."""
    if force:
        return push_quotas(base_url, write_token, payload, force=True)

    now = time.time()
    state = _load_state()
    backoff_until = float(state.get("backoff_until") or 0.0)
    if now < backoff_until:
        rem = int(backoff_until - now)
        logger.debug("Sync Cloudflare em backoff (%ds restantes)", rem)
        return {"ok": True, "skipped": True, "reason": "backoff", "retry_in_sec": rem}

    content_hash = compute_quotas_hash(payload)
    last_hash = str(state.get("last_hash") or "")
    last_push_ts = float(state.get("last_push_ts") or 0.0)
    elapsed = now - last_push_ts

    changed = content_hash != last_hash
    if changed and elapsed >= max(60, int(min_interval_sec)):
        return push_quotas(base_url, write_token, payload, force=False)
    if not changed and elapsed >= max(300, int(heartbeat_sec)):
        # Heartbeat: ainda passa pela dedup do Worker (nao gasta KV write se igual).
        state["last_push_ts"] = now
        _save_state(state)
        return {"ok": True, "skipped": True, "reason": "unchanged_local"}

    reason = "min_interval" if changed else "unchanged_local"
    return {"ok": True, "skipped": True, "reason": reason}


def pull_quotas(base_url: str, read_token: str, *, etag: Optional[str] = None) -> Dict[str, Any]:
    """Le ultimo snapshot de cotas em GET /v1/quotas (suporta ETag / 304 Not Modified)."""
    if not read_token.strip():
        raise SyncError("Token de leitura (sync_read_token) nao configurado.")
    url = _normalize_base_url(base_url) + "/v1/quotas"
    extra = {"If-None-Match": etag} if etag else None
    req = urllib.request.Request(url, headers=_headers(read_token, extra=extra), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("accounts"), list):
            raise SyncError("Resposta inesperada de /v1/quotas.")
        return data
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return {"ok": True, "not_modified": True}
        raise SyncError(f"Erro HTTP {exc.code} ao ler cotas do sync.") from exc
    except OSError as exc:
        raise SyncError(f"Falha de rede ao ler sync: {security.redact_secrets(str(exc))}") from exc


def push_vault(base_url: str, write_token: str, vault_bytes: bytes) -> Dict[str, Any]:
    """Envia cofre criptografado E2EE (.agvault) para PUT /v1/vault."""
    if not write_token.strip():
        raise SyncError("Token de escrita (sync_write_token) nao configurado.")
    url = _normalize_base_url(base_url) + "/v1/vault"
    req = urllib.request.Request(
        url,
        data=vault_bytes,
        headers=_headers(write_token, "application/json"),
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        return res if isinstance(res, dict) else {"ok": True}
    except urllib.error.HTTPError as exc:
        raise SyncError(f"Erro HTTP {exc.code} ao enviar cofre E2EE.") from exc
    except OSError as exc:
        raise SyncError(f"Falha de rede ao enviar cofre: {security.redact_secrets(str(exc))}") from exc


def pull_vault(base_url: str, read_token: str) -> bytes:
    """Baixa cofre criptografado E2EE (.agvault) de GET /v1/vault."""
    if not read_token.strip():
        raise SyncError("Token de leitura (sync_read_token) nao configurado.")
    url = _normalize_base_url(base_url) + "/v1/vault"
    req = urllib.request.Request(url, headers=_headers(read_token), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise SyncError(f"Erro HTTP {exc.code} ao baixar cofre E2EE.") from exc
    except OSError as exc:
        raise SyncError(f"Falha de rede ao baixar cofre: {security.redact_secrets(str(exc))}") from exc
