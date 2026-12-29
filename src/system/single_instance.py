import os
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

_SOCKET_BASENAME = "bakbak-ipc"
_MAX_UNIX_SOCKET_PATH_LEN = 100


def server_name() -> str:
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR", "").strip()
    if runtime_dir and Path(runtime_dir).is_dir():
        candidate = str(Path(runtime_dir) / _SOCKET_BASENAME)
        if len(candidate.encode("utf-8")) < _MAX_UNIX_SOCKET_PATH_LEN:
            return candidate
    if hasattr(os, "getuid"):
        return f"{_SOCKET_BASENAME}-{os.getuid()}"
    user = os.environ.get("USERNAME", "default").strip() or "default"
    return f"{_SOCKET_BASENAME}-{user}"


def notify_running(command: str = "settings") -> bool:
    """Ask an already-running BakBak instance to execute a command."""
    socket = QLocalSocket()
    socket.connectToServer(server_name())
    if not socket.waitForConnected(300):
        return False
    socket.write(command.encode("utf-8"))
    socket.flush()
    socket.waitForBytesWritten(300)
    socket.disconnectFromServer()
    return True


class SingleInstanceServer(QObject):
    """Listens for commands from secondary `bakbak --settings` invocations."""

    open_settings_requested = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self._server.newConnection.connect(self._on_connection)

    def start(self) -> bool:
        target = server_name()
        if self._server.listen(target):
            return True
        QLocalServer.removeServer(target)
        return self._server.listen(target)

    def stop(self) -> None:
        self._server.close()

    def _on_connection(self) -> None:
        while self._server.hasPendingConnections():
            client = self._server.nextPendingConnection()
            if client is None:
                continue
            client.waitForReadyRead(200)
            command = bytes(client.readAll()).decode("utf-8", errors="ignore").strip()
            client.disconnectFromServer()
            client.deleteLater()
            if command == "settings":
                self.open_settings_requested.emit()
