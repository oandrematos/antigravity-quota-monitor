"""Gerenciamento de autostart XDG (~/.config/autostart/antigravity-quota-monitor.desktop)."""

from __future__ import annotations

import shutil
from pathlib import Path

from . import constants, security

logger = security.get_logger("ag_quota.autostart")


def resolve_launcher_exec() -> str:
    """Resolve o comando instalado para o arquivo .desktop de autostart."""
    system_bin = shutil.which(constants.APP_ID)
    if system_bin:
        return f"{system_bin} --minimized"
    local_bin = Path.home() / ".local" / "bin" / constants.APP_ID
    if local_bin.exists():
        return f"{local_bin} --minimized"
    return f"/usr/bin/{constants.APP_ID} --minimized"


def build_desktop_entry(exec_cmd: str | None = None) -> str:
    cmd = exec_cmd or resolve_launcher_exec()
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={constants.APP_NAME}\n"
        "Comment=Monitor de cotas do Antigravity (somente leitura) na bandeja do sistema\n"
        f"Exec={cmd}\n"
        f"Icon={constants.APP_ID}\n"
        "Terminal=false\n"
        "Categories=Utility;Development;\n"
        "StartupNotify=false\n"
        "X-GNOME-Autostart-enabled=true\n"
        "X-GNOME-Autostart-Delay=3\n"
    )


def is_autostart_enabled() -> bool:
    user_path = constants.autostart_desktop_file()
    system_path = Path("/etc/xdg/autostart") / f"{constants.APP_ID}.desktop"
    for path in (user_path, system_path):
        if not path.exists():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "Hidden=true" in content or "X-GNOME-Autostart-enabled=false" in content:
            return False
        return True
    return False


def set_autostart_enabled(enabled: bool) -> bool:
    path = constants.autostart_desktop_file()
    system_path = Path("/etc/xdg/autostart") / f"{constants.APP_ID}.desktop"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if enabled:
            path.write_text(build_desktop_entry(), encoding="utf-8")
            logger.info("Autostart ativado em %s", path)
        elif system_path.exists():
            # Respeita XDG Autostart Spec: sobrescreve o desktop global com Hidden=true.
            override = build_desktop_entry().replace(
                "X-GNOME-Autostart-enabled=true",
                "X-GNOME-Autostart-enabled=false\nHidden=true",
            )
            path.write_text(override, encoding="utf-8")
            logger.info("Autostart desativado via override XDG em %s", path)
        else:
            if path.exists():
                path.unlink()
            logger.info("Autostart desativado (%s removido)", path)
        return True
    except OSError as exc:
        logger.warning("Falha ao atualizar autostart: %s", exc)
        return False
