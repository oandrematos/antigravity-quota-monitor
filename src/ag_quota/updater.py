"""Atualização OTA segura via canal de Releases do GitHub."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Tuple

from . import constants, security

logger = security.get_logger("ag_quota.updater")


def parse_semver(version: str) -> Tuple[int, int, int, str]:
    """Converte 'v1.2.3-beta' ou '1.2.3' para tupla comparável."""
    cleaned = version.strip().lstrip("vV")
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)(?:[-+.]?(.*))?$", cleaned)
    if not match:
        return (0, 0, 0, cleaned)
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)), match.group(4) or "")


def is_newer_version(latest: str, current: str) -> bool:
    """Retorna True se latest for estritamente maior que current (ignora pre-release menor)."""
    lmaj, lmin, lpat, lpre = parse_semver(latest)
    cmaj, cmin, cpat, cpre = parse_semver(current)
    if (lmaj, lmin, lpat) != (cmaj, cmin, cpat):
        return (lmaj, lmin, lpat) > (cmaj, cmin, cpat)
    if lpre == cpre:
        return False
    # Release estável (sem sufixo) vence pre-release de mesma base.
    return bool(cpre) and not bool(lpre)


@dataclass(frozen=True)
class ReleaseInfo:
    tag: str
    version: str
    name: str
    notes: str
    html_url: str
    published_at: str
    deb_name: Optional[str]
    deb_url: Optional[str]
    deb_size: int
    checksums_url: Optional[str]
    has_update: bool
    source: str = "github_api"


def _github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{constants.APP_ID}/{constants.APP_VERSION}",
    }
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok.strip()}"
    return headers


def _fetch_release_json_public(repo: str) -> dict:
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers=_github_headers(), method="GET")
    with urllib.request.urlopen(req, timeout=constants.HTTP_TIMEOUT_SEC) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_release_json_via_gh(repo: str) -> Optional[dict]:
    """Fallback somente leitura via gh CLI se o repositório for privado e gh estiver autenticado."""
    if not shutil.which("gh"):
        return None
    try:
        out = subprocess.check_output(
            ["gh", "api", f"repos/{repo}/releases/latest"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=constants.HTTP_TIMEOUT_SEC,
        )
        return json.loads(out)
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
        return None


def _build_release_info(data: dict, current_version: str, source: str) -> ReleaseInfo:
    tag = str(data.get("tag_name") or "").strip()
    version = tag.lstrip("vV") or "0.0.0"
    deb_name: Optional[str] = None
    deb_url: Optional[str] = None
    deb_size = 0
    checksums_url: Optional[str] = None

    for asset in data.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        aname = str(asset.get("name") or "")
        aurl = str(asset.get("browser_download_url") or "")
        if aname.endswith(".deb") and not deb_url:
            deb_name = aname
            deb_url = aurl
            deb_size = int(asset.get("size") or 0)
        elif aname.lower() in ("sha256sums", "sha256sums.txt"):
            checksums_url = aurl

    return ReleaseInfo(
        tag=tag,
        version=version,
        name=str(data.get("name") or tag or version),
        notes=str(data.get("body") or "").strip(),
        html_url=str(data.get("html_url") or ""),
        published_at=str(data.get("published_at") or ""),
        deb_name=deb_name,
        deb_url=deb_url,
        deb_size=deb_size,
        checksums_url=checksums_url,
        has_update=bool(tag) and is_newer_version(version, current_version),
        source=source,
    )


def check_latest_release(
    repo: str = constants.GITHUB_REPO,
    current_version: str = constants.APP_VERSION,
) -> ReleaseInfo:
    """Consulta a última release no GitHub (API pública ou fallback gh CLI)."""
    if not repo or "/" not in repo:
        raise RuntimeError("Repositório GitHub inválido para verificação de atualização.")

    try:
        data = _fetch_release_json_public(repo)
        return _build_release_info(data, current_version, "github_api")
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 404):
            gh_data = _fetch_release_json_via_gh(repo)
            if gh_data:
                return _build_release_info(gh_data, current_version, "gh_cli")
            if exc.code == 404:
                raise RuntimeError(f"Nenhuma release publicada encontrada em {repo}.") from exc
        raise RuntimeError(f"Erro HTTP {exc.code} ao consultar releases do GitHub.") from exc
    except OSError as exc:
        gh_data = _fetch_release_json_via_gh(repo)
        if gh_data:
            return _build_release_info(gh_data, current_version, "gh_cli")
        raise RuntimeError(f"Sem conexão ao verificar atualizações: {exc}") from exc


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def parse_expected_sha256(checksums_text: str, filename: str) -> Optional[str]:
    for line in checksums_text.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2:
            h, name = parts[0].lower(), parts[1].lstrip("*")
            if Path(name).name == filename and re.fullmatch(r"[0-9a-f]{64}", h):
                return h
    return None


def download_release_deb(
    release: ReleaseInfo,
    *,
    repo: str = constants.GITHUB_REPO,
    on_progress: Optional[Callable[[str], None]] = None,
) -> Path:
    """Baixa o .deb da release e valida SHA-256 quando SHA256SUMS.txt estiver publicado."""
    if not release.deb_name or not release.deb_url:
        raise RuntimeError("A release não contém um pacote .deb para download.")

    cache_dir = security.ensure_private_dir(constants.updates_cache_dir())
    safe_name = Path(release.deb_name).name
    dest = cache_dir / safe_name

    if on_progress:
        on_progress(f"Baixando {safe_name}...")

    try:
        req = urllib.request.Request(release.deb_url, headers=_github_headers(), method="GET")
        with urllib.request.urlopen(req, timeout=60) as resp:
            tmp = dest.with_suffix(".deb.part")
            with tmp.open("wb") as fh:
                shutil.copyfileobj(resp, fh)
            os.chmod(tmp, 0o600)
            os.replace(tmp, dest)
    except Exception as exc:
        if shutil.which("gh") and release.tag:
            try:
                subprocess.check_call(
                    ["gh", "release", "download", release.tag, "--repo", repo, "--pattern", safe_name, "--dir", str(cache_dir), "--clobber"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=90,
                )
            except subprocess.SubprocessError as gh_exc:
                raise RuntimeError(f"Falha ao baixar {safe_name}: {gh_exc}") from gh_exc
        else:
            raise RuntimeError(f"Falha ao baixar {safe_name}: {exc}") from exc

    # Validação de integridade obrigatória quando o arquivo de checksums existir.
    if release.checksums_url:
        if on_progress:
            on_progress("Verificando integridade SHA-256...")
        try:
            cs_req = urllib.request.Request(release.checksums_url, headers=_github_headers(), method="GET")
            with urllib.request.urlopen(cs_req, timeout=15) as resp:
                cs_text = resp.read().decode("utf-8", "replace")
            expected = parse_expected_sha256(cs_text, safe_name)
            if expected:
                actual = sha256_file(dest)
                if actual != expected:
                    dest.unlink(missing_ok=True)
                    raise RuntimeError("Checksum SHA-256 inválido. Download descartado por segurança.")
                logger.info("Checksum SHA-256 validado para %s", safe_name)
        except RuntimeError:
            raise
        except OSError as exc:
            logger.warning("Não foi possível baixar SHA256SUMS: %s", exc)

    return dest


def install_deb_package(deb_path: Path) -> Tuple[bool, str]:
    """Instala pacote .deb via pkexec ou sudo sem senha."""
    if not deb_path.exists() or deb_path.suffix != ".deb":
        return False, "Arquivo .deb inválido."

    if shutil.which("pkexec"):
        cmd = ["pkexec", "dpkg", "-i", str(deb_path)]
    elif shutil.which("sudo"):
        cmd = ["sudo", "-n", "dpkg", "-i", str(deb_path)]
    else:
        return False, f"Instale manualmente: sudo dpkg -i {deb_path}"

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode == 0:
            logger.info("Atualização instalada com sucesso via %s", deb_path.name)
            return True, f"Versão instalada ({deb_path.name}). Reinicie o app para aplicar."
        err = (proc.stderr or proc.stdout or "").strip()
        return False, f"Falha ao instalar ({proc.returncode}): {err[:220]}"
    except subprocess.TimeoutExpired:
        return False, "Tempo limite excedido ao aguardar instalação."
    except OSError as exc:
        return False, f"Erro ao executar instalador: {exc}"
