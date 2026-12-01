import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths


def is_supported() -> bool:
    return sys.platform.startswith("linux")


def _desktop_path() -> Path:
    base = Path(
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.ConfigLocation)
    )
    return base / "autostart" / "bakbak.desktop"


def _exec_line() -> str:
    exe = shutil.which("bakbak")
    if exe:
        return f'"{exe}"'
    main_py = Path(__file__).resolve().parents[1] / "main.py"
    return f'"{sys.executable}" "{main_py}"'


def sync_autostart(enabled: bool) -> None:
    if not is_supported():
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
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )
    path.write_text(content, encoding="utf-8")
