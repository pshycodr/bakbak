from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigValidation:
    valid: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    effective_english_engine: str
    english_engine_locked: bool
    detector_required: bool
    cleaner_required: bool
    formatter_required: bool
    required_models: tuple[str, ...]


def validate_config(
    *,
    whisper_enabled: bool,
    hima_enabled: bool,
    english_engine: str,
    cleaner_enabled: bool,
    formatter_enabled: bool,
) -> ConfigValidation:
    """Validate engine and pipeline settings and return the required model IDs."""
    errors: list[str] = []
    warnings: list[str] = []

    if not whisper_enabled and not hima_enabled:
        errors.append("Enable at least one speech engine (Whisper or Hima ASR).")

    if whisper_enabled and not hima_enabled:
        effective_english = "whisper"
        english_locked = True
    elif hima_enabled and not whisper_enabled:
        effective_english = "hima"
        english_locked = True
    else:
        effective_english = (
            english_engine if english_engine in ("whisper", "hima") else "whisper"
        )
        english_locked = False

    if not hima_enabled:
        warnings.append(
            "Hima ASR is disabled. Hindi, Bengali, and other Indian languages will not work."
        )

    detector_required = whisper_enabled and hima_enabled
    cleaner_required = cleaner_enabled
    formatter_required = (
        formatter_enabled and whisper_enabled and effective_english == "whisper"
    )

    required: list[str] = []
    if whisper_enabled:
        required.append("whisper")
    if hima_enabled:
        required.append("hima")
    if detector_required:
        required.append("detector")
    if cleaner_required:
        required.append("clear")
    if formatter_required:
        required.append("s1-mini")

    return ConfigValidation(
        valid=len(errors) == 0,
        errors=tuple(errors),
        warnings=tuple(warnings),
        effective_english_engine=effective_english,
        english_engine_locked=english_locked,
        detector_required=detector_required,
        cleaner_required=cleaner_required,
        formatter_required=formatter_required,
        required_models=tuple(required),
    )
