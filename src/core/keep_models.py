"""Pure helpers for mapping Labs keep-in-memory slots to active pipeline models."""

from typing import Any

from constants.config import FORMATTER_MODEL
from constants.validation import validate_config


def active_pipeline_slots(config_data: dict[str, Any]) -> dict[str, bool]:
    """Return which logical pipeline slots are currently active for ``config_data``."""
    engines = config_data.get("engines", {})
    pipeline = config_data.get("pipeline", {})
    whisper_enabled = bool(engines.get("whisper_enabled", True))
    hima_enabled = bool(engines.get("hima_enabled", True))
    english_engine = str(engines.get("english_engine", "whisper"))
    cleaner_enabled = bool(pipeline.get("cleaner_enabled", True))
    formatter_enabled = bool(
        pipeline.get("formatter_enabled", config_data.get("enable_formatter", True))
    )

    val = validate_config(
        whisper_enabled=whisper_enabled,
        hima_enabled=hima_enabled,
        english_engine=english_engine,
        cleaner_enabled=cleaner_enabled,
        formatter_enabled=formatter_enabled,
    )
    return {
        "cleaner": val.cleaner_required,
        "detector": val.detector_required,
        "english": whisper_enabled and val.effective_english_engine == "whisper",
        "indian": hima_enabled,
        "formatter": val.formatter_required,
    }


def effective_kept_slots(
    *,
    enabled: bool,
    selected_slots: tuple[str, ...] | list[str],
    active_slots: dict[str, bool],
) -> frozenset[str]:
    """Return only the slots that are both user-selected and active in the pipeline."""
    if not enabled:
        return frozenset()
    return frozenset(slot for slot in selected_slots if active_slots.get(slot, False))


def slot_model_label(slot: str, config_data: dict[str, Any]) -> str:
    """Return the live model identifier currently assigned to a logical slot."""
    roles = config_data.get("roles", {})
    if slot == "english":
        model_id = str(roles.get("english", "")).strip()
        if model_id:
            return model_id
        return f"whisper-{config_data.get('whisper_model', 'small.en')}"
    if slot == "indian":
        return str(roles.get("indian", "")).strip() or "hima-asr-onnx-int8"
    if slot == "cleaner":
        return str(config_data.get("clear_file", "clear-natural.onnx"))
    if slot == "detector":
        return "whisper-base"
    if slot == "formatter":
        return FORMATTER_MODEL
    return ""
