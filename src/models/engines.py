import os
import tempfile

import numpy as np
import soundfile as sf


class WhisperEngine:
    def __init__(self, model) -> None:
        self._model = model

    def unload(self) -> None:
        if self._model is not None:
            inner = getattr(self._model, "model", None)
            if inner is not None and hasattr(inner, "unload_model"):
                inner.unload_model()
            self._model = None

    def transcribe(self, path: str, language: str) -> str:
        segments, _ = self._model.transcribe(path, language=language)
        return " ".join(s.text.strip() for s in segments).strip()

    def transcribe_array(self, audio_16k: np.ndarray, language: str) -> str:
        if audio_16k.size == 0:
            return ""
        segments, _ = self._model.transcribe(
            audio_16k.astype(np.float32, copy=False), language=language
        )
        return " ".join(s.text.strip() for s in segments).strip()


class HimaEngine:
    def __init__(self, model, style: str = "mixed") -> None:
        self._model = model
        self._style = style

    def unload(self) -> None:
        self._model = None

    def transcribe(self, path: str, language: str) -> str:
        result = self._model.transcribe(path, language=language, style=self._style)
        return str(result).strip()

    def transcribe_array(self, audio_16k: np.ndarray, language: str) -> str:
        if audio_16k.size == 0:
            return ""
        if audio_16k.size < 16_000:
            audio_16k = np.pad(audio_16k, (0, 16_000 - audio_16k.size))
        fd, path = tempfile.mkstemp(suffix=".wav", prefix="hima_")
        os.close(fd)
        try:
            sf.write(path, audio_16k, 16_000, subtype="PCM_16")
            return self.transcribe(path, language)
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
