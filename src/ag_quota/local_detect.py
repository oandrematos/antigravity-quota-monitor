"""Deteccao somente leitura das contas ativas no computador local (Antigravity + Codex)."""

from __future__ import annotations

import json
import subprocess
import threading
import time
from pathlib import Path
from typing import Dict, Optional

from . import codex

_cache_lock = threading.Lock()
_cached_result: Dict[str, Optional[str]] = {"antigravity": None, "codex": None}
_cached_at: float = 0.0
_CACHE_TTL_SEC = 20.0


def _read_email_from_json_file(path: Path, keys: tuple[str, ...]) -> Optional[tuple[float, str]]:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        for key in keys:
            em = data.get(key)
            if isinstance(em, str) and "@" in em:
                return (path.stat().st_mtime, em.strip().lower())
    except (OSError, json.JSONDecodeError):
        pass
    return None


def detect_local_antigravity_email(gemini_dir: Optional[Path] = None) -> Optional[str]:
    """Detecta e-mail da conta Antigravity ativa localmente sem mutar sessao nem expor tokens.

    Compara a data de modificacao entre as fontes oficiais (Jetski standalone, keyring
    antigravity-unified e google_accounts.json) para evitar ficar preso em credencial antiga.
    """
    gdir = gemini_dir or (Path.home() / ".gemini")
    candidates: list[tuple[float, int, str]] = []

    # 1) Arquivo unificado do Antigravity/Jetski (mais recente em sessoes atuais).
    jetski_hit = _read_email_from_json_file(
        gdir / "jetski-standalone-oauth-token-unified",
        ("id_token_email", "email"),
    )
    if jetski_hit is not None:
        ts, em = jetski_hit
        session_marker = gdir / "jetski-standalone-oauth-token-unified-session"
        if session_marker.exists():
            try:
                ts = max(ts, session_marker.stat().st_mtime)
            except OSError:
                pass
        candidates.append((ts, 3, em))

    # 2) Keyring oficial do Antigravity (id_token_email, sem chamadas de rede).
    if gemini_dir is None:
        try:
            raw = subprocess.check_output(
                ["secret-tool", "lookup", "service", "gemini", "username", "antigravity-unified"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=3,
            ).strip()
            if raw:
                data = json.loads(raw)
                if isinstance(data, dict):
                    em = data.get("id_token_email")
                    if isinstance(em, str) and "@" in em:
                        marker = gdir / "antigravity-unified-session"
                        ts = 0.0
                        if marker.exists():
                            try:
                                ts = marker.stat().st_mtime
                            except OSError:
                                pass
                        candidates.append((ts, 2, em.strip().lower()))
        except (FileNotFoundError, subprocess.SubprocessError, json.JSONDecodeError, OSError):
            pass

    # 3) Fallback: ~/.gemini/google_accounts.json (campo 'active').
    ga_hit = _read_email_from_json_file(gdir / "google_accounts.json", ("active",))
    if ga_hit is not None:
        candidates.append((ga_hit[0], 1, ga_hit[1]))

    if not candidates:
        return None
    # Escolhe a fonte mais recente (empate desempata pela prioridade: jetski > keyring > fallback).
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return candidates[0][2]


def detect_local_codex_email(auth_path: Optional[Path] = None) -> Optional[str]:
    """Detecta e-mail da conta Codex ativa localmente a partir do JWT em ~/.codex/auth.json."""
    try:
        info = codex.read_local_codex_auth(auth_path)
        return info.get("email")
    except codex.CodexError:
        return None


def detect_local_active_accounts(*, force: bool = False) -> Dict[str, Optional[str]]:
    """Retorna {'antigravity': email|None, 'codex': email|None} com cache TTL curto."""
    global _cached_result, _cached_at
    now = time.time()
    with _cache_lock:
        if not force and (now - _cached_at) < _CACHE_TTL_SEC:
            return dict(_cached_result)

    res: Dict[str, Optional[str]] = {
        "antigravity": detect_local_antigravity_email(),
        "codex": detect_local_codex_email(),
    }
    with _cache_lock:
        _cached_result = dict(res)
        _cached_at = time.time()
    return res
