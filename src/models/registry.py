import json
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from schemas.models import (
    CommercialUse,
    ModelCategory,
    ModelMode,
    ModelStatus,
    RamSource,
    RegistryEntry,
    RegistryFile,
    RegistrySource,
)
from system.paths import registry_path

DEFAULT_REGISTRY_PATH = registry_path()

_VALID_CATEGORIES = {"transcription", "formatter", "component"}
_VALID_STATUSES = {"verified", "experimental", "unavailable"}
_VALID_MODES = {"offline", "streaming"}
_VALID_RAM_SOURCES = {"measured", "estimated", "unknown"}
_LEGACY_MODEL_IDS: dict[str, str] = {
    "hima": "hima-asr-onnx-int8",
    "detector": "language-detector",
    "s1-mini": "s1-mini",
}


def _require_dict(obj: object, ctx: str) -> dict[str, object]:
    if not isinstance(obj, dict):
        raise TypeError(f"{ctx}: expected object")
    return cast(dict[str, object], obj)


def _require_str(d: dict[str, object], key: str, ctx: str) -> str:
    val = d.get(key)
    if not isinstance(val, str):
        raise TypeError(f"{ctx}.{key}: expected string")
    return val


def _require_int(d: dict[str, object], key: str, ctx: str) -> int:
    val = d.get(key)
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{ctx}.{key}: expected integer")
    return val


def _optional_int(d: dict[str, object], key: str, ctx: str) -> int | None:
    val = d.get(key)
    if val is None:
        return None
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{ctx}.{key}: expected integer or null")
    return val


def _optional_str(d: dict[str, object], key: str, ctx: str) -> str:
    val = d.get(key, "")
    if not isinstance(val, str):
        raise TypeError(f"{ctx}.{key}: expected string")
    return val


def _require_num(d: dict[str, object], key: str, ctx: str) -> float:
    val = d.get(key)
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise TypeError(f"{ctx}.{key}: expected number")
    return float(val)


def _require_bool(d: dict[str, object], key: str, ctx: str) -> bool:
    val = d.get(key)
    if not isinstance(val, bool):
        raise TypeError(f"{ctx}.{key}: expected boolean")
    return val


def _require_str_list(d: dict[str, object], key: str, ctx: str) -> tuple[str, ...]:
    val = d.get(key)
    if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
        raise ValueError(f"{ctx}.{key}: expected list of strings")
    return tuple(cast(list[str], val))


def _parse_source(raw: object, ctx: str) -> RegistrySource:
    d = _require_dict(raw, ctx)
    return RegistrySource(
        host=_require_str(d, "host", ctx),
        repo=_require_str(d, "repo", ctx),
        revision=_require_str(d, "revision", ctx),
    )


def _parse_files(raw: object, ctx: str) -> tuple[RegistryFile, ...]:
    if not isinstance(raw, list):
        raise TypeError(f"{ctx}: expected list")
    files: list[RegistryFile] = []
    for idx, item in enumerate(raw):
        f_ctx = f"{ctx}[{idx}]"
        d = _require_dict(item, f_ctx)
        files.append(
            RegistryFile(
                path=_require_str(d, "path", f_ctx),
                size=_require_int(d, "size", f_ctx),
                sha256=_require_str(d, "sha256", f_ctx),
            )
        )
    return tuple(files)


def _parse_commercial(val: object, ctx: str) -> CommercialUse:
    if isinstance(val, bool):
        return val
    if val == "unknown":
        return "unknown"
    raise ValueError(f"{ctx}.commercial_use: expected bool or 'unknown'")


def _parse_entry(raw: object, idx: int) -> RegistryEntry:
    ctx = f"registry[{idx}]"
    d = _require_dict(raw, ctx)
    category = _require_str(d, "category", ctx)
    if category not in _VALID_CATEGORIES:
        raise ValueError(f"{ctx}.category: invalid {category!r}")
    status = _require_str(d, "status", ctx)
    if status not in _VALID_STATUSES:
        raise ValueError(f"{ctx}.status: invalid {status!r}")
    ram_source = _require_str(d, "ram_source", ctx)
    if ram_source not in _VALID_RAM_SOURCES:
        raise ValueError(f"{ctx}.ram_source: invalid {ram_source!r}")
    modes = _require_str_list(d, "modes", ctx)
    for mode in modes:
        if mode not in _VALID_MODES:
            raise ValueError(f"{ctx}.modes: invalid {mode!r}")
    files = _parse_files(d.get("files"), f"{ctx}.files")
    total_bytes = _require_int(d, "total_bytes", ctx)
    if total_bytes != sum(f.size for f in files):
        raise ValueError(f"{ctx}.total_bytes: does not match sum of file sizes")
    return RegistryEntry(
        id=_require_str(d, "id", ctx),
        name=_require_str(d, "name", ctx),
        vendor=_require_str(d, "vendor", ctx),
        family=_require_str(d, "family", ctx),
        category=cast(ModelCategory, category),
        description=_require_str(d, "description", ctx),
        source=_parse_source(d.get("source"), f"{ctx}.source"),
        files=files,
        total_bytes=total_bytes,
        backend=_require_str(d, "backend", ctx),
        precision=_require_str(d, "precision", ctx),
        params_m=_require_num(d, "params_m", ctx),
        languages=_require_str_list(d, "languages", ctx),
        modes=cast(tuple[ModelMode, ...], modes),
        license=_require_str(d, "license", ctx),
        commercial_use=_parse_commercial(d.get("commercial_use"), ctx),
        gated=_require_bool(d, "gated", ctx),
        est_ram_mb=_optional_int(d, "est_ram_mb", ctx),
        ram_source=cast(RamSource, ram_source),
        cpu_ok=_require_bool(d, "cpu_ok", ctx),
        gpu_required=_require_bool(d, "gpu_required", ctx),
        live_preview=_require_bool(d, "live_preview", ctx),
        max_audio_seconds=_require_int(d, "max_audio_seconds", ctx),
        needs_language_hint=_require_bool(d, "needs_language_hint", ctx),
        status=cast(ModelStatus, status),
        unavailable_reason=_require_str(d, "unavailable_reason", ctx),
        notes=_require_str(d, "notes", ctx),
        info_url=_require_str(d, "info_url", ctx),
        publisher=_optional_str(d, "publisher", ctx),
        original_repo=_optional_str(d, "original_repo", ctx),
        runtime_label=_optional_str(d, "runtime_label", ctx),
        format_label=_optional_str(d, "format_label", ctx),
    )


def validate_registry_data(raw: object) -> list[RegistryEntry]:
    if not isinstance(raw, list):
        raise TypeError("registry root must be a JSON array")
    entries: list[RegistryEntry] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(raw):
        entry = _parse_entry(item, idx)
        if entry.id in seen_ids:
            raise ValueError(f"duplicate model id: {entry.id!r}")
        seen_ids.add(entry.id)
        entries.append(entry)
    return entries


def load_registry(path: Path | None = None) -> list[RegistryEntry]:
    target = path or DEFAULT_REGISTRY_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    return validate_registry_data(data)


def index_registry(entries: Sequence[RegistryEntry]) -> dict[str, RegistryEntry]:
    return {entry.id: entry for entry in entries}


def get_entry(entries: Sequence[RegistryEntry], model_id: str) -> RegistryEntry | None:
    for entry in entries:
        if entry.id == model_id:
            return entry
    return None


def resolve_registry_id(
    model_id: str,
    whisper_model: str = "small.en",
    clear_file: str = "clear-studio.onnx",
) -> str:
    if model_id == "whisper":
        return f"whisper-{whisper_model}"
    if model_id == "clear":
        return clear_file.removesuffix(".onnx")
    return _LEGACY_MODEL_IDS.get(model_id, model_id)


def resolve_registry_entry(
    entries: Sequence[RegistryEntry],
    model_id: str,
    whisper_model: str = "small.en",
    clear_file: str = "clear-studio.onnx",
) -> RegistryEntry | None:
    target_id = resolve_registry_id(model_id, whisper_model, clear_file)
    found = get_entry(entries, target_id)
    if found is not None:
        return found
    if model_id == "clear":
        return next(
            (
                entry
                for entry in entries
                if any(file.path == clear_file for file in entry.files)
            ),
            None,
        )
    return None


def match_entry_by_spec(
    entries: Sequence[RegistryEntry],
    model_id: str,
    repo: str,
    file_paths: Sequence[str],
) -> RegistryEntry | None:
    direct = get_entry(entries, model_id)
    if direct is not None:
        return direct
    mapped_id = _LEGACY_MODEL_IDS.get(model_id)
    if mapped_id is not None:
        mapped = get_entry(entries, mapped_id)
        if mapped is not None:
            return mapped
    expected_paths = sorted(file_paths)
    for entry in entries:
        if entry.source.repo == repo and (
            sorted(file.path for file in entry.files) == expected_paths
        ):
            return entry
    return None
