from models.backends.base import (
    AsrBackend,
    BackendRunner,
    UnsupportedLanguage,
    strip_special_tags,
)
from models.backends.hima_backend import HimaBackend
from models.backends.onnx_asr_backend import OnnxAsrBackend
from models.backends.sherpa_backend import SherpaBackend
from models.backends.whisper_backend import WhisperBackend
from schemas.models import RegistryEntry

__all__ = [
    "AsrBackend",
    "BackendRunner",
    "HimaBackend",
    "OnnxAsrBackend",
    "SherpaBackend",
    "UnsupportedLanguage",
    "WhisperBackend",
    "create_backend",
    "strip_special_tags",
]


def create_backend(entry: RegistryEntry) -> BackendRunner:
    if entry.backend == "whisper":
        return BackendRunner(WhisperBackend(entry), entry, pad_min_seconds=0.0)
    if entry.backend == "hima":
        return BackendRunner(HimaBackend(entry), entry, pad_min_seconds=1.0)
    if entry.backend == "sherpa":
        return BackendRunner(SherpaBackend(entry), entry, pad_min_seconds=0.5)
    if entry.backend == "onnx_asr":
        return BackendRunner(OnnxAsrBackend(entry), entry, pad_min_seconds=0.5)
    raise ValueError(f"Unsupported backend {entry.backend!r} for {entry.id}")
