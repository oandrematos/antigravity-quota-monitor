"""Utilitários de segurança: permissões 600/700, escrita atômica, sanitização de logs e IPC."""

from __future__ import annotations

import fcntl
import json
import logging
import os
import re
import socket
import tempfile
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Callable, Optional

from . import constants

# Padrões de segredos que jamais podem aparecer em logs ou mensagens de erro.
_SECRET_PATTERNS = (
    re.compile(r"ya29\.[A-Za-z0-9._-]+"),
    re.compile(r"1//[A-Za-z0-9._-]+"),
    re.compile(r"GOCSPX-[A-Za-z0-9._-]+"),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]+", re.IGNORECASE),
    re.compile(r'("?(?:access_token|refresh_token|client_secret|id_token|code|authorization)"?\s*[:=]\s*"?)([^"\s&,]+)', re.IGNORECASE),
)

_logger_lock = threading.Lock()
_configured_logger: Optional[logging.Logger] = None


def redact_secrets(text: str) -> str:
    """Remove qualquer token, segredo OAuth ou código de autorização de um texto."""
    if not text:
        return ""
    sanitized = str(text)
    for idx, pat in enumerate(_SECRET_PATTERNS):
        if idx == 4:
            sanitized = pat.sub(r"\1<redacted>", sanitized)
        elif idx == 3:
            sanitized = pat.sub("Bearer <redacted>", sanitized)
        else:
            sanitized = pat.sub("<redacted>", sanitized)
    return sanitized


class SanitizingFormatter(logging.Formatter):
    """Formatter que sanitiza toda linha antes de gravar em disco ou stderr."""

    def format(self, record: logging.LogRecord) -> str:
        rendered = super().format(record)
        return redact_secrets(rendered)


def ensure_private_dir(path: Path) -> Path:
    """Cria diretório com permissão 0700 (somente proprietário)."""
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def read_json_safe(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return default


def write_json_atomic(path: Path, payload: Any, mode: int = 0o600) -> None:
    """Grava JSON de forma atômica (temp + fsync + chmod + os.replace)."""
    ensure_private_dir(path.parent)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def get_logger(name: str = "ag_quota") -> logging.Logger:
    """Retorna logger sanitizado com rotação local (0600)."""
    global _configured_logger
    with _logger_lock:
        if _configured_logger is None:
            logger = logging.getLogger("ag_quota")
            logger.setLevel(logging.INFO)
            logger.propagate = False
            lf = constants.log_file()
            try:
                ensure_private_dir(lf.parent)
                handler = RotatingFileHandler(
                    lf, maxBytes=1_048_576, backupCount=3, encoding="utf-8"
                )
                try:
                    os.chmod(lf, 0o600)
                except OSError:
                    pass
                handler.setFormatter(
                    SanitizingFormatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
                )
                logger.addHandler(handler)
            except OSError:
                stream_handler = logging.StreamHandler()
                stream_handler.setFormatter(
                    SanitizingFormatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
                )
                logger.addHandler(stream_handler)
            _configured_logger = logger
    return logging.getLogger(name)


def mask_email(email: str) -> str:
    """Mascara parcialmente um e-mail para logs (ex.: an***@gmail.com)."""
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        return f"{local[:1]}***@{domain}"
    return f"{local[:2]}***@{domain}"


class SingleInstanceLock:
    """Lock exclusivo por arquivo + servidor Unix domain socket para IPC local."""

    def __init__(self, lock_path: Optional[Path] = None, sock_path: Optional[Path] = None):
        self.lock_path = lock_path or constants.lock_file()
        self.sock_path = sock_path or constants.ipc_socket_file()
        self._lock_fd: Optional[int] = None
        self._server_sock: Optional[socket.socket] = None
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def acquire(self) -> bool:
        ensure_private_dir(self.lock_path.parent)
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            return False
        self._lock_fd = fd
        os.ftruncate(fd, 0)
        os.write(fd, f"{os.getpid()}\n".encode("ascii"))
        return True

    def start_ipc(self, handler: Callable[[str], None]) -> None:
        ensure_private_dir(self.sock_path.parent)
        try:
            self.sock_path.unlink(missing_ok=True)
        except OSError:
            pass
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(str(self.sock_path))
        os.chmod(self.sock_path, 0o600)
        srv.listen(8)
        srv.settimeout(0.5)
        self._server_sock = srv

        def _serve() -> None:
            while not self._stop_event.is_set():
                try:
                    conn, _ = srv.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break
                with conn:
                    conn.settimeout(2.0)
                    try:
                        data = conn.recv(1024).decode("utf-8", "replace").strip()
                        if data:
                            handler(data)
                        conn.sendall(b"OK\n")
                    except OSError:
                        pass

        self._thread = threading.Thread(target=_serve, name="ag-quota-ipc", daemon=True)
        self._thread.start()

    def release(self) -> None:
        self._stop_event.set()
        if self._server_sock is not None:
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None
        try:
            self.sock_path.unlink(missing_ok=True)
        except OSError:
            pass
        if self._lock_fd is not None:
            try:
                fcntl.flock(self._lock_fd, fcntl.LOCK_UN)
                os.close(self._lock_fd)
            except OSError:
                pass
            self._lock_fd = None


def send_ipc_command(command: str, sock_path: Optional[Path] = None, timeout: float = 2.0) -> bool:
    """Envia comando para instância ativa (show, refresh, add-account, import-local, quit)."""
    target = sock_path or constants.ipc_socket_file()
    if not target.exists():
        return False
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(str(target))
        sock.sendall(command.encode("utf-8"))
        resp = sock.recv(64)
        return resp.startswith(b"OK")
    except OSError:
        return False
    finally:
        sock.close()
