"""Constantes, caminhos XDG e endpoints somente leitura do Cloud Code."""

from __future__ import annotations

import os
from pathlib import Path

APP_ID = "antigravity-quota-monitor"
APP_NAME = "Antigravity Quota Monitor"
APP_VERSION = "1.4.2"
SCHEMA_VERSION = 1
GITHUB_REPO = "oandrematos/antigravity-quota-monitor"

CHART_STYLES = (
    ("circular", "Circular", "Aneis compactos (padrao no popup)"),
    ("horizontal", "Horizontal", "Barras enxutas sem linha extra de reset"),
    ("vertical", "Vertical", "Colunas estilo equalizador lado a lado"),
    ("gauge", "Semi-anel", "Arco de 180 graus compacto"),
    ("segmented", "Segmentado", "10 blocos em degraus (popup e janela)"),
    ("table", "Tabela densa", "Micro-barras de 4px (11+ contas no popup)"),
)
VALID_CHART_STYLES = tuple(k for k, _, _ in CHART_STYLES)

# Endpoints oficiais somente leitura (ordem de prioridade validada em campo).
CLOUDCODE_BASE_URLS = (
    "https://daily-cloudcode-pa.googleapis.com",
    "https://cloudcode-pa.googleapis.com",
)
PATH_QUOTA_SUMMARY = "/v1internal:retrieveUserQuotaSummary"
PATH_AVAILABLE_MODELS = "/v1internal:fetchAvailableModels"
PATH_LOAD_CODE_ASSIST = "/v1internal:loadCodeAssist"

# Endpoints OAuth 2.0 do Google (fluxo de aplicativo desktop instalado).
OAUTH_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
OAUTH_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
OAUTH_SCOPES = (
    "https://www.googleapis.com/auth/cloud-platform",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
)

# Client ID público do aplicativo desktop Antigravity (não é segredo).
DEFAULT_OAUTH_CLIENT_ID = (
    "1071006060591-tmhssin2h21lcre235vtolojh4g403ep.apps.googleusercontent.com"
)

# Binários locais oficiais onde o cliente OAuth desktop pode ser descoberto em runtime.
ANTIGRAVITY_LS_CANDIDATES = (
    Path("/opt/Antigravity/resources/bin/language_server"),
    Path("/opt/antigravity/resources/bin/language_server"),
    Path("/usr/share/antigravity/resources/bin/language_server"),
)

# User-Agent versionado exigido pelo Cloud Code para não omitir buckets gemini-*.
DEFAULT_USER_AGENT = "antigravity/acp/1.3.0"

CLOUDCODE_METADATA = {
    "ideType": "ANTIGRAVITY",
    "platform": "LINUX_AMD64",
    "pluginType": "GEMINI",
}

# Intervalo de atualização automática (segundos). API possui cache ~5 min.
DEFAULT_REFRESH_INTERVAL_SEC = 120
MIN_REFRESH_INTERVAL_SEC = 60
MAX_REFRESH_INTERVAL_SEC = 300
DEFAULT_SYNC_MIN_INTERVAL_SEC = 300
DEFAULT_SYNC_HEARTBEAT_SEC = 3600
HTTP_TIMEOUT_SEC = 15
MAX_COLLECT_WORKERS = 6
OAUTH_TIMEOUT_SEC = 180

# Buckets oficiais conhecidos de retrieveUserQuotaSummary.
KNOWN_BUCKET_LABELS = {
    "gemini-5h": ("gemini", "5h", "Gemini 5h"),
    "gemini-weekly": ("gemini", "weekly", "Gemini Semanal"),
    "gemini-argon-wtu-weekly": ("gemini", "weekly", "Argon Semanal"),
    "3p-5h": ("claude_gpt", "5h", "Claude / GPT 5h"),
    "3p-weekly": ("claude_gpt", "weekly", "Claude / GPT Semanal"),
}

# Filtros de modelos internos/não exibíveis em fetchAvailableModels (fallback).
IGNORED_MODEL_PREFIXES = ("chat_", "tab_", "rev")
IGNORED_MODEL_SUBSTRINGS = ("image", "mquery")


def _xdg_dir(env_var: str, fallback: str) -> Path:
    val = os.environ.get(env_var)
    if val:
        return Path(val) / APP_ID
    return Path.home() / fallback / APP_ID


def config_dir() -> Path:
    return _xdg_dir("XDG_CONFIG_HOME", ".config")


def data_dir() -> Path:
    return _xdg_dir("XDG_DATA_HOME", ".local/share")


def state_dir() -> Path:
    return _xdg_dir("XDG_STATE_HOME", ".local/state")


def updates_cache_dir() -> Path:
    return _xdg_dir("XDG_CACHE_HOME", ".cache") / "updates"


def accounts_file() -> Path:
    return config_dir() / "accounts.json"


def settings_file() -> Path:
    return config_dir() / "settings.json"


def oauth_override_file() -> Path:
    return config_dir() / "oauth.json"


def quotas_export_file() -> Path:
    return data_dir() / "quotas.json"


def log_file() -> Path:
    return state_dir() / "app.log"


def ipc_socket_file() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        return Path(runtime) / f"{APP_ID}.sock"
    return state_dir() / "app.sock"


def lock_file() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        return Path(runtime) / f"{APP_ID}.lock"
    return state_dir() / "app.lock"


def autostart_desktop_file() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "autostart" / f"{APP_ID}.desktop"


def assets_dir() -> Path:
    env_assets = os.environ.get("AG_QUOTA_ASSETS_DIR")
    if env_assets:
        return Path(env_assets)
    return Path(__file__).resolve().parent.parent.parent / "assets"
