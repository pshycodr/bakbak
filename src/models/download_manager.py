import errno
import hashlib
import os
import shutil
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from models.catalog import ModelFile, ModelSpec, is_model_installed, local_model_dir

STATE_NOT_INSTALLED = "not_installed"
STATE_QUEUED = "queued"
STATE_DOWNLOADING = "downloading"
STATE_VERIFYING = "verifying"
STATE_INSTALLED = "installed"
STATE_FAILED = "failed"

_CHUNK_BYTES = 64 * 1024


def _friendly_error(exc: BaseException) -> str:
    if isinstance(exc, PermissionError):
        return "Permission denied writing to the model folder."
    if isinstance(exc, OSError):
        if exc.errno == errno.ENOSPC:
            return "Not enough disk space left to finish downloading."
        if exc.errno in (errno.EACCES, errno.EPERM):
            return "Permission denied writing to the model folder."
        return f"File error: {exc.strerror or exc}"
    if isinstance(exc, urllib.error.HTTPError):
        return f"Server returned HTTP {exc.code}."
    if isinstance(exc, urllib.error.URLError):
        return "Network unavailable or host unreachable."
    return str(exc) or "Download failed."


class _DownloadWorker(QThread):
    progress = Signal(str, int, int, float, float)
    state_changed = Signal(str, str, str)
    overall_progress = Signal(int, int)
    all_finished = Signal(bool)

    def __init__(
        self,
        specs: list[ModelSpec],
        models_dir: Path,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._specs = specs
        self._models_dir = models_dir
        self._lock = threading.Lock()
        self._cancel_all = False
        self._cancelled_models: set[str] = set()

    def cancel_all(self) -> None:
        with self._lock:
            self._cancel_all = True

    def cancel_model(self, model_id: str) -> None:
        with self._lock:
            self._cancelled_models.add(model_id)

    def _is_cancelled(self, model_id: str) -> bool:
        with self._lock:
            return self._cancel_all or model_id in self._cancelled_models

    def run(self) -> None:
        total_expected = sum(max(s.approx_bytes, 1) for s in self._specs)
        completed_bytes = 0
        all_ok = True

        for spec in self._specs:
            if self._is_cancelled(spec.model_id):
                self.state_changed.emit(spec.model_id, STATE_NOT_INSTALLED, "Cancelled")
                all_ok = False
                continue

            if is_model_installed(self._models_dir, spec):
                self.state_changed.emit(spec.model_id, STATE_INSTALLED, "")
                completed_bytes += max(spec.approx_bytes, 1)
                self.overall_progress.emit(completed_bytes, total_expected)
                continue

            ok = self._download_spec(spec, completed_bytes, total_expected)
            if ok:
                completed_bytes += max(spec.approx_bytes, 1)
                self.overall_progress.emit(completed_bytes, total_expected)
            else:
                all_ok = False

        self.all_finished.emit(all_ok)

    def _download_spec(
        self, spec: ModelSpec, base_done: int, total_expected: int
    ) -> bool:
        dest_root = local_model_dir(self._models_dir, spec)
        try:
            dest_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.state_changed.emit(spec.model_id, STATE_FAILED, _friendly_error(exc))
            return False

        self.state_changed.emit(spec.model_id, STATE_DOWNLOADING, "")
        known_total = sum(f.size for f in spec.files) or spec.approx_bytes
        spec_done = 0

        for file_spec in spec.files:
            if self._is_cancelled(spec.model_id):
                self.state_changed.emit(spec.model_id, STATE_NOT_INSTALLED, "Cancelled")
                return False

            target = dest_root / file_spec.rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_file() and self._verify_file(target, file_spec):
                spec_done += target.stat().st_size
                self.progress.emit(spec.model_id, spec_done, known_total, 0.0, 0.0)
                self.overall_progress.emit(base_done + spec_done, total_expected)
                continue

            ok, err, file_bytes = self._download_file(
                spec.model_id,
                file_spec,
                target,
                spec_done,
                known_total,
                base_done,
                total_expected,
            )
            if not ok:
                if self._is_cancelled(spec.model_id):
                    self.state_changed.emit(
                        spec.model_id, STATE_NOT_INSTALLED, "Cancelled"
                    )
                else:
                    self.state_changed.emit(spec.model_id, STATE_FAILED, err)
                return False
            spec_done += file_bytes

        self.state_changed.emit(spec.model_id, STATE_VERIFYING, "Verifying files...")
        for file_spec in spec.files:
            target = dest_root / file_spec.rel_path
            if not self._verify_file(target, file_spec):
                target.unlink(missing_ok=True)
                self.state_changed.emit(
                    spec.model_id,
                    STATE_FAILED,
                    f"Verification failed for {file_spec.rel_path}.",
                )
                return False

        self.state_changed.emit(spec.model_id, STATE_INSTALLED, "")
        return True

    def _download_file(
        self,
        model_id: str,
        file_spec: ModelFile,
        target: Path,
        spec_done_before: int,
        spec_total: int,
        base_done: int,
        total_expected: int,
    ) -> tuple[bool, str, int]:
        part = target.with_name(f"{target.name}.part")
        existing = part.stat().st_size if part.is_file() else 0
        resumable = False

        headers = {"User-Agent": "BakBak/0.1"}
        if existing > 0:
            headers["Range"] = f"bytes={existing}-"

        req = urllib.request.Request(file_spec.url, headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=30)
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and existing > 0:
                if (
                    file_spec.size > 0
                    and existing == file_spec.size
                    and self._verify_file(part, file_spec)
                ):
                    os.replace(part, target)
                    return True, "", existing
                part.unlink(missing_ok=True)
                return self._download_file(
                    model_id,
                    file_spec,
                    target,
                    spec_done_before,
                    spec_total,
                    base_done,
                    total_expected,
                )
            return False, _friendly_error(exc), 0
        except (urllib.error.URLError, OSError) as exc:
            return False, _friendly_error(exc), 0

        with resp:
            status = getattr(resp, "status", 200)
            accept_ranges = resp.headers.get("Accept-Ranges", "").lower()
            resumable = status == 206 or accept_ranges == "bytes"
            content_len = int(resp.headers.get("Content-Length") or 0)

            if status == 206:
                mode = "ab"
                file_total = (
                    existing + content_len if content_len > 0 else file_spec.size
                )
            else:
                existing = 0
                mode = "wb"
                file_total = content_len or file_spec.size

            try:
                free = shutil.disk_usage(part.parent).free
                needed = max(file_total - existing, 0)
                if needed > 0 and free < needed:
                    return False, "Not enough disk space left to finish downloading.", 0
            except OSError:
                pass

            written = existing
            t_start = time.monotonic()
            bytes_since = 0

            try:
                with open(part, mode) as out:
                    while True:
                        if self._is_cancelled(model_id):
                            if not resumable:
                                part.unlink(missing_ok=True)
                            return False, "Cancelled", written
                        chunk = resp.read(_CHUNK_BYTES)
                        if not chunk:
                            break
                        out.write(chunk)
                        written += len(chunk)
                        bytes_since += len(chunk)

                        elapsed = max(time.monotonic() - t_start, 0.05)
                        speed = bytes_since / elapsed
                        total_for_model = max(
                            spec_total, spec_done_before + file_total, 1
                        )
                        model_done = spec_done_before + written
                        remaining = max(total_for_model - model_done, 0)
                        eta = remaining / speed if speed > 1.0 else 0.0
                        self.progress.emit(
                            model_id, model_done, total_for_model, speed, eta
                        )
                        self.overall_progress.emit(
                            base_done + model_done,
                            max(total_expected, base_done + model_done),
                        )
            except OSError as exc:
                return False, _friendly_error(exc), written

        if file_spec.size > 0 and written != file_spec.size:
            part.unlink(missing_ok=True)
            return (
                False,
                f"Size mismatch for {file_spec.rel_path} (got {written}, expected {file_spec.size}).",
                written,
            )

        if not self._verify_file(part, file_spec):
            part.unlink(missing_ok=True)
            return False, f"Hash mismatch for {file_spec.rel_path}.", written

        os.replace(part, target)
        return True, "", written

    @staticmethod
    def _verify_file(path: Path, file_spec: ModelFile) -> bool:
        if not path.is_file():
            return False
        size = path.stat().st_size
        if size <= 0:
            return False
        if file_spec.size > 0 and size != file_spec.size:
            return False
        if file_spec.sha256:
            digest = hashlib.sha256()
            with open(path, "rb") as handle:
                while block := handle.read(_CHUNK_BYTES):
                    digest.update(block)
            if digest.hexdigest().lower() != file_spec.sha256.lower():
                return False
        return True


class DownloadManager(QObject):
    """Coordinates background resumable model downloads without widget dependencies."""

    progress = Signal(str, int, int, float, float)
    state_changed = Signal(str, str, str)
    overall_progress = Signal(int, int)
    finished = Signal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._worker: _DownloadWorker | None = None
        self._states: dict[str, str] = {}
        self._errors: dict[str, str] = {}

    def is_running(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def state_for(self, model_id: str, installed: bool) -> str:
        if model_id in self._states:
            return self._states[model_id]
        return STATE_INSTALLED if installed else STATE_NOT_INSTALLED

    def error_for(self, model_id: str) -> str:
        return self._errors.get(model_id, "")

    def start(self, specs: list[ModelSpec], models_dir: Path) -> None:
        if self.is_running() or not specs:
            if not specs:
                self.finished.emit(True)
            return

        for spec in specs:
            self._states[spec.model_id] = STATE_QUEUED
            self._errors.pop(spec.model_id, None)
            self.state_changed.emit(spec.model_id, STATE_QUEUED, "")

        worker = _DownloadWorker(specs, models_dir, self)
        worker.progress.connect(self.progress)
        worker.state_changed.connect(self._on_state_changed)
        worker.overall_progress.connect(self.overall_progress)
        worker.all_finished.connect(self._on_finished)
        worker.finished.connect(worker.deleteLater)
        self._worker = worker
        worker.start()

    def cancel_all(self) -> None:
        if self._worker is not None:
            self._worker.cancel_all()

    def cancel_model(self, model_id: str) -> None:
        if self._worker is not None:
            self._worker.cancel_model(model_id)

    def wait(self, timeout_ms: int = 5000) -> bool:
        if self._worker is not None:
            return self._worker.wait(timeout_ms)
        return True

    def _on_state_changed(self, model_id: str, state: str, message: str) -> None:
        self._states[model_id] = state
        if state == STATE_FAILED:
            self._errors[model_id] = message
        else:
            self._errors.pop(model_id, None)
        self.state_changed.emit(model_id, state, message)

    def _on_finished(self, all_ok: bool) -> None:
        self._worker = None
        self.finished.emit(all_ok)
