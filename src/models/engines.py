import numpy as np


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

    def transcribe_array(
        self,
        audio_16k: np.ndarray,
        language: str,
        temperature: float | tuple[float, ...] | None = None,
    ) -> str:
        if audio_16k.size == 0:
            return ""
        kwargs: dict[str, object] = {"language": language}
        if temperature is not None:
            kwargs["temperature"] = temperature
        segments, _ = self._model.transcribe(
            audio_16k.astype(np.float32, copy=False), **kwargs
        )
        return " ".join(s.text.strip() for s in segments).strip()


class HimaEngine:
    def __init__(self, model, style: str = "mixed") -> None:
        self._model = model
        self._style = style

    def unload(self) -> None:
        self._model = None

    def transcribe(self, path: str, language: str) -> str:
        import torch

        with torch.inference_mode():
            result = self._model.transcribe(path, language=language, style=self._style)
        return str(result).strip()

    def transcribe_array(
        self,
        audio_16k: np.ndarray,
        language: str,
        temperature: float | tuple[float, ...] | None = None,
    ) -> str:
        del temperature
        if audio_16k.size == 0:
            return ""
        if audio_16k.size < 16_000:
            audio_16k = np.pad(audio_16k, (0, 16_000 - audio_16k.size))
        import torch

        with torch.inference_mode():
            result = self._model.transcribe(
                audio_16k.astype(np.float32, copy=False),
                language=language,
                style=self._style,
                sampling_rate=16_000,
            )
        return str(result).strip()
