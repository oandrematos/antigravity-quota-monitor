"""Constantes, caminhos XDG e endpoints somente leitura do Cloud Code."""

from __future__ import annotations

import os
from pathlib import Path

APP_ID = "antigravity-quota-monitor"
APP_NAME = "Antigravity Quota Monitor"
APP_VERSION = "1.6.2"
SCHEMA_VERSION = 1
GITHUB_REPO = "oandrematos/antigravity-quota-monitor"

CHART_CATEGORIES = (
    ("all", "Todos"),
    ("rings", "Aneis e Arcos"),
    ("bars", "Barras e Trilhas"),
    ("columns", "Colunas e Ondas"),
    ("tech", "Hardware e Tech"),
    ("geo", "Geometricos"),
    ("minimal", "Minimal e Dados"),
)

# 50 estilos de medidor: (id, nome, descricao) — os 6 originais preservados.
CHART_STYLES = (
    # Aneis e Arcos (9)
    ("circular", "Circular", "Aneis compactos (padrao no popup)"),
    ("gauge", "Semi-anel", "Arco de 180 graus compacto"),
    ("arc_270", "Arco 270", "Arco aberto estilo painel automotivo"),
    ("ring_dashed", "Anel tracejado", "12 segmentos em anel circular"),
    ("ring_thick", "Anel grosso", "Donut espesso de alto contraste"),
    ("ring_double", "Anel duplo", "Anel fino duplo concentrico"),
    ("ring_ticks", "Mostrador ticks", "Arco com marcacoes radiais"),
    ("pie_fill", "Pizza", "Setor solido preenchido com leitura"),
    ("compass_arc", "Bussola", "Arco de 220 graus com ponteiro"),
    # Barras e Trilhas (10)
    ("horizontal", "Horizontal", "Barras enxutas sem linha extra de reset"),
    ("segmented", "Segmentado", "10 blocos em degraus (popup e janela)"),
    ("table", "Tabela densa", "Micro-barras de 4px (11+ contas no popup)"),
    ("slim_line", "Linha fina", "Trilha minimalista com ponto indicador"),
    ("pill_bar", "Pilula", "Capsula espessa com carga interna"),
    ("chevron_bar", "Setas", "8 chevrons sequenciais acesos"),
    ("stripe_bar", "Listrada", "Barra com hachura diagonal"),
    ("gradient_bar", "Gradiente", "Barra continua critico a ok"),
    ("ruler_bar", "Regua", "Barra graduada com ticks de escala"),
    ("split_bar", "Bipartida", "Dupla trilha fina espelhada"),
    # Colunas e Ondas (8)
    ("vertical", "Vertical", "Colunas estilo equalizador lado a lado"),
    ("eq_stack", "Equalizador", "Torre vertical de 8 LEDs empilhados"),
    ("eq_mirror", "Espectro", "5 barras simetricas de audio"),
    ("capsule_vert", "Termometro", "Bulbo e tubo vertical graduado"),
    ("waterfall_cols", "Escada", "6 barras verticais ascendentes"),
    ("signal_bars", "Sinal mobile", "5 torres crescentes estilo 5G"),
    ("cylinder_3d", "Cilindro", "Tubo com elipse e brilho vertical"),
    ("wave_bars", "Onda", "7 micro-barras em curva senoidal"),
    # Hardware e Tech (8)
    ("battery_h", "Bateria H", "Bateria horizontal com polo lateral"),
    ("battery_v", "Bateria V", "Bateria vertical estilo smartphone"),
    ("dot_matrix", "Matriz LED", "Grade 5x2 de pontos luminosos"),
    ("pixel_bar", "Pixel 8-bit", "10 blocos retos estilo retro"),
    ("vu_meter", "VU Meter", "Mostrador analogico com agulha"),
    ("hex_cells", "Colmeia", "5 hexagonos em linha iluminados"),
    ("radar_sweep", "Radar", "Aneis guia com varredura angular"),
    ("chip_die", "Microchip", "Moldura IC/CPU com carga interna"),
    # Geometricos e Criativos (8)
    ("liquid_orb", "Esfera liquida", "Orbe preenchido com onda no topo"),
    ("diamond_fill", "Diamante", "Losango preenchido de baixo p/ cima"),
    ("shield_fill", "Escudo", "Escudo preenchido proporcionalmente"),
    ("hex_gauge", "Hexagono", "Perimetro hexagonal progressivo"),
    ("square_gauge", "Squircle", "Borda quadrada com progresso"),
    ("triangle_fill", "Piramide", "Triangulo preenchido em niveis"),
    ("hourglass_fill", "Ampulheta", "Ampulheta Skuld com nivel de areia"),
    ("star_5", "Estrelas", "5 estrelas com preenchimento parcial"),
    # Minimalistas e Dados (7)
    ("numeric_badge", "Badge numerico", "Chip colorido de alto contraste"),
    ("numeric_mono", "Typo minimal", "Numero limpo com sublinhado"),
    ("dots_row", "Bolinhas", "Fila de 5 circulos estilo indicador"),
    ("spark_area", "Area curva", "Mini grafico de area preenchida"),
    ("bracket_bar", "Terminal", "Barra estilo ASCII entre colchetes"),
    ("progress_pin", "Pin de nivel", "Trilha fina com marcador triangular"),
    ("rings_nested", "Orbital", "Arco orbital com ponto guia na ponta"),
)

CHART_STYLE_CATEGORY = {
    "circular": "rings", "gauge": "rings", "arc_270": "rings", "ring_dashed": "rings",
    "ring_thick": "rings", "ring_double": "rings", "ring_ticks": "rings", "pie_fill": "rings",
    "compass_arc": "rings",
    "horizontal": "bars", "segmented": "bars", "table": "bars", "slim_line": "bars",
    "pill_bar": "bars", "chevron_bar": "bars", "stripe_bar": "bars", "gradient_bar": "bars",
    "ruler_bar": "bars", "split_bar": "bars",
    "vertical": "columns", "eq_stack": "columns", "eq_mirror": "columns", "capsule_vert": "columns",
    "waterfall_cols": "columns", "signal_bars": "columns", "cylinder_3d": "columns", "wave_bars": "columns",
    "battery_h": "tech", "battery_v": "tech", "dot_matrix": "tech", "pixel_bar": "tech",
    "vu_meter": "tech", "hex_cells": "tech", "radar_sweep": "tech", "chip_die": "tech",
    "liquid_orb": "geo", "diamond_fill": "geo", "shield_fill": "geo", "hex_gauge": "geo",
    "square_gauge": "geo", "triangle_fill": "geo", "hourglass_fill": "geo", "star_5": "geo",
    "numeric_badge": "minimal", "numeric_mono": "minimal", "dots_row": "minimal", "spark_area": "minimal",
    "bracket_bar": "minimal", "progress_pin": "minimal", "rings_nested": "minimal",
}

STACK_CHART_STYLES = frozenset({
    "horizontal", "segmented", "slim_line", "pill_bar", "chevron_bar",
    "stripe_bar", "gradient_bar", "ruler_bar", "split_bar",
    "battery_h", "dot_matrix", "pixel_bar", "hex_cells", "star_5",
    "dots_row", "spark_area", "bracket_bar", "progress_pin",
})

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
