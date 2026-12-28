import hashlib
from pathlib import Path
from typing import BinaryIO

from PySide6.QtCore import QObject, QTimer, Signal

CHUNK_BYTES = 1024 * 1024


class SlicedHashVerifier(QObject):
    progress = Signal(object, object)
    finished = Signal(bool, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._fp: BinaryIO | None = None
        self._hasher = hashlib.sha256()
        self._expected_size = 0
        self._expected_sha256 = ""
        self._done_bytes = 0
        self._total_bytes = 0
        self._cancelled = False

    def start(self, path: Path, expected_size: int, expected_sha256: str) -> None:
        self._cancelled = False
        self._expected_size = expected_size
        self._expected_sha256 = expected_sha256.lower().strip()
        if not path.is_file():
            self.finished.emit(False, f"Missing file: {path.name}")
            return
        actual_size = path.stat().st_size
        if expected_size > 0 and actual_size != expected_size:
            self.finished.emit(
                False,
                f"Size mismatch for {path.name}: expected {expected_size}, got {actual_size}",
            )
            return
        if not self._expected_sha256:
            self.progress.emit(actual_size, actual_size)
            self.finished.emit(True, "")
            return
        self._total_bytes = actual_size
        self._done_bytes = 0
        self._hasher = hashlib.sha256()
        try:
            self._fp = path.open("rb")
        except OSError as exc:
            self.finished.emit(False, str(exc))
            return
        QTimer.singleShot(0, self._step)

    def cancel(self) -> None:
        self._cancelled = True
        self._close()

    def _close(self) -> None:
        if self._fp is not None:
            self._fp.close()
            self._fp = None

    def _step(self) -> None:
        if self._cancelled or self._fp is None:
            self._close()
            return
        try:
            chunk = self._fp.read(CHUNK_BYTES)
        except OSError as exc:
            self._close()
            self.finished.emit(False, str(exc))
            return
        if chunk:
            self._hasher.update(chunk)
            self._done_bytes += len(chunk)
            self.progress.emit(self._done_bytes, self._total_bytes)
            QTimer.singleShot(0, self._step)
            return
        self._close()
        digest = self._hasher.hexdigest().lower()
        if digest != self._expected_sha256:
            self.finished.emit(False, "SHA-256 verification failed")
            return
        self.finished.emit(True, "")
