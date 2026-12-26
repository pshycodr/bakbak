from pathlib import Path

from models.download.storage import detect_hf_cache, is_entry_installed
from models.registry import index_registry, load_registry
from schemas.models import RegistryEntry
from ui.onboarding.constants.languages import (
    LANGUAGE_OPTIONS,
    MODEL_ID_TO_REGISTRY,
)

_BYTES_PER_MB = 1024 * 1024
_GB_THRESHOLD_MB = 1000.0
_KEY_DISPLAY_MAP: dict[str, str] = {
    "ctrl": "Ctrl",
    "alt": "Alt",
    "shift": "Shift",
    "super": "Super",
    "meta": "Meta",
    "space": "Space",
    "esc": "Esc",
    "escape": "Esc",
}


def format_size_mb_gb(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "0 MB"
    megabytes = num_bytes / _BYTES_PER_MB
    if megabytes >= _GB_THRESHOLD_MB:
        return f"{megabytes / 1024.0:.1f} GB"
    return f"{round(megabytes)} MB"


def format_speed_mb_s(bytes_per_sec: float) -> str:
    if bytes_per_sec <= 0:
        return "0 MB/s"
    return f"{bytes_per_sec / _BYTES_PER_MB:.1f} MB/s"


def format_hotkey_label(hotkey: str) -> str:
    parts = [part.strip() for part in hotkey.split("+") if part.strip()]
    if not parts:
        return "Ctrl + Alt + Space"
    formatted = [
        _KEY_DISPLAY_MAP.get(part.lower(), part.capitalize()) for part in parts
    ]
    return " + ".join(formatted)


def contract_home_path(path: Path | str) -> str:
    text = str(Path(path).expanduser())
    home = str(Path.home())
    if text == home:
        return "~"
    if text.startswith(home + "/"):
        return "~" + text[len(home) :]
    return text


def ordered_selected_languages(selected: set[str]) -> list[str]:
    return [opt.code for opt in LANGUAGE_OPTIONS if opt.code in selected]


def load_onboarding_registry() -> dict[str, RegistryEntry]:
    indexed = index_registry(load_registry())
    result: dict[str, RegistryEntry] = {}
    for short_id, reg_id in MODEL_ID_TO_REGISTRY.items():
        if reg_id in indexed:
            result[short_id] = indexed[reg_id]
    return result


def resolve_required_entries(
    required_short_ids: tuple[str, ...],
    registry_map: dict[str, RegistryEntry],
) -> list[RegistryEntry]:
    return [
        registry_map[short_id]
        for short_id in required_short_ids
        if short_id in registry_map
    ]


def is_model_in_dir(models_dir: Path, entry: RegistryEntry) -> bool:
    return (
        is_entry_installed(models_dir, entry)
        or detect_hf_cache(entry, [models_dir]) is not None
    )


def missing_required_entries(
    models_dir: Path,
    required_short_ids: tuple[str, ...],
    registry_map: dict[str, RegistryEntry],
) -> list[RegistryEntry]:
    required = resolve_required_entries(required_short_ids, registry_map)
    return [entry for entry in required if not is_model_in_dir(models_dir, entry)]
