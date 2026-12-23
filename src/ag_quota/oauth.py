"""Fluxo OAuth 2.0 loopback local (PKCE S256), refresh e importação read-only do keyring."""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import secrets
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.oauth")

_CID_REGEX = re.compile(rb"[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com")
_SECRET_REGEX = re.compile(rb"GOCSPX-[A-Za-z0-9_-]{28}")

_cred_cache_lock = threading.Lock()
_cached_ls_candidates: Optional[Tuple[List[str], List[str]]] = None
_resolved_secret_by_cid: Dict[str, str] = {}


class OAuthError(RuntimeError):
    """Erro de autenticação OAuth (mensagem sempre sanitizada)."""

    def __init__(self, message: str, *, code: str = "oauth_error", retryable: bool = False):
        super().__init__(security.redact_secrets(message))
        self.code = code
        self.retryable = retryable


def _load_ls_candidates() -> Tuple[List[str], List[str]]:
    """Extrai candidatos públicos client_id e secrets do binário oficial Antigravity em memória."""
    global _cached_ls_candidates
    with _cred_cache_lock:
        if _cached_ls_candidates is not None:
            return _cached_ls_candidates

        cids: List[str] = []
        secs: List[str] = []
        for path in constants.ANTIGRAVITY_LS_CANDIDATES:
            if not path.exists() or not path.is_file():
                continue
            try:
                blob = path.read_bytes()
            except OSError as exc:
                logger.warning("Não foi possível ler %s: %s", path, exc)
                continue
            cids = list(dict.fromkeys(m.group(0).decode("ascii") for m in _CID_REGEX.finditer(blob)))
            secs = list(dict.fromkeys(m.group(0).decode("ascii") for m in _SECRET_REGEX.finditer(blob)))
            if cids and secs:
                logger.info(
                    "Descoberta OAuth local concluída em %s (%d client_ids, %d candidatos)",
                    path,
                    len(cids),
                    len(secs),
                )
                break

        _cached_ls_candidates = (cids, secs)
        return _cached_ls_candidates


def _load_override_credentials() -> Optional[Tuple[str, str]]:
    """Lê credenciais OAuth de env vars ou ~/.config/.../oauth.json (chmod 600)."""
    env_cid = os.environ.get("ANTIGRAVITY_OAUTH_CLIENT_ID", "").strip()
    env_sec = os.environ.get("ANTIGRAVITY_OAUTH_CLIENT_SECRET", "").strip()
    if env_cid and env_sec:
        return env_cid, env_sec

    ov_path = constants.oauth_override_file()
    data = security.read_json_safe(ov_path)
    if isinstance(data, dict):
        cid = str(data.get("client_id", "")).strip()
        sec = str(data.get("client_secret", "")).strip()
        if cid and sec:
            return cid, sec
    return None


def _probe_client_secret_for_cid(client_id: str, candidates: List[str]) -> Optional[str]:
    """Descobre qual candidato casa com client_id usando grant inválido benigno (sem expor segredos)."""
    for sec in candidates:
        form = urllib.parse.urlencode(
            {
                "client_id": client_id,
                "client_secret": sec,
                "grant_type": "refresh_token",
                "refresh_token": "probe_invalid_token_check",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            constants.OAUTH_TOKEN_URL,
            data=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=8)
            return sec
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            try:
                err_code = str(json.loads(raw).get("error", ""))
            except json.JSONDecodeError:
                err_code = ""
            # invalid_grant / unauthorized_client indicam que o par client_id e secret foi aceito.
            if err_code in ("invalid_grant", "unauthorized_client"):
                return sec
        except OSError:
            continue
    return None


def resolve_oauth_client(preferred_client_id: Optional[str] = None) -> Tuple[str, str]:
    """Resolve (client_id, client_secret) sem jamais manter segredos no repositório."""
    override = _load_override_credentials()
    if override and (not preferred_client_id or override[0] == preferred_client_id):
        return override

    target_cid = preferred_client_id or constants.DEFAULT_OAUTH_CLIENT_ID
    with _cred_cache_lock:
        if target_cid in _resolved_secret_by_cid:
            return target_cid, _resolved_secret_by_cid[target_cid]

    cids, secs = _load_ls_candidates()
    if not secs:
        raise OAuthError(
            "Credencial OAuth do Antigravity não encontrada. Configure oauth.json ou instale /opt/Antigravity.",
            code="missing_oauth_client",
        )

    # Prioriza secret em cache no override se client_id bater.
    if override and override[0] == target_cid:
        return override

    # Testa o segredo que pertence ao client_id desejado.
    matched = _probe_client_secret_for_cid(target_cid, secs)
    if matched:
        with _cred_cache_lock:
            _resolved_secret_by_cid[target_cid] = matched
        return target_cid, matched

    # Se target_cid não foi encontrado, tenta descobrir o default se diferente.
    if preferred_client_id and preferred_client_id != constants.DEFAULT_OAUTH_CLIENT_ID and constants.DEFAULT_OAUTH_CLIENT_ID in cids:
        matched = _probe_client_secret_for_cid(constants.DEFAULT_OAUTH_CLIENT_ID, secs)
        if matched:
            with _cred_cache_lock:
                _resolved_secret_by_cid[constants.DEFAULT_OAUTH_CLIENT_ID] = matched
            return constants.DEFAULT_OAUTH_CLIENT_ID, matched

    raise OAuthError(
        "Não foi possível validar o cliente OAuth local contra a instalação do Antigravity.",
        code="invalid_oauth_client",
    )


def build_pkce_pair() -> Tuple[str, str]:
    """Gera (code_verifier, code_challenge S256) conforme RFC 7636."""
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _post_token(form: Dict[str, str]) -> Dict[str, Any]:
    encoded = urllib.parse.urlencode(form).encode("utf-8")
    req = urllib.request.Request(
        constants.OAUTH_TOKEN_URL,
        data=encoded,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        err_code = "token_http_error"
        err_desc = f"HTTP {exc.code}"
        try:
            j = json.loads(body)
            raw_err = j.get("error")
            if isinstance(raw_err, str):
                err_code = raw_err
            err_desc = str(j.get("error_description") or err_code)
        except json.JSONDecodeError:
            pass
        retryable = exc.code >= 500 or exc.code == 429
        if err_code in ("invalid_grant", "unauthorized_client", "invalid_token"):
            raise OAuthError(
                "Sessão expirada ou revogada: faça login novamente nesta conta.",
                code=err_code,
                retryable=False,
            ) from exc
        raise OAuthError(
            f"Falha OAuth ({err_code}): {err_desc}",
            code=err_code,
            retryable=retryable,
        ) from exc
    except OSError as exc:
        raise OAuthError(
            f"Falha de rede ao renovar token: {exc}",
            code="network_error",
            retryable=True,
        ) from exc


def fetch_userinfo_email(access_token: str) -> Optional[str]:
    req = urllib.request.Request(
        constants.OAUTH_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            email = data.get("email")
            return str(email).strip().lower() if email else None
    except Exception as exc:
        logger.warning("Não foi possível obter e-mail via userinfo: %s", security.redact_secrets(str(exc)))
        return None


def refresh_access_token(
    refresh_token: str,
    oauth_client_id: Optional[str] = None,
    *,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """Renova access_token usando refresh_token local, com backoff em falhas transitórias."""
    if not refresh_token:
        raise OAuthError(
            "Conta sem refresh_token: faça login novamente.",
            code="missing_refresh_token",
            retryable=False,
        )
    client_id, client_secret = resolve_oauth_client(oauth_client_id)
    last_err: Optional[OAuthError] = None
    for attempt in range(max_retries + 1):
        try:
            data = _post_token(
                {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                }
            )
            expires_in = int(data.get("expires_in", 3600))
            return {
                "access_token": data["access_token"],
                "refresh_token": data.get("refresh_token") or refresh_token,
                "expires_at": time.time() + max(60, expires_in - 60),
                "oauth_client_id": client_id,
            }
        except OAuthError as exc:
            last_err = exc
            if not exc.retryable or attempt >= max_retries:
                raise
            time.sleep(0.8 * (2**attempt))
    assert last_err is not None
    raise last_err


def exchange_code_for_tokens(
    code: str,
    redirect_uri: str,
    code_verifier: str,
    client_id: Optional[str] = None,
    login_hint: Optional[str] = None,
) -> Dict[str, Any]:
    cid, csec = resolve_oauth_client(client_id)
    data = _post_token(
        {
            "code": code,
            "client_id": cid,
            "client_secret": csec,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
            "code_verifier": code_verifier,
        }
    )
    expires_in = int(data.get("expires_in", 3600))
    return {
        "access_token": data["access_token"],
        "refresh_token": data.get("refresh_token", ""),
        "expires_at": time.time() + max(60, expires_in - 60),
        "oauth_client_id": cid,
    }


def _render_callback_html(title: str, message: str, ok: bool) -> bytes:
    accent = "#10b981" if ok else "#f43f5e"
    safe_title = html.escape(title)
    safe_msg = html.escape(message)
    doc = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>{safe_title}</title>
  <style>
    body {{
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: #0b1120; color: #e2e8f0; font-family: system-ui, -apple-system, sans-serif;
    }}
    .card {{
      max-width: 440px; padding: 32px; border-radius: 16px;
      background: #0f172a; border: 1px solid {accent}66; text-align: center;
      box-shadow: 0 24px 48px rgba(0,0,0,.45);
    }}
    h1 {{ margin: 0 0 12px; font-size: 22px; color: {accent}; }}
    p {{ margin: 0; line-height: 1.5; color: #cbd5e1; }}
  </style>
</head>
<body>
  <div class="card">
    <h1>{safe_title}</h1>
    <p>{safe_msg}</p>
  </div>
</body>
</html>"""
    return doc.encode("utf-8")


def start_oauth_flow(
    cancel_event: Optional[threading.Event] = None,
    on_status: Optional[Callable[[str], None]] = None,
    open_browser: bool = True,
    timeout_sec: int = constants.OAUTH_TIMEOUT_SEC,
    client_id: Optional[str] = None,
    login_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Executa fluxo OAuth 2.0 completo em servidor loopback 127.0.0.1."""
    cid, _ = resolve_oauth_client(client_id)
    state = secrets.token_urlsafe(24)
    verifier, challenge = build_pkce_pair()
    result_holder: Dict[str, Any] = {}
    done_event = threading.Event()

    class CallbackHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Nunca registrar query strings contendo code ou state.
            return

        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            qs = urllib.parse.parse_qs(parsed.query)
            err = (qs.get("error") or [""])[0]
            ret_state = (qs.get("state") or [""])[0]
            code = (qs.get("code") or [""])[0]

            if err:
                body = _render_callback_html(
                    "Login cancelado",
                    f"O Google retornou erro: {err}. Pode fechar esta aba.",
                    ok=False,
                )
                self.send_response(400)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                result_holder["error"] = OAuthError(f"Login cancelado ({err}).", code=err)
                done_event.set()
                return

            if not code or not secrets.compare_digest(ret_state, state):
                body = _render_callback_html(
                    "Requisição inválida",
                    "Código ausente ou falha na verificação de segurança (state). Tente novamente pelo app.",
                    ok=False,
                )
                self.send_response(400)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                result_holder["error"] = OAuthError("Callback OAuth inválido (state).", code="invalid_state")
                done_event.set()
                return

            try:
                tok = exchange_code_for_tokens(code, redirect_uri, verifier, client_id=cid)
                email = fetch_userinfo_email(tok["access_token"])
                if not email:
                    raise OAuthError("Não foi possível identificar o e-mail da conta Google.", code="missing_email")
                tok["email"] = email
                tok["source"] = "oauth"
                result_holder["result"] = tok
                body = _render_callback_html(
                    "Conta conectada!",
                    f"A conta {email} foi adicionada ao Antigravity Quota Monitor. Pode fechar esta aba.",
                    ok=True,
                )
                self.send_response(200)
            except OAuthError as exc:
                result_holder["error"] = exc
                body = _render_callback_html(
                    "Falha ao concluir login",
                    str(exc),
                    ok=False,
                )
                self.send_response(500)

            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            done_event.set()

    server = HTTPServer(("127.0.0.1", 0), CallbackHandler)
    server.timeout = 0.4
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}/callback"

    auth_params_dict = {
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(constants.OAUTH_SCOPES),
        "access_type": "offline",
        "prompt": "consent select_account",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    if login_hint:
        auth_params_dict["login_hint"] = login_hint
    auth_params = urllib.parse.urlencode(auth_params_dict)
    auth_url = f"{constants.OAUTH_AUTH_URL}?{auth_params}"

    if on_status:
        on_status("Aguardando login no navegador...")
    logger.info("Fluxo OAuth iniciado em loopback porta %d", port)

    if open_browser:
        try:
            webbrowser.open(auth_url, new=1)
        except Exception as exc:
            logger.warning("Não foi possível abrir o navegador automaticamente: %s", exc)
            if on_status:
                on_status("Abra o navegador para concluir o login Google.")

    deadline = time.time() + timeout_sec
    try:
        while not done_event.is_set():
            if cancel_event and cancel_event.is_set():
                raise OAuthError("Login cancelado pelo usuário.", code="cancelled")
            if time.time() >= deadline:
                raise OAuthError("Tempo limite de login excedido. Tente novamente.", code="timeout")
            server.handle_request()
    finally:
        server.server_close()

    if "error" in result_holder:
        raise result_holder["error"]
    if "result" not in result_holder:
        raise OAuthError("Fluxo OAuth encerrado sem resposta.", code="cancelled")
    return result_holder["result"]


def import_local_keyring_account() -> Dict[str, Any]:
    """Importa a conta já logada no Antigravity (OS Keyring) em modo 100% somente leitura."""
    try:
        raw = subprocess.check_output(
            ["secret-tool", "lookup", "service", "gemini", "username", "antigravity-unified"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=5,
        ).strip()
    except FileNotFoundError as exc:
        raise OAuthError("Utilitário 'secret-tool' não encontrado nesta máquina.", code="no_secret_tool") from exc
    except subprocess.CalledProcessError as exc:
        raise OAuthError("Nenhuma sessão local do Antigravity encontrada no keyring.", code="no_local_session") from exc

    if not raw:
        raise OAuthError("Sessão local do Antigravity vazia no keyring.", code="no_local_session")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise OAuthError("Formato inesperado na sessão local do keyring.", code="invalid_local_session") from exc

    tok_obj = data.get("token") if isinstance(data, dict) else None
    if not isinstance(tok_obj, dict):
        tok_obj = data if isinstance(data, dict) else {}

    access_token = str(tok_obj.get("access_token") or "")
    refresh_token = str(tok_obj.get("refresh_token") or "")
    email = str(data.get("id_token_email") or "").strip().lower() if isinstance(data, dict) else ""

    if not access_token and not refresh_token:
        raise OAuthError("Sessão local sem credenciais válidas.", code="invalid_local_session")

    # Descobre qual par local emitiu o refresh_token sem modificar o keyring.
    matched_cid: Optional[str] = None
    refreshed: Optional[Dict[str, Any]] = None
    if refresh_token:
        cids, secs = _load_ls_candidates()
        for cid in cids:
            for sec in secs:
                try:
                    encoded = urllib.parse.urlencode(
                        {
                            "client_id": cid,
                            "client_secret": sec,
                            "refresh_token": refresh_token,
                            "grant_type": "refresh_token",
                        }
                    ).encode("utf-8")
                    req = urllib.request.Request(
                        constants.OAUTH_TOKEN_URL,
                        data=encoded,
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        j = json.loads(resp.read().decode("utf-8"))
                    expires_in = int(j.get("expires_in", 3600))
                    matched_cid = cid
                    with _cred_cache_lock:
                        _resolved_secret_by_cid[cid] = sec
                    refreshed = {
                        "access_token": j["access_token"],
                        "refresh_token": j.get("refresh_token") or refresh_token,
                        "expires_at": time.time() + max(60, expires_in - 60),
                        "oauth_client_id": cid,
                    }
                    break
                except urllib.error.HTTPError:
                    continue
                except OSError:
                    continue
            if refreshed:
                break

    if refreshed:
        access_token = refreshed["access_token"]
        refresh_token = refreshed["refresh_token"]
        expires_at: Optional[float] = refreshed["expires_at"]
    else:
        from .store import parse_iso_timestamp

        expires_at = parse_iso_timestamp(tok_obj.get("expiry"))
        if not expires_at or expires_at <= time.time():
            raise OAuthError(
                "Sessão local expirada e não pôde ser renovada automaticamente. Use '+ Adicionar conta'.",
                code="local_session_expired",
            )

    if not email:
        email = fetch_userinfo_email(access_token) or ""
    if not email:
        raise OAuthError("Não foi possível obter o e-mail da conta local.", code="missing_email")

    logger.info("Conta local importada em modo somente leitura: %s", security.mask_email(email))
    return {
        "email": email,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_at": expires_at,
        "oauth_client_id": matched_cid or constants.DEFAULT_OAUTH_CLIENT_ID,
        "source": "local_keyring",
    }
