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


def detect_local_antigravity_email() -> Optional[str]:
    """Detecta e-mail da conta Antigravity ativa localmente sem mutar sessao nem expor tokens."""
    # 1) Keyring oficial do Antigravity (id_token_email, sem chamadas de rede).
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
                    return em.strip().lower()
    except (FileNotFoundError, subprocess.SubprocessError, json.JSONDecodeError, OSError):
        pass

    # 2) Fallback: ~/.gemini/google_accounts.json (campo 'active').
    ga_path = Path.home() / ".gemini" / "google_accounts.json"
    if ga_path.exists():
        try:
            data = json.loads(ga_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                active = data.get("active")
                if isinstance(active, str) and "@" in active:
                    return active.strip().lower()
        except (OSError, json.JSONDecodeError):
            pass

    return None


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
