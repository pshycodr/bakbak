from collections.abc import Sequence
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from models.catalog import ModelSpec
from models.download.manager import AsyncDownloadManager
from models.registry import load_registry, match_entry_by_spec
from schemas.models import RegistryEntry, RegistryFile, RegistrySource


def _spec_to_entry(spec: ModelSpec) -> RegistryEntry:
    files = tuple(
        RegistryFile(
            path=model_file.rel_path,
            size=int(model_file.size),
            sha256=str(model_file.sha256 or ""),
        )
        for model_file in spec.files
    )
    return RegistryEntry(
        id=str(spec.model_id),
        name=str(spec.title),
        vendor="HuggingFace",
        family=str(spec.model_id),
        category="transcription" if spec.is_engine else "component",
        description=str(spec.subtitle),
        source=RegistrySource("huggingface", str(spec.repo), str(spec.revision)),
        files=files,
        total_bytes=sum(model_file.size for model_file in files),
        backend="whisper",
        precision="int8",
        params_m=0.0,
        languages=("en",),
        modes=("offline",),
        license=str(spec.licence_name),
        commercial_use=True,
        gated=False,
        est_ram_mb=500,
        ram_source="estimated",
        cpu_ok=True,
        gpu_required=False,
        live_preview=True,
        max_audio_seconds=30,
        needs_language_hint=False,
        status="verified",
        unavailable_reason="",
        notes="",
        info_url=str(spec.licence_url),
    )


def _resolve_entries(
    specs: Sequence[RegistryEntry | ModelSpec],
) -> list[RegistryEntry]:
    if not any(not isinstance(item, RegistryEntry) for item in specs):
        return [item for item in specs if isinstance(item, RegistryEntry)]
    registry = load_registry()
    resolved: list[RegistryEntry] = []
    for item in specs:
        if isinstance(item, RegistryEntry):
            resolved.append(item)
            continue
        matched = match_entry_by_spec(
            registry,
            item.model_id,
            item.repo,
            [model_file.rel_path for model_file in item.files],
        )
        resolved.append(matched if matched is not None else _spec_to_entry(item))
    return resolved


class DownloadManager(AsyncDownloadManager):
    overall_progress = Signal(object, object)
    finished = Signal(bool, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(Path.home() / ".cache" / "huggingface", parent=parent)
        self._had_failure = False
        self._last_error = ""
        self._progress_by_id: dict[str, tuple[int, int]] = {}
        self.progress.connect(self._on_child_progress)
        self.state_changed.connect(self._on_child_state)
        self.queue_finished.connect(self._on_child_finished)

    def is_running(self) -> bool:
        return bool(self._active or self._queue)

    def state_for(self, model_id: str, installed: bool) -> str:
        if model_id in self._states:
            return self._states[model_id]
        return "installed" if installed else "not_installed"

    def error_for(self, model_id: str) -> str:
        return self.error_of(model_id)

    def start(
        self,
        specs: Sequence[RegistryEntry | ModelSpec],
        models_dir: Path,
    ) -> None:
        self.set_models_dir(models_dir)
        self._had_failure = False
        self._last_error = ""
        entries = _resolve_entries(specs)
        self._progress_by_id = {entry.id: (0, entry.total_bytes) for entry in entries}
        if not entries:
            self.finished.emit(True, "")
            return
        for entry in entries:
            self.enqueue(entry)
        if not self._active and not self._queue:
            self.queue_finished.emit()

    def wait(self, timeout_ms: int = 0) -> bool:
        del timeout_ms
        return True

    def _emit_overall_progress(self) -> None:
        done_sum = sum(pair[0] for pair in self._progress_by_id.values())
        total_sum = sum(pair[1] for pair in self._progress_by_id.values())
        self.overall_progress.emit(done_sum, total_sum)

    def _on_child_progress(
        self, model_id: str, done: int, total: int, speed: float, eta: int
    ) -> None:
        del speed, eta
        _, prev_total = self._progress_by_id.get(model_id, (0, 0))
        self._progress_by_id[model_id] = (done, max(prev_total, total))
        self._emit_overall_progress()

    def _on_child_state(self, model_id: str, state: str, message: str) -> None:
        if state == "installed" and model_id in self._progress_by_id:
            _, prev_total = self._progress_by_id[model_id]
            self._progress_by_id[model_id] = (prev_total, prev_total)
            self._emit_overall_progress()
        if state == "failed":
            self._had_failure = True
            self._last_error = message

    def _on_child_finished(self) -> None:
        self.finished.emit(not self._had_failure, self._last_error)
