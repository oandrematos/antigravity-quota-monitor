"""Cliente somente leitura de cotas do ChatGPT / Codex (wham/usage)."""

from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.codex")

CODEX_USAGE_URL = "https://chatgpt.com/backend-api/wham/usage"
CODEX_USER_AGENT = "codex-cli/0.1.0"
CODEX_AUTH_DEFAULT_PATH = Path.home() / ".codex" / "auth.json"
CODEX_MODELS_CACHE_PATH = Path.home() / ".codex" / "models_cache.json"


def _load_codex_visible_models(cache_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Le a lista oficial de modelos visiveis do Codex (~/.codex/models_cache.json)."""
    path = cache_path or CODEX_MODELS_CACHE_PATH
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    models = raw.get("models") if isinstance(raw, dict) else None
    if not isinstance(models, list):
        return []
    visible: List[Tuple[int, str, str]] = []
    for m in models:
        if not isinstance(m, dict):
            continue
        if m.get("visibility") != "list":
            continue
        slug = str(m.get("slug") or "").strip()
        if not slug:
            continue
        name = str(m.get("display_name") or slug).strip()
        # Normaliza 'GPT-6.3-Astra' -> 'GPT-6.3 Astra' para bater com o seletor.
        if name.startswith("GPT-") and name.count("-") >= 2:
            parts = name.split("-", 2)
            name = f"{parts[0]}-{parts[1]} {parts[2].replace('-', ' ')}"
        prio = int(m.get("priority") or 999)
        visible.append((prio, slug, name))
    visible.sort(key=lambda x: (x[0], x[2].lower()))
    return [{"model_id": slug, "display_name": name} for _, slug, name in visible]


class CodexError(RuntimeError):
    """Erro classificado ao ler auth/cota do ChatGPT / Codex."""

    def __init__(self, message: str, *, code: str = "codex_error", retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.retryable = retryable


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _unix_to_iso(val: Any) -> Optional[str]:
    if val is None:
        return None
    try:
        ts = float(val)
    except (TypeError, ValueError):
        return None
    if ts <= 0:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _decode_jwt_payload(jwt_token: str) -> Dict[str, Any]:
    """Decodifica apenas o payload JSON de um JWT local (uso exclusivo para email/id de exibicao)."""
    if not jwt_token or jwt_token.count(".") < 2:
        return {}
    try:
        part = jwt_token.split(".")[1]
        pad = "=" * ((4 - len(part) % 4) % 4)
        raw = base64.urlsafe_b64decode((part + pad).encode("ascii"))
        obj = json.loads(raw.decode("utf-8"))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def extract_email_from_codex_tokens(tokens: Dict[str, Any]) -> Optional[str]:
    """Extrai o e-mail de exibicao de tokens locais do Codex sem gravar ou logar segredos."""
    id_tok = str(tokens.get("id_token") or "")
    claims = _decode_jwt_payload(id_tok)
    email = claims.get("email")
    if isinstance(email, str) and "@" in email:
        return email.strip().lower()
    prof = claims.get("https://api.openai.com/profile")
    if isinstance(prof, dict):
        em = prof.get("email")
        if isinstance(em, str) and "@" in em:
            return em.strip().lower()
    return None


def read_local_codex_auth(auth_path: Optional[Path] = None) -> Dict[str, Any]:
    """Le ~/.codex/auth.json em modo 100% somente leitura."""
    path = auth_path or CODEX_AUTH_DEFAULT_PATH
    if not path.exists():
        raise CodexError("Arquivo local ~/.codex/auth.json nao encontrado.", code="no_codex_auth")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CodexError("Nao foi possivel ler ~/.codex/auth.json.", code="invalid_codex_auth") from exc
    if not isinstance(raw, dict):
        raise CodexError("Formato inesperado em ~/.codex/auth.json.", code="invalid_codex_auth")

    tokens = raw.get("tokens")
    if not isinstance(tokens, dict):
        raise CodexError("Sessao Codex local sem bloco 'tokens' OAuth (API Key direta nao possui cota wham).", code="no_codex_tokens")

    access_token = str(tokens.get("access_token") or "").strip()
    refresh_token = str(tokens.get("refresh_token") or "").strip()
    account_id = str(tokens.get("account_id") or "").strip() or None
    if not access_token:
        raise CodexError("Sessao Codex local sem access_token.", code="no_codex_tokens")

    email = extract_email_from_codex_tokens(tokens)
    expires_at: Optional[float] = None
    acc_claims = _decode_jwt_payload(access_token)
    if isinstance(acc_claims.get("exp"), (int, float)):
        expires_at = float(acc_claims["exp"])

    return {
        "email": email,
        "account_id": account_id,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_at": expires_at,
        "source": "codex_local",
    }


def _normalize_codex_window(win: Any, bucket_id: str, label: str, window_name: str) -> Optional[Dict[str, Any]]:
    if not isinstance(win, dict):
        return None
    used_pct = win.get("used_percent")
    if used_pct is None:
        return None
    try:
        used = max(0.0, min(100.0, float(used_pct)))
    except (TypeError, ValueError):
        return None
    rem_pct = round(max(0.0, min(100.0, 100.0 - used)), 1)
    reset_iso = _unix_to_iso(win.get("reset_at"))
    if not reset_iso and isinstance(win.get("reset_after_seconds"), (int, float)):
        secs = float(win["reset_after_seconds"])
        if secs > 0:
            reset_iso = _unix_to_iso(time.time() + secs)
    return {
        "bucket_id": bucket_id,
        "label": label,
        "window": window_name,
        "remaining_fraction": round(rem_pct / 100.0, 4),
        "remaining_pct": rem_pct,
        "used_percent": round(used, 1),
        "limit_window_seconds": win.get("limit_window_seconds"),
        "reset_time": reset_iso,
    }


def _format_plan_type(plan_type: Optional[str]) -> Optional[str]:
    if not plan_type:
        return None
    pt = str(plan_type).strip().lower()
    mapping = {
        "free": "Codex Free",
        "plus": "ChatGPT Plus",
        "pro": "ChatGPT Pro",
        "team": "ChatGPT Team",
        "business": "ChatGPT Business",
        "enterprise": "ChatGPT Enterprise",
    }
    return mapping.get(pt, f"ChatGPT {pt.title()}")


def parse_codex_usage(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normaliza resposta de /backend-api/wham/usage para o schema de quotas.json."""
    plan_type = payload.get("plan_type")
    plan_name = _format_plan_type(str(plan_type)) if plan_type else "ChatGPT Codex"
    tier = f"codex-{str(plan_type).strip().lower()}" if plan_type else "codex"
    rl = payload.get("rate_limit") or {}
    primary = rl.get("primary_window")
    secondary = rl.get("secondary_window")

    codex_group: Dict[str, Any] = {"display_name": "ChatGPT / Codex"}
    w_prim = _normalize_codex_window(primary, "codex-5h", "Codex 5h", "5h")
    w_sec = _normalize_codex_window(secondary, "codex-weekly", "Codex Semanal", "weekly")

    # Respeita duracao real caso primary seja semanal em algum plano.
    if w_prim:
        dur = w_prim.get("limit_window_seconds")
        if isinstance(dur, (int, float)) and dur >= 5 * 86400 and not w_sec:
            w_prim["bucket_id"] = "codex-weekly"
            w_prim["label"] = "Codex Semanal"
            w_prim["window"] = "weekly"
            codex_group["window_weekly"] = w_prim
        else:
            codex_group["window_5h"] = w_prim
    if w_sec:
        codex_group["window_weekly"] = w_sec

    models_out: List[Dict[str, Any]] = []
    usage_by_id: Dict[str, Dict[str, Any]] = {}
    model_usage = payload.get("model_usage")
    if isinstance(model_usage, dict):
        for mid, minfo in model_usage.items():
            if isinstance(minfo, dict):
                usage_by_id[str(mid)] = minfo

    rem_5h = (codex_group.get("window_5h") or {}).get("remaining_pct")
    rem_wk = (codex_group.get("window_weekly") or {}).get("remaining_pct")
    default_rem: Optional[float] = None
    for candidate in (rem_5h, rem_wk):
        if candidate is not None and (default_rem is None or float(candidate) < default_rem):
            default_rem = float(candidate)

    cached_visible = _load_codex_visible_models()
    if cached_visible:
        for item in cached_visible:
            mid = item["model_id"]
            minfo = usage_by_id.get(mid)
            if minfo is not None:
                avail = bool(minfo.get("available", True))
                pct = default_rem if (avail and default_rem is not None) else (100.0 if avail else 0.0)
                reset_t = _unix_to_iso(minfo.get("available_at")) if minfo.get("available_at") else None
            else:
                pct = default_rem if default_rem is not None else 100.0
                reset_t = None
            models_out.append(
                {
                    "model_id": mid,
                    "display_name": item["display_name"],
                    "remaining_pct": pct,
                    "remaining_fraction": round(pct / 100.0, 4),
                    "reset_time": reset_t,
                    "provider": "codex",
                }
            )
    elif usage_by_id:
        for mid, minfo in sorted(usage_by_id.items()):
            avail = bool(minfo.get("available", True))
            pct = default_rem if (avail and default_rem is not None) else (100.0 if avail else 0.0)
            models_out.append(
                {
                    "model_id": mid,
                    "display_name": mid,
                    "remaining_pct": pct,
                    "remaining_fraction": round(pct / 100.0, 4),
                    "reset_time": _unix_to_iso(minfo.get("available_at")) if minfo.get("available_at") else None,
                    "provider": "codex",
                }
            )

    groups: Dict[str, Dict[str, Any]] = {}
    if codex_group.get("window_5h") or codex_group.get("window_weekly"):
        groups["codex"] = codex_group

    status = "ok" if groups else "no_quota"
    email = payload.get("email")
    return {
        "status": status,
        "email": str(email).strip().lower() if isinstance(email, str) and "@" in email else None,
        "account_id": str(payload.get("account_id")).strip() if payload.get("account_id") else None,
        "plan_name": plan_name,
        "tier": tier,
        "source": "codex_wham_usage",
        "endpoint": CODEX_USAGE_URL,
        "fetched_at": _utc_now_iso(),
        "groups": groups,
        "models": models_out,
        "error_code": None if status == "ok" else "empty_windows",
        "error_message": None if status == "ok" else "Nenhuma janela de uso retornada pelo Codex (envie um prompt inicial se for conta nova).",
    }


def _parse_retry_after(header_val: Optional[str]) -> Optional[int]:
    if not header_val:
        return None
    try:
        return max(1, min(3600, int(float(header_val.strip()))))
    except ValueError:
        return None


def fetch_codex_quota(access_token: str, account_id: Optional[str] = None) -> Dict[str, Any]:
    """Consulta somente leitura de cota do Codex via GET /backend-api/wham/usage."""
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
        "User-Agent": CODEX_USER_AGENT,
    }
    if account_id:
        headers["ChatGPT-Account-Id"] = str(account_id)

    req = urllib.request.Request(CODEX_USAGE_URL, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        if not isinstance(body, dict):
            return {
                "status": "error",
                "error_code": "bad_payload",
                "error_message": "Resposta inesperada da API Codex.",
            }
        return parse_codex_usage(body)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return {
                "status": "needs_relogin",
                "error_code": "unauthenticated",
                "error_message": f"Sessao Codex expirada ou negada (HTTP {exc.code}). Reimporte ~/.codex/auth.json.",
            }
        if exc.code == 429:
            return {
                "status": "rate_limited",
                "error_code": "rate_limited",
                "error_message": "Limite temporario (HTTP 429) ao consultar cota Codex.",
                "retry_after_sec": _parse_retry_after(exc.headers.get("Retry-After")) or 120,
            }
        return {
            "status": "server_error" if exc.code >= 500 else "error",
            "error_code": f"http_{exc.code}",
            "error_message": f"Erro HTTP {exc.code} ao consultar cota Codex.",
        }
    except OSError as exc:
        return {
            "status": "network_error",
            "error_code": "network_error",
            "error_message": f"Sem conexao ao consultar cota Codex: {security.redact_secrets(str(exc))}",
        }
    except json.JSONDecodeError:
        return {
            "status": "error",
            "error_code": "invalid_json",
            "error_message": "Resposta JSON invalida da API Codex.",
        }


def import_local_codex_account(auth_path: Optional[Path] = None) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Importa sessao local ~/.codex/auth.json e valida leitura imediata da cota."""
    tok = read_local_codex_auth(auth_path)
    quota = fetch_codex_quota(tok["access_token"], account_id=tok.get("account_id"))
    email = tok.get("email") or quota.get("email")
    if not email:
        aid = tok.get("account_id") or quota.get("account_id") or "local"
        email = f"codex-{str(aid)[:8]}@local"
    tok["email"] = email.strip().lower()
    if quota.get("account_id") and not tok.get("account_id"):
        tok["account_id"] = quota["account_id"]
    return tok, quota
