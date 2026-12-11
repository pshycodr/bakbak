from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from models.lazy import release_memory
from schemas.models import RegistryEntry


class OnnxAsrBackend:
    def __init__(self, entry: RegistryEntry) -> None:
        self._entry = entry
        self._model: Any = None

    def load(self, model_dir: Path, settings: object) -> None:
        del settings
        import onnx_asr
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        model_name = (
            "nemo-canary-1b-v2" if self._entry.id == "canary-1b-v2" else self._entry.id
        )
        self._model = onnx_asr.load_model(
            model_name,
            str(model_dir),
            quantization="int8",
            sess_options=opts,
        )

    def transcribe_array(
        self, audio_16k: NDArray[np.float32], language: str | None = None
    ) -> str:
        if self._model is None:
            raise RuntimeError(f"{self._entry.id} is not loaded")
        if audio_16k.size == 0:
            return ""
        lang = language or "en"
        result = self._model.recognize(
            audio_16k.astype(np.float32, copy=False),
            sample_rate=16_000,
            language=lang,
        )
        return str(result).strip()

    def release(self) -> None:
        if self._model is not None:
            self._model = None
            release_memory()

    def supports(self, language: str) -> bool:
        return language in self._entry.languages
