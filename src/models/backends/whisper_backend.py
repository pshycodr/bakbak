from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from models.engines import WhisperEngine
from models.lazy import release_memory
from schemas.models import RegistryEntry


class WhisperBackend:
    def __init__(self, entry: RegistryEntry) -> None:
        self._entry = entry
        self._engine: WhisperEngine | None = None

    def load(self, model_dir: Path, settings: object) -> None:
        del settings
        from faster_whisper import WhisperModel

        model = WhisperModel(
            str(model_dir),
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            local_files_only=True,
        )
        self._engine = WhisperEngine(model)

    def transcribe_array(
        self,
        audio_16k: NDArray[np.float32],
        language: str | None = None,
        *,
        temperature: float | tuple[float, ...] | None = None,
    ) -> str:
        if self._engine is None:
            raise RuntimeError(f"{self._entry.id} is not loaded")
        lang = language or "en"
        return self._engine.transcribe_array(audio_16k, lang, temperature=temperature)

    def release(self) -> None:
        if self._engine is not None:
            self._engine.unload()
            self._engine = None
            release_memory()

    def supports(self, language: str) -> bool:
        return language in self._entry.languages
