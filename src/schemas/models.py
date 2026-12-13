from dataclasses import dataclass
from typing import Literal

ModelCategory = Literal["transcription", "formatter", "component"]
ModelStatus = Literal["verified", "experimental", "unavailable"]
ModelMode = Literal["offline", "streaming"]
RamSource = Literal["measured", "estimated", "unknown"]
CommercialUse = Literal[True, False, "unknown"]


@dataclass(frozen=True)
class RegistrySource:
    host: str
    repo: str
    revision: str


@dataclass(frozen=True)
class RegistryFile:
    path: str
    size: int
    sha256: str


@dataclass(frozen=True)
class RegistryEntry:
    id: str
    name: str
    vendor: str
    family: str
    category: ModelCategory
    description: str
    source: RegistrySource
    files: tuple[RegistryFile, ...]
    total_bytes: int
    backend: str
    precision: str
    params_m: float
    languages: tuple[str, ...]
    modes: tuple[ModelMode, ...]
    license: str
    commercial_use: CommercialUse
    gated: bool
    est_ram_mb: int | None
    ram_source: RamSource
    cpu_ok: bool
    gpu_required: bool
    live_preview: bool
    max_audio_seconds: int
    needs_language_hint: bool
    status: ModelStatus
    unavailable_reason: str
    notes: str
    info_url: str
    publisher: str = ""
    original_repo: str = ""
    runtime_label: str = ""
    format_label: str = ""
