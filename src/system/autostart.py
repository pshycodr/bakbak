import os
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from system.autostart_win32 import sync_autostart_win32
from system.paths import is_frozen


def is_supported() -> bool:
    return sys.platform.startswith("linux") or sys.platform == "win32"


def _desktop_path() -> Path:
    raw = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.ConfigLocation
    )
    base = Path(raw) if raw else Path.home() / ".config"
    return base / "autostart" / "bakbak.desktop"


def _exec_line() -> str:
    appimage = os.environ.get("APPIMAGE")
    if appimage:
        return f'"{appimage}"'
    if is_frozen():
        return f'"{Path(sys.executable).resolve()}"'
    exe = shutil.which("bakbak")
    if exe:
        return f'"{exe}"'
    main_py = Path(__file__).resolve().parents[1] / "main.py"
    return f'"{sys.executable}" "{main_py}"'


def sync_autostart(enabled: bool) -> None:
    if not is_supported():
        return
    if sys.platform == "win32":
        sync_autostart_win32(_exec_line(), is_enabled=enabled)
        return
    path = _desktop_path()
    if not enabled:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=BakBak\n"
        "Comment=Voice dictation\n"
        f"Exec={_exec_line()}\n"
        "Icon=bakbak\n"
        "Terminal=false\n"
        "Hidden=false\n"
        "StartupNotify=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )
    path.write_text(content, encoding="utf-8")
