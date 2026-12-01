from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

_SERVER_NAME = "bakbak-ipc"


def notify_running(command: str = "settings") -> bool:
    """Ask an already-running BakBak instance to execute a command."""
    socket = QLocalSocket()
    socket.connectToServer(_SERVER_NAME)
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
        self._server.newConnection.connect(self._on_connection)

    def start(self) -> bool:
        if self._server.listen(_SERVER_NAME):
            return True
        QLocalServer.removeServer(_SERVER_NAME)
        return self._server.listen(_SERVER_NAME)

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
