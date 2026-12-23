"""Cliente HTTP somente stdlib para sincronizacao com o Cloudflare Worker (quotas + cofre E2EE)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.sync")


class SyncError(RuntimeError):
    """Erro seguro ao sincronizar com o backend Cloudflare Worker."""


def _normalize_base_url(base_url: str) -> str:
    url = base_url.strip().rstrip("/")
    if not url.startswith(("https://", "http://")):
        raise SyncError("URL de sync invalida (use https://...).")
    return url


def _headers(token: str, content_type: Optional[str] = None) -> Dict[str, str]:
    h = {
        "User-Agent": f"{constants.APP_ID}/{constants.APP_VERSION}",
        "Accept": "application/json",
    }
    if token:
        h["Authorization"] = f"Bearer {token.strip()}"
    if content_type:
        h["Content-Type"] = content_type
    return h


def check_health(base_url: str) -> Tuple[bool, str]:
    url = _normalize_base_url(base_url) + "/health"
    req = urllib.request.Request(url, headers=_headers(""), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return (bool(data.get("ok")), "Servidor online")
    except Exception as exc:
        return (False, security.redact_secrets(str(exc)))


def push_quotas(base_url: str, write_token: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Envia snapshot publico quotas.json (sem segredos) para PUT /v1/quotas."""
    if not write_token.strip():
        raise SyncError("Token de escrita (sync_write_token) nao configurado.")
    url = _normalize_base_url(base_url) + "/v1/quotas"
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
        logger.info("Sync Cloudflare concluido (%d contas, %d bytes)", len(payload.get("accounts") or []), len(raw))
        return res if isinstance(res, dict) else {"ok": True}
    except urllib.error.HTTPError as exc:
        raise SyncError(f"Erro HTTP {exc.code} ao enviar cotas para sync.") from exc
    except OSError as exc:
        raise SyncError(f"Falha de rede no sync: {security.redact_secrets(str(exc))}") from exc


def pull_quotas(base_url: str, read_token: str) -> Dict[str, Any]:
    """Le ultimo snapshot de cotas em GET /v1/quotas."""
    if not read_token.strip():
        raise SyncError("Token de leitura (sync_read_token) nao configurado.")
    url = _normalize_base_url(base_url) + "/v1/quotas"
    req = urllib.request.Request(url, headers=_headers(read_token), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("accounts"), list):
            raise SyncError("Resposta inesperada de /v1/quotas.")
        return data
    except urllib.error.HTTPError as exc:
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
