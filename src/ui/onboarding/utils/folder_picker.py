import os
import shutil
import subprocess
import sys
import uuid

from PySide6.QtCore import SLOT, QEventLoop, QObject, QTimer, QUrl, Slot
from PySide6.QtWidgets import QApplication, QFileDialog, QWidget

_PORTAL_SERVICE = "org.freedesktop.portal.Desktop"
_PORTAL_PATH = "/org/freedesktop/portal/desktop"
_FILE_CHOOSER_IFACE = "org.freedesktop.portal.FileChooser"
_REQUEST_IFACE = "org.freedesktop.portal.Request"
_PORTAL_TIMEOUT_MS = 30_000
# PySide6 6.12 stubs declare bytes, but runtime QDBusConnection.connect requires str.
_RESPONSE_SLOT = SLOT("on_response(uint,QVariantMap)")


def _clean_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("LD_LIBRARY_PATH", None)
    return env


class _PortalResponseWaiter(QObject):
    def __init__(self, loop: QEventLoop, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._loop = loop
        self.code = 2
        self.uris: list[str] = []
        self.timed_out = False

    def on_timeout(self) -> None:
        self.timed_out = True
        self._loop.quit()

    @Slot("uint", "QVariantMap")
    def on_response(self, response: int, results: dict[str, object]) -> None:
        self.code = response
        raw_uris = results.get("uris")
        if isinstance(raw_uris, list):
            self.uris = [item for item in raw_uris if isinstance(item, str)]
        self._loop.quit()


def _pick_via_portal(
    title: str,
    start_dir: str,
    *,
    timeout_ms: int = _PORTAL_TIMEOUT_MS,
) -> tuple[bool, str | None]:
    if not sys.platform.startswith("linux"):
        return False, None
    from PySide6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage

    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        return False, None
    iface = QDBusInterface(_PORTAL_SERVICE, _PORTAL_PATH, _FILE_CHOOSER_IFACE, bus)
    if not iface.isValid():
        return False, None

    token = f"bakbak_{uuid.uuid4().hex}"
    options: dict[str, object] = {
        "handle_token": token,
        "directory": True,
        "modal": True,
    }

    sender = bus.baseService().lstrip(":").replace(".", "_")
    request_path = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"
    loop = QEventLoop()
    waiter = _PortalResponseWaiter(loop)
    connected = bus.connect(
        _PORTAL_SERVICE,
        request_path,
        _REQUEST_IFACE,
        "Response",
        waiter,
        _RESPONSE_SLOT,  # pyright: ignore[reportArgumentType]
    )
    if not connected:
        return False, None

    try:
        reply = iface.call("OpenFile", "", title, options)
        if reply.type() == QDBusMessage.MessageType.ErrorMessage:
            return False, None

        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(waiter.on_timeout)
        timer.start(timeout_ms)
        try:
            loop.exec()
        finally:
            timer.stop()
    finally:
        bus.disconnect(
            _PORTAL_SERVICE,
            request_path,
            _REQUEST_IFACE,
            "Response",
            waiter,
            _RESPONSE_SLOT,  # pyright: ignore[reportArgumentType]
        )
    if waiter.timed_out:
        return False, None
    if waiter.code != 0 or not waiter.uris:
        return True, None
    local = QUrl(waiter.uris[0]).toLocalFile()
    return True, local or None


def _pick_via_cli(title: str, start_dir: str) -> tuple[bool, str | None]:
    if not sys.platform.startswith("linux"):
        return False, None
    env = _clean_env()
    zenity = shutil.which("zenity")
    if zenity is not None:
        result = subprocess.run(
            [
                zenity,
                "--file-selection",
                "--directory",
                f"--title={title}",
                f"--filename={start_dir.rstrip('/')}/",
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        chosen = result.stdout.strip()
        return True, chosen if result.returncode == 0 and chosen else None

    kdialog = shutil.which("kdialog")
    if kdialog is not None:
        result = subprocess.run(
            [kdialog, "--getexistingdirectory", start_dir, "--title", title],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        chosen = result.stdout.strip()
        return True, chosen if result.returncode == 0 and chosen else None

    return False, None


def _is_inside_graphics_scene(widget: QWidget | None) -> bool:
    current = widget
    while current is not None:
        if current.graphicsProxyWidget() is not None:
            return True
        current = current.parentWidget()
    return False


def _resolve_dialog_parent(parent: QWidget | None) -> QWidget | None:
    if parent is None:
        return None
    if _is_inside_graphics_scene(parent):
        return QApplication.activeWindow()
    return parent.window()


def pick_folder(
    title: str,
    start_dir: str,
    parent: QWidget | None = None,
) -> str | None:
    handled, chosen = _pick_via_portal(title, start_dir)
    if handled:
        return chosen

    handled, chosen = _pick_via_cli(title, start_dir)
    if handled:
        return chosen

    top_parent = _resolve_dialog_parent(parent)
    fallback = QFileDialog.getExistingDirectory(top_parent, title, start_dir)
    return fallback or None
