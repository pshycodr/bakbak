from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from models.lazy import release_memory
from schemas.models import RegistryEntry


def _find_file(model_dir: Path, *patterns: str) -> str:
    for pattern in patterns:
        matches = sorted(model_dir.rglob(pattern))
        if matches:
            return str(matches[0])
    raise FileNotFoundError(f"Missing file matching {patterns} in {model_dir}")


def _find_dir(model_dir: Path, *names: str) -> str:
    for name in names:
        candidate = model_dir / name
        if candidate.is_dir():
            return str(candidate)
    return str(model_dir)


def _create_recognizer(sherpa_onnx: Any, entry: RegistryEntry, model_dir: Path) -> Any:
    cls = sherpa_onnx.OfflineRecognizer
    fid = entry.id
    if fid in (
        "parakeet-tdt-0.6b-v2",
        "parakeet-tdt-0.6b-v3",
        "parakeet-unified-en-0.6b",
    ):
        return cls.from_transducer(
            encoder=_find_file(model_dir, "encoder*.onnx"),
            decoder=_find_file(model_dir, "decoder*.onnx"),
            joiner=_find_file(model_dir, "joiner*.onnx"),
            tokens=_find_file(model_dir, "tokens.txt"),
            num_threads=4,
            model_type="nemo_transducer",
        )
    if fid == "parakeet-tdt_ctc-110m":
        return cls.from_nemo_ctc(
            model=_find_file(model_dir, "model*.onnx"),
            tokens=_find_file(model_dir, "tokens.txt"),
            num_threads=4,
        )
    if fid == "canary-180m-flash":
        return cls.from_nemo_canary(
            encoder=_find_file(model_dir, "encoder*.onnx"),
            decoder=_find_file(model_dir, "decoder*.onnx"),
            tokens=_find_file(model_dir, "tokens.txt"),
            src_lang="en",
            tgt_lang="en",
            num_threads=4,
        )
    if fid == "sensevoice-small":
        return cls.from_sense_voice(
            model=_find_file(model_dir, "model*.onnx"),
            tokens=_find_file(model_dir, "tokens.txt"),
            num_threads=4,
            use_itn=True,
        )
    if fid == "qwen3-asr-0.6b":
        return cls.from_qwen3_asr(
            conv_frontend=_find_file(
                model_dir, "*conv*frontend*.onnx", "*frontend*.onnx"
            ),
            encoder=_find_file(model_dir, "*encoder*.onnx"),
            decoder=_find_file(model_dir, "*decoder*.onnx"),
            tokenizer=_find_dir(model_dir, "tokenizer"),
            num_threads=4,
        )
    if fid == "fun-asr-nano":
        return cls.from_funasr_nano(
            encoder_adaptor=_find_file(
                model_dir, "*encoder*adaptor*.onnx", "*encoder*.onnx"
            ),
            llm=_find_file(model_dir, "*llm*.onnx"),
            embedding=_find_file(model_dir, "*embedding*.onnx"),
            tokenizer=_find_dir(model_dir, "Qwen3-0.6B", "tokenizer"),
            num_threads=4,
        )
    if fid == "cohere-transcribe-03-2026":
        return cls.from_cohere_transcribe(
            encoder=_find_file(model_dir, "*encoder*.onnx"),
            decoder=_find_file(model_dir, "*decoder*.onnx"),
            tokens=_find_file(model_dir, "tokens.txt"),
            num_threads=4,
            language="en",
        )
    raise ValueError(f"Unsupported sherpa model id: {fid}")


class SherpaBackend:
    def __init__(self, entry: RegistryEntry) -> None:
        self._entry = entry
        self._recognizer: Any = None

    def load(self, model_dir: Path, settings: object) -> None:
        del settings
        import sherpa_onnx

        self._recognizer = _create_recognizer(sherpa_onnx, self._entry, model_dir)

    def transcribe_array(
        self, audio_16k: NDArray[np.float32], language: str | None = None
    ) -> str:
        del language
        if self._recognizer is None:
            raise RuntimeError(f"{self._entry.id} is not loaded")
        if audio_16k.size == 0:
            return ""
        stream = self._recognizer.create_stream()
        stream.accept_waveform(16_000, audio_16k.astype(np.float32, copy=False))
        self._recognizer.decode_stream(stream)
        return str(stream.result.text).strip()

    def release(self) -> None:
        if self._recognizer is not None:
            self._recognizer = None
            release_memory()

    def supports(self, language: str) -> bool:
        return language in self._entry.languages
