from collections import deque
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QNetworkAccessManager

from models.download.storage import (
    StorageInfoLike,
    check_disk_space,
    is_entry_installed,
    model_install_dir,
)
from models.download.transfer import ModelTransfer
from schemas.models import RegistryEntry

MAX_CONCURRENT = 2


class AsyncDownloadManager(QObject):
    progress = Signal(str, object, object, float, object)
    state_changed = Signal(str, str, str)
    queue_finished = Signal()
    all_finished = queue_finished

    def __init__(
        self,
        models_dir: Path,
        *,
        base_url: str = "https://huggingface.co",
        extra_hosts: tuple[str, ...] = (),
        storage_factory: Callable[[Path], StorageInfoLike] | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._models_dir = models_dir
        self._base_url = base_url
        self._extra_hosts = extra_hosts
        self._storage_factory = storage_factory
        self._nam = QNetworkAccessManager(self)
        self._queue: deque[RegistryEntry] = deque()
        self._active: dict[str, ModelTransfer] = {}
        self._states: dict[str, str] = {}
        self._errors: dict[str, str] = {}

    def set_models_dir(self, models_dir: Path) -> None:
        self._models_dir = models_dir

    def state_of(self, entry: RegistryEntry) -> str:
        if entry.id in self._states:
            return self._states[entry.id]
        if is_entry_installed(self._models_dir, entry):
            return "installed"
        return "not_installed"

    def error_of(self, model_id: str) -> str:
        return self._errors.get(model_id, "")

    def clear_state(self, model_id: str) -> None:
        self._states.pop(model_id, None)
        self._errors.pop(model_id, None)

    def enqueue(self, entry: RegistryEntry) -> None:
        if entry.id in self._active or any(e.id == entry.id for e in self._queue):
            return
        if is_entry_installed(self._models_dir, entry):
            self._set_state(entry.id, "installed", "")
            return
        storage = (
            self._storage_factory(self._models_dir) if self._storage_factory else None
        )
        ok, err = check_disk_space(self._models_dir, entry.total_bytes, storage)
        if not ok:
            self._set_state(entry.id, "failed", err or "Insufficient disk space")
            return
        self._set_state(entry.id, "queued", "")
        self._queue.append(entry)
        self._pump()

    def cancel_model(self, model_id: str) -> None:
        self._queue = deque(e for e in self._queue if e.id != model_id)
        transfer = self._active.pop(model_id, None)
        if transfer is not None:
            transfer.cancel()
            transfer.deleteLater()
        self._set_state(model_id, "not_installed", "")
        self._pump()

    def cancel_all(self) -> None:
        queued_ids = [e.id for e in self._queue]
        self._queue.clear()
        for mid in queued_ids:
            self._set_state(mid, "not_installed", "")
        for mid, transfer in list(self._active.items()):
            self._active.pop(mid)
            transfer.cancel()
            transfer.deleteLater()
            self._set_state(mid, "not_installed", "")

    def _set_state(self, model_id: str, state: str, message: str) -> None:
        self._states[model_id] = state
        if state == "failed":
            self._errors[model_id] = message
        else:
            self._errors.pop(model_id, None)
        self.state_changed.emit(model_id, state, message)

    def _pump(self) -> None:
        while len(self._active) < MAX_CONCURRENT and self._queue:
            entry = self._queue.popleft()
            dest = model_install_dir(self._models_dir, entry)
            transfer = ModelTransfer(
                entry,
                dest,
                self._nam,
                base_url=self._base_url,
                extra_hosts=self._extra_hosts,
                parent=self,
            )
            transfer.progress.connect(self.progress.emit)
            transfer.state_changed.connect(self._on_transfer_state)
            transfer.finished.connect(self._on_transfer_finished)
            self._active[entry.id] = transfer
            transfer.start()
        if not self._active and not self._queue:
            self.queue_finished.emit()

    def _on_transfer_state(self, model_id: str, state: str, message: str) -> None:
        self._set_state(model_id, state, message)

    def _on_transfer_finished(self, model_id: str, ok: bool, message: str) -> None:
        del ok, message
        transfer = self._active.pop(model_id, None)
        if transfer is not None:
            transfer.deleteLater()
        self._pump()
