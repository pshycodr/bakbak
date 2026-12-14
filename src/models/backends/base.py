import re
from pathlib import Path
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from schemas.models import RegistryEntry

_TAG_RE = re.compile(r"<\|[^|>]*\|>")
_WHITESPACE_RE = re.compile(r"\s+")


class UnsupportedLanguage(ValueError):
    pass


class AsrBackend(Protocol):
    def load(self, model_dir: Path, settings: object) -> None: ...

    def transcribe_array(
        self, audio_16k: NDArray[np.float32], language: str | None = None
    ) -> str: ...

    def release(self) -> None: ...

    def supports(self, language: str) -> bool: ...


def strip_special_tags(text: str) -> str:
    cleaned = _TAG_RE.sub(" ", text)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


class BackendRunner:
    def __init__(
        self,
        backend: AsrBackend,
        entry: RegistryEntry,
        *,
        pad_min_seconds: float = 1.0,
    ) -> None:
        self._backend = backend
        self._entry = entry
        self._pad_min_samples = int(pad_min_seconds * 16_000)

    def load(self, model_dir: Path, settings: object) -> None:
        self._backend.load(model_dir, settings)

    def release(self) -> None:
        self._backend.release()

    def unload(self) -> None:
        self.release()

    @property
    def live_preview(self) -> bool:
        return self._entry.live_preview

    def supports(self, language: str) -> bool:
        return self._backend.supports(language)

    def transcribe(self, path: str, language: str | None = None) -> str:
        from faster_whisper import decode_audio

        audio = decode_audio(path, sampling_rate=16_000, split_stereo=False)
        assert isinstance(audio, np.ndarray)
        return self.transcribe_array(audio, language)

    def transcribe_array(
        self,
        audio_16k: NDArray[np.float32],
        language: str | None = None,
        *,
        temperature: float | tuple[float, ...] | None = None,
    ) -> str:
        del temperature
        if (
            self._entry.needs_language_hint
            and language not in (None, "", "auto")
            and not self._backend.supports(str(language))
        ):
            raise UnsupportedLanguage(f"{self._entry.id} does not support {language!r}")
        if audio_16k.size == 0:
            return ""
        samples = audio_16k.astype(np.float32, copy=False)
        max_samples = self._entry.max_audio_seconds * 16_000
        if max_samples > 0 and samples.size > max_samples:
            from audio.vad import split_chunks_16k

            chunks = split_chunks_16k(
                samples, max_seconds=float(self._entry.max_audio_seconds)
            )
        else:
            chunks = [samples]

        parts: list[str] = []
        for chunk in chunks:
            if 0 < chunk.size < self._pad_min_samples:
                chunk = np.pad(chunk, (0, self._pad_min_samples - chunk.size))
            raw = self._backend.transcribe_array(chunk, language)
            text = strip_special_tags(raw)
            if text:
                parts.append(text)
        return " ".join(parts).strip()
