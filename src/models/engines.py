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
        if self._model is not None:
            self._model.enc = None
            self._model.dec = None
            self._model = None

    def transcribe(self, path: str, language: str | None) -> str:
        from faster_whisper import decode_audio

        audio = decode_audio(path, sampling_rate=16_000, split_stereo=False)
        assert isinstance(audio, np.ndarray)
        return self.transcribe_array(audio.astype(np.float32), language)

    def transcribe_array(
        self,
        audio_16k: np.ndarray,
        language: str | None,
        temperature: float | tuple[float, ...] | None = None,
    ) -> str:
        del temperature
        if audio_16k.size == 0:
            return ""
        from audio.vad import split_chunks_16k

        samples = audio_16k.astype(np.float32, copy=False)
        chunks = (
            split_chunks_16k(samples, max_seconds=30.0)
            if samples.size > 30 * 16_000
            else [samples]
        )
        hima_lang = None if language in (None, "", "auto") else language
        parts: list[str] = []
        for chunk in chunks:
            if chunk.size < 16_000:
                chunk = np.pad(chunk, (0, 16_000 - chunk.size))
            out = self._model.transcribe(
                chunk, language=hima_lang, style=self._style, sampling_rate=16_000
            )
            text = str(out).strip()
            if text:
                parts.append(text)
        return " ".join(parts).strip()
