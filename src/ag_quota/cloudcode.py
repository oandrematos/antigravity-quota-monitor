"""Cliente Cloud Code estritamente somente leitura e parser de cotas."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.cloudcode")


class CloudCodeError(RuntimeError):
    """Erro classificado da API Cloud Code."""

    def __init__(
        self,
        message: str,
        *,
        status_kind: str = "error",
        code: str = "api_error",
        http_status: Optional[int] = None,
        retry_after_sec: Optional[int] = None,
    ):
        super().__init__(security.redact_secrets(message))
        self.status_kind = status_kind
        self.code = code
        self.http_status = http_status
        self.retry_after_sec = retry_after_sec


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_retry_after(header_val: Optional[str]) -> Optional[int]:
    if not header_val:
        return None
    try:
        secs = int(header_val.strip())
        return max(1, min(secs, 3600))
    except ValueError:
        return None


def _extract_project_id(value: Any) -> Optional[str]:
    if isinstance(value, str) and value.strip():
        return value.strip()
    if isinstance(value, dict):
        pid = value.get("id")
        if isinstance(pid, str) and pid.strip():
            return pid.strip()
    return None


def _extract_plan_and_tier(load_resp: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    project_id = _extract_project_id(load_resp.get("cloudaicompanionProject"))
    tier_id: Optional[str] = None
    plan_name: Optional[str] = None

    paid = load_resp.get("paidTier")
    current = load_resp.get("currentTier")
    if isinstance(paid, dict) and paid.get("id"):
        tier_id = str(paid["id"])
        plan_name = str(paid.get("name") or "") or None
    elif isinstance(current, dict) and current.get("id"):
        tier_id = str(current["id"])
        plan_name = str(current.get("name") or "") or None
    else:
        allowed = load_resp.get("allowedTiers")
        if isinstance(allowed, list) and allowed:
            default_tier = next((t for t in allowed if isinstance(t, dict) and t.get("isDefault")), allowed[0])
            if isinstance(default_tier, dict):
                tier_id = str(default_tier.get("id") or "") or None
                plan_name = str(default_tier.get("name") or "") or None

    if not plan_name and tier_id:
        tl = tier_id.lower()
        if "ultra" in tl:
            plan_name = "Ultra"
        elif "pro" in tl:
            plan_name = "Pro"
        elif "free" in tl:
            plan_name = "Free"
        elif "standard" in tl:
            plan_name = "Standard"
        else:
            plan_name = tier_id

    return project_id, tier_id, plan_name


def _pct_from_fraction(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        frac = float(val)
    except (TypeError, ValueError):
        return None
    frac = max(0.0, min(1.0, frac))
    return round(frac * 100.0, 1)


def parse_quota_summary(payload: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Converte resposta de retrieveUserQuotaSummary nos grupos Gemini e Claude/GPT."""
    groups_out: Dict[str, Dict[str, Any]] = {}
    raw_groups = payload.get("groups")
    if not isinstance(raw_groups, list):
        return groups_out

    for grp in raw_groups:
        if not isinstance(grp, dict):
            continue
        disp = str(grp.get("displayName") or "")
        buckets = grp.get("buckets")
        if not isinstance(buckets, list):
            continue
        for bkt in buckets:
            if not isinstance(bkt, dict):
                continue
            bid = str(bkt.get("bucketId") or "").strip()
            rem_frac = bkt.get("remainingFraction")
            if rem_frac is None:
                continue
            rem_pct = _pct_from_fraction(rem_frac)
            if rem_pct is None:
                continue
            reset_time = bkt.get("resetTime")
            reset_str = str(reset_time).strip() if isinstance(reset_time, str) and reset_time.strip() else None

            if bid in constants.KNOWN_BUCKET_LABELS:
                gkey, wtype, label = constants.KNOWN_BUCKET_LABELS[bid]
            else:
                low_bid = bid.lower()
                low_disp = disp.lower()
                if "3p" in low_bid or "claude" in low_disp or "gpt" in low_disp:
                    gkey = "claude_gpt"
                else:
                    gkey = "gemini"
                win_raw = str(bkt.get("window") or "").lower()
                wtype = "weekly" if ("week" in win_raw or "week" in low_bid) else "5h"
                label = str(bkt.get("displayName") or bid)

            entry = groups_out.setdefault(
                gkey,
                {
                    "display_name": disp or ("Claude and GPT models" if gkey == "claude_gpt" else "Gemini Models"),
                },
            )
            slot_key = "argon_weekly" if bid == "gemini-argon-wtu-weekly" else f"window_{wtype}"
            entry[slot_key] = {
                "bucket_id": bid,
                "label": label,
                "window": wtype,
                "remaining_fraction": round(max(0.0, min(1.0, float(rem_frac))), 4),
                "remaining_pct": rem_pct,
                "reset_time": reset_str,
            }
    return groups_out


def _should_show_model(model_id: str, model_info: Dict[str, Any], hidden_ids: set[str]) -> bool:
    if model_id in hidden_ids:
        return False
    if model_info.get("isInternal"):
        return False
    if model_id.startswith(constants.IGNORED_MODEL_PREFIXES):
        return False
    low = model_id.lower()
    if any(sub in low for sub in constants.IGNORED_MODEL_SUBSTRINGS):
        return False
    display = str(model_info.get("displayName") or model_info.get("label") or "").strip()
    if not display:
        return False
    quota = model_info.get("quotaInfo")
    if not isinstance(quota, dict) or quota.get("remainingFraction") is None:
        return False
    return True


def parse_available_models(payload: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Extrai lista resumida de modelos e grupos derivados (fallback quando summary não existe)."""
    raw_models = payload.get("models")
    if not isinstance(raw_models, dict):
        return [], {}

    hidden_ids: set[str] = set()
    for list_key in ("tabModelIds", "imageGenerationModelIds", "audioTranscriptionModelIds"):
        vals = payload.get(list_key)
        if isinstance(vals, list):
            hidden_ids.update(str(x) for x in vals)

    # Sinais positivos impedem ocultação acidental.
    positive_ids: set[str] = set()
    if payload.get("defaultAgentModelId"):
        positive_ids.add(str(payload["defaultAgentModelId"]))
    tiered = payload.get("tieredModelIds")
    if isinstance(tiered, dict):
        for arr in tiered.values():
            if isinstance(arr, list):
                positive_ids.update(str(x) for x in arr)
    hidden_ids -= positive_ids

    models_out: List[Dict[str, Any]] = []
    gem_candidates: List[Dict[str, Any]] = []
    c3p_candidates: List[Dict[str, Any]] = []

    # Lista oficial do plano: seletor de agente (agentModelSorts) + modelos utilitarios.
    # Ids legados (ex.: gemini-2.5-flash*) e aliases internos (*-tiered-*) ficam de fora.
    official_ids: List[str] = []
    for sort in payload.get("agentModelSorts") or []:
        if not isinstance(sort, dict):
            continue
        for grp in sort.get("groups") or []:
            if isinstance(grp, dict):
                for mid in grp.get("modelIds") or []:
                    if str(mid) not in official_ids:
                        official_ids.append(str(mid))
    for util_key in ("commandModelIds", "mqueryModelIds", "webSearchModelIds", "commitMessageModelIds"):
        vals = payload.get(util_key)
        if isinstance(vals, list):
            for mid in vals:
                if str(mid) not in official_ids:
                    official_ids.append(str(mid))
    official_set = set(official_ids) if official_ids else None
    seen_display: set[str] = set()

    for model_id, info in raw_models.items():
        if not isinstance(info, dict):
            continue
        if official_set is not None and model_id not in official_set:
            continue
        if "-tiered" in model_id:
            continue
        if not _should_show_model(model_id, info, hidden_ids):
            continue
        disp_key = str(info.get("displayName") or info.get("label") or model_id).strip().lower()
        if disp_key in seen_display:
            continue
        seen_display.add(disp_key)
        quota = info.get("quotaInfo") or {}
        rem_pct = _pct_from_fraction(quota.get("remainingFraction"))
        if rem_pct is None:
            continue
        reset_time = quota.get("resetTime")
        reset_str = str(reset_time).strip() if isinstance(reset_time, str) and reset_time.strip() else None
        display = str(info.get("displayName") or info.get("label") or model_id)
        item = {
            "model_id": model_id,
            "display_name": display,
            "remaining_pct": rem_pct,
            "remaining_fraction": round(max(0.0, min(1.0, float(quota["remainingFraction"]))), 4),
            "reset_time": reset_str,
            "provider": str(info.get("modelProvider") or ""),
        }
        models_out.append(item)
        low_id = model_id.lower()
        low_prov = item["provider"].lower()
        if "claude" in low_id or "gpt" in low_id or "anthropic" in low_prov or "openai" in low_prov:
            c3p_candidates.append(item)
        elif "gemini" in low_id or "google" in low_prov:
            gem_candidates.append(item)

    if official_ids:
        order = {mid: i for i, mid in enumerate(official_ids)}
        models_out.sort(key=lambda m: order.get(m["model_id"], 9999))
    else:
        models_out.sort(key=lambda m: m["display_name"].lower())

    fallback_groups: Dict[str, Dict[str, Any]] = {}
    for gkey, disp, cands in (
        ("gemini", "Gemini Models (fallback por modelo)", gem_candidates),
        ("claude_gpt", "Claude and GPT models (fallback por modelo)", c3p_candidates),
    ):
        if not cands:
            continue
        # Pior caso conservador entre modelos do grupo (evita mascarar cota esgotada).
        worst = min(cands, key=lambda m: m["remaining_pct"])
        fallback_groups[gkey] = {
            "display_name": disp,
            "window_5h": {
                "bucket_id": f"{gkey}-model-fallback",
                "label": f"{'Gemini' if gkey == 'gemini' else 'Claude / GPT'} (modelo)",
                "window": "model",
                "remaining_fraction": worst["remaining_fraction"],
                "remaining_pct": worst["remaining_pct"],
                "reset_time": worst["reset_time"],
            },
        }

    return models_out, fallback_groups


def _post_json(
    base_url: str,
    path: str,
    access_token: str,
    payload: Dict[str, Any],
    user_agent: str,
) -> Dict[str, Any]:
    url = f"{base_url}{path}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "User-Agent": user_agent,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        retry_after = _parse_retry_after(exc.headers.get("Retry-After")) if exc.headers else None
        msg = f"HTTP {exc.code}"
        try:
            err_obj = json.loads(body).get("error", {})
            if isinstance(err_obj, dict) and err_obj.get("message"):
                msg = str(err_obj["message"])
        except json.JSONDecodeError:
            pass
        low = msg.lower()
        if exc.code == 401:
            raise CloudCodeError(
                "Sessão expirada: faça login novamente nesta conta.",
                status_kind="needs_relogin",
                code="unauthenticated",
                http_status=401,
            ) from exc
        if exc.code == 403:
            if "valid license" in low or "permission" in low or "not eligible" in low:
                raise CloudCodeError(
                    "Sem licença/cota ativa para este endpoint Antigravity.",
                    status_kind="no_quota",
                    code="forbidden_license",
                    http_status=403,
                ) from exc
            raise CloudCodeError(
                "Acesso negado: verifique a conta ou refaça o login.",
                status_kind="needs_relogin",
                code="forbidden",
                http_status=403,
            ) from exc
        if exc.code == 429:
            raise CloudCodeError(
                "Limite temporário de requisições (429): aguardando próxima coleta.",
                status_kind="rate_limited",
                code="rate_limited",
                http_status=429,
                retry_after_sec=retry_after,
            ) from exc
        if exc.code == 400 and "location is not supported" in low:
            raise CloudCodeError(
                "Região não suportada pela API do Antigravity.",
                status_kind="location_unsupported",
                code="location_unsupported",
                http_status=400,
            ) from exc
        if exc.code >= 500:
            raise CloudCodeError(
                f"Serviço indisponível (HTTP {exc.code}).",
                status_kind="server_error",
                code=f"http_{exc.code}",
                http_status=exc.code,
            ) from exc
        raise CloudCodeError(
            f"Erro na API ({exc.code}): {msg}",
            status_kind="error",
            code=f"http_{exc.code}",
            http_status=exc.code,
        ) from exc
    except OSError as exc:
        raise CloudCodeError(
            f"Falha de rede ao consultar Cloud Code: {exc}",
            status_kind="network_error",
            code="network_error",
        ) from exc


def _call_with_host_fallback(
    path: str,
    access_token: str,
    payload: Dict[str, Any],
    user_agent: str,
) -> Tuple[Dict[str, Any], str]:
    last_exc: Optional[CloudCodeError] = None
    for base_url in constants.CLOUDCODE_BASE_URLS:
        try:
            data = _post_json(base_url, path, access_token, payload, user_agent)
            return data, base_url
        except CloudCodeError as exc:
            last_exc = exc
            # Não faz sentido tentar host alternativo em 401/403 licença/location.
            if exc.http_status in (401, 403, 400):
                raise
            # 429 em prod vs daily: pode tentar próximo host.
            continue
    assert last_exc is not None
    raise last_exc


def fetch_account_quota(
    access_token: str,
    *,
    project_id: Optional[str] = None,
    user_agent: str = constants.DEFAULT_USER_AGENT,
) -> Dict[str, Any]:
    """Consulta somente leitura de tier/plano, summary 5h/semanal e modelos."""
    resolved_project = project_id
    tier_id: Optional[str] = None
    plan_name: Optional[str] = None
    endpoint_used: Optional[str] = None

    # Consulta loadCodeAssist para plano, tier e projectId.
    try:
        lca, endpoint_used = _call_with_host_fallback(
            constants.PATH_LOAD_CODE_ASSIST,
            access_token,
            {"metadata": constants.CLOUDCODE_METADATA},
            user_agent,
        )
        p_id, t_id, p_name = _extract_plan_and_tier(lca)
        resolved_project = p_id or resolved_project
        tier_id = t_id
        plan_name = p_name
    except CloudCodeError as exc:
        if exc.status_kind in ("needs_relogin", "network_error", "location_unsupported"):
            return {
                "status": exc.status_kind,
                "error_code": exc.code,
                "error_message": str(exc),
                "retry_after_sec": exc.retry_after_sec,
            }
        # Segue para tentar summary mesmo se loadCodeAssist retornar 403/429.

    # retrieveUserQuotaSummary traz as janelas 5h e semanal.
    summary_groups: Optional[Dict[str, Dict[str, Any]]] = None
    summary_err: Optional[CloudCodeError] = None
    summary_payload: Dict[str, Any] = {}
    if resolved_project:
        summary_payload["project"] = resolved_project
    try:
        raw_sum, ep = _call_with_host_fallback(
            constants.PATH_QUOTA_SUMMARY,
            access_token,
            summary_payload,
            user_agent,
        )
        endpoint_used = ep
        if isinstance(raw_sum, dict) and "groups" in raw_sum:
            summary_groups = parse_quota_summary(raw_sum)
        else:
            summary_groups = {}
    except CloudCodeError as exc:
        summary_err = exc
        if exc.status_kind in ("needs_relogin", "network_error", "location_unsupported"):
            return {
                "status": exc.status_kind,
                "error_code": exc.code,
                "error_message": str(exc),
                "project_id": resolved_project,
                "tier": tier_id,
                "plan_name": plan_name,
                "retry_after_sec": exc.retry_after_sec,
            }

    # fetchAvailableModels serve como detalhe por modelo e fallback.
    models_out: List[Dict[str, Any]] = []
    fallback_groups: Dict[str, Dict[str, Any]] = {}
    models_err: Optional[CloudCodeError] = None
    models_payload: Dict[str, Any] = {"project": resolved_project} if resolved_project else {}
    try:
        raw_models, ep_m = _call_with_host_fallback(
            constants.PATH_AVAILABLE_MODELS,
            access_token,
            models_payload,
            user_agent,
        )
        endpoint_used = endpoint_used or ep_m
        models_out, fallback_groups = parse_available_models(raw_models)
    except CloudCodeError as exc:
        models_err = exc

    now_iso = _utc_now_iso()

    # Summary válido com grupos tem precedência.
    if summary_groups is not None:
        if not summary_groups:
            return {
                "status": "no_quota",
                "error_code": "empty_groups",
                "error_message": "Conta sem janelas de cota ativas no Antigravity.",
                "fetched_at": now_iso,
                "endpoint": endpoint_used,
                "source": "retrieveUserQuotaSummary",
                "project_id": resolved_project,
                "tier": tier_id,
                "plan_name": plan_name,
                "groups": {},
                "models": models_out,
            }
        return {
            "status": "ok",
            "error_code": None,
            "error_message": None,
            "fetched_at": now_iso,
            "endpoint": endpoint_used,
            "source": "retrieveUserQuotaSummary",
            "project_id": resolved_project,
            "tier": tier_id,
            "plan_name": plan_name,
            "groups": summary_groups,
            "models": models_out,
        }

    # Summary falhou (ex.: 403 licença enterprise ou 404), mas fetchAvailableModels respondeu.
    if fallback_groups:
        warn_msg = None
        if summary_err and summary_err.code == "forbidden_license":
            warn_msg = "Resumo 5h/semanal indisponível para este tipo de sessão (exibindo cotas por modelo)."
        return {
            "status": "ok",
            "error_code": "summary_unavailable" if summary_err else None,
            "error_message": warn_msg,
            "fetched_at": now_iso,
            "endpoint": endpoint_used,
            "source": "fetchAvailableModels",
            "project_id": resolved_project,
            "tier": tier_id,
            "plan_name": plan_name,
            "groups": fallback_groups,
            "models": models_out,
        }

    # Nenhum dos dois trouxe dados úteis.
    final_err = summary_err or models_err or CloudCodeError("Resposta vazia da API.", status_kind="no_quota", code="empty_response")
    return {
        "status": final_err.status_kind,
        "error_code": final_err.code,
        "error_message": str(final_err),
        "project_id": resolved_project,
        "tier": tier_id,
        "plan_name": plan_name,
        "retry_after_sec": final_err.retry_after_sec,
    }
