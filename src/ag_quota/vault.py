"""Cofre E2EE (.agvault) com Scrypt + AES-256-GCM para exportar/sincronizar logins."""

from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from . import constants, security

VAULT_FORMAT = "agvault"
VAULT_VERSION = 1
VAULT_AAD = b"agvault-v1"
DEFAULT_SCRYPT_N = 16384
DEFAULT_SCRYPT_R = 8
DEFAULT_SCRYPT_P = 1
DEFAULT_DKLEN = 32
MIN_PASSWORD_LEN = 6


class VaultError(RuntimeError):
    """Erro seguro ao cifrar ou decifrar um arquivo .agvault."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _derive_key(password: str, salt: bytes, n: int, r: int, p: int, dklen: int) -> bytes:
    kdf = Scrypt(salt=salt, length=dklen, n=n, r=r, p=p)
    return kdf.derive(password.encode("utf-8"))


def export_vault_bytes(
    account_records: List[Dict[str, Any]],
    password: str,
    *,
    settings_meta: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Cifra contas (tokens + metadados de plano/trial/familia) em envelope JSON .agvault."""
    if not password or len(password) < MIN_PASSWORD_LEN:
        raise VaultError(f"A senha mestra do cofre deve ter ao menos {MIN_PASSWORD_LEN} caracteres.")

    sanitized_accounts: List[Dict[str, Any]] = []
    for rec in account_records:
        if not isinstance(rec, dict) or not rec.get("email"):
            continue
        sanitized_accounts.append(
            {
                "email": str(rec["email"]).strip().lower(),
                "label": str(rec.get("label") or ""),
                "provider": str(rec.get("provider") or "google"),
                "source": str(rec.get("source") or "oauth"),
                "access_token": str(rec.get("access_token") or ""),
                "refresh_token": str(rec.get("refresh_token") or ""),
                "expires_at": rec.get("expires_at"),
                "project_id": rec.get("project_id"),
                "account_id": rec.get("account_id"),
                "oauth_client_id": rec.get("oauth_client_id"),
                "plan_name": rec.get("plan_name"),
                "tier": rec.get("tier"),
                "is_trial": bool(rec.get("is_trial", False)),
                "trial_ends_at": rec.get("trial_ends_at") or None,
                "family_role": str(rec.get("family_role") or "unknown"),
                "family_group": str(rec.get("family_group") or ""),
            }
        )

    inner = {
        "schema_version": VAULT_VERSION,
        "app": constants.APP_ID,
        "exported_at": _utc_now_iso(),
        "accounts": sanitized_accounts,
        "settings": settings_meta or {},
    }
    plaintext = json.dumps(inner, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive_key(password, salt, DEFAULT_SCRYPT_N, DEFAULT_SCRYPT_R, DEFAULT_SCRYPT_P, DEFAULT_DKLEN)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, VAULT_AAD)

    envelope = {
        "format": VAULT_FORMAT,
        "version": VAULT_VERSION,
        "kdf": "scrypt",
        "kdf_params": {
            "n": DEFAULT_SCRYPT_N,
            "r": DEFAULT_SCRYPT_R,
            "p": DEFAULT_SCRYPT_P,
            "dklen": DEFAULT_DKLEN,
        },
        "salt_b64": base64.b64encode(salt).decode("ascii"),
        "cipher": "aes-256-gcm",
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
        "account_count": len(sanitized_accounts),
        "created_at": _utc_now_iso(),
    }
    return (json.dumps(envelope, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def import_vault_bytes(blob: bytes, password: str) -> Dict[str, Any]:
    """Valida e decifra um envelope .agvault com senha mestra."""
    if not password:
        raise VaultError("Informe a senha mestra do cofre.")
    try:
        envelope = json.loads(blob.decode("utf-8"))
    except Exception as exc:
        raise VaultError("Arquivo .agvault invalido ou corrompido.") from exc

    if not isinstance(envelope, dict) or envelope.get("format") != VAULT_FORMAT:
        raise VaultError("Formato de cofre desconhecido (esperado 'agvault').")
    if envelope.get("version") != VAULT_VERSION:
        raise VaultError(f"Versao de cofre nao suportada: {envelope.get('version')}.")
    if envelope.get("kdf") != "scrypt" or envelope.get("cipher") != "aes-256-gcm":
        raise VaultError("Algoritmo de criptografia nao suportado neste cofre.")

    params = envelope.get("kdf_params") or {}
    try:
        n = int(params["n"])
        r = int(params["r"])
        p = int(params["p"])
        dklen = int(params["dklen"])
        salt = base64.b64decode(str(envelope["salt_b64"]))
        nonce = base64.b64decode(str(envelope["nonce_b64"]))
        ciphertext = base64.b64decode(str(envelope["ciphertext_b64"]))
    except Exception as exc:
        raise VaultError("Parametros de criptografia invalidos no arquivo .agvault.") from exc

    if dklen != 32 or n < 1024 or n > 1048576 or (n & (n - 1)) != 0:
        raise VaultError("Parametros Scrypt fora do intervalo seguro.")

    try:
        key = _derive_key(password, salt, n, r, p, dklen)
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, VAULT_AAD)
    except InvalidTag as exc:
        raise VaultError("Senha incorreta ou arquivo .agvault adulterado.") from exc
    except Exception as exc:
        raise VaultError("Falha ao decifrar o cofre .agvault.") from exc

    try:
        inner = json.loads(plaintext.decode("utf-8"))
    except Exception as exc:
        raise VaultError("Conteudo interno do cofre invalido.") from exc

    if not isinstance(inner, dict) or not isinstance(inner.get("accounts"), list):
        raise VaultError("Estrutura de contas invalida no cofre.")
    return inner


def export_vault_file(
    out_path: Path,
    account_records: List[Dict[str, Any]],
    password: str,
    *,
    settings_meta: Optional[Dict[str, Any]] = None,
) -> int:
    """Grava arquivo .agvault atomicamente com permissao chmod 600."""
    data = export_vault_bytes(account_records, password, settings_meta=settings_meta)
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    security.get_logger("ag_quota.vault").info("Cofre .agvault exportado (%d contas)", len(account_records))
    return len(account_records)


def import_vault_file(in_path: Path, password: str) -> Dict[str, Any]:
    """Le e decifra arquivo .agvault local."""
    path = Path(in_path)
    if not path.exists():
        raise VaultError(f"Arquivo nao encontrado: {path}")
    try:
        blob = path.read_bytes()
    except OSError as exc:
        raise VaultError("Nao foi possivel ler o arquivo .agvault.") from exc
    return import_vault_bytes(blob, password)
