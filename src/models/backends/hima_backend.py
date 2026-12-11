from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from models.engines import HimaEngine
from models.lazy import release_memory
from schemas.models import RegistryEntry


class HimaBackend:
    def __init__(self, entry: RegistryEntry) -> None:
        self._entry = entry
        self._engine: HimaEngine | None = None

    def load(self, model_dir: Path, settings: object) -> None:
        del settings
        from models.hima_onnx import HimaONNX

        model = HimaONNX(str(model_dir), precision="int8", threads=4)
        self._engine = HimaEngine(model)

    def transcribe_array(
        self, audio_16k: NDArray[np.float32], language: str | None = None
    ) -> str:
        if self._engine is None:
            raise RuntimeError(f"{self._entry.id} is not loaded")
        return self._engine.transcribe_array(audio_16k, language)

    def release(self) -> None:
        if self._engine is not None:
            self._engine.unload()
            self._engine = None
            release_memory()

    def supports(self, language: str) -> bool:
        return language in self._entry.languages
