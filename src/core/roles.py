from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal

from models.catalog import ModelNotInstalledError
from schemas.models import RegistryEntry

INDIAN_LANGUAGES = frozenset(
    {"hi", "bn", "as", "gu", "kn", "ml", "mr", "or", "pa", "ta", "te"}
)

RoleName = Literal["english", "indian", "other"]


class NoModelInstalledError(ModelNotInstalledError):
    def __init__(self, language: str) -> None:
        self.language = language
        super().__init__(f"No model installed for {language}")


def role_for_language(language: str) -> RoleName:
    norm = (language or "").strip().lower()
    if norm == "en":
        return "english"
    if norm in INDIAN_LANGUAGES:
        return "indian"
    return "other"


def _entry_map(entries: Sequence[RegistryEntry]) -> dict[str, RegistryEntry]:
    return {entry.id: entry for entry in entries}


def resolve_model_for_language(
    language: str,
    roles: Mapping[str, str],
    entries: Sequence[RegistryEntry],
    is_installed_fn: Callable[[RegistryEntry], bool],
) -> RegistryEntry:
    norm = (language or "").strip().lower() or "en"
    role = role_for_language(norm)
    by_id = _entry_map(entries)
    preferred_id = roles.get(role, "")
    preferred = by_id.get(preferred_id)
    if (
        preferred is not None
        and preferred.category == "transcription"
        and preferred.status != "unavailable"
        and norm in preferred.languages
        and is_installed_fn(preferred)
    ):
        return preferred

    candidates = [
        entry
        for entry in entries
        if entry.category == "transcription"
        and entry.status != "unavailable"
        and norm in entry.languages
        and is_installed_fn(entry)
    ]
    if not candidates:
        raise NoModelInstalledError(norm)
    candidates.sort(
        key=lambda e: (
            0 if e.status == "verified" else 1,
            e.est_ram_mb if e.est_ram_mb is not None else 10**9,
        )
    )
    return candidates[0]


def languages_for_role(role: RoleName, enabled_languages: Sequence[str]) -> list[str]:
    if role == "english":
        return ["en"] if "en" in enabled_languages else []
    if role == "indian":
        return [lang for lang in enabled_languages if lang in INDIAN_LANGUAGES]
    return [
        lang
        for lang in enabled_languages
        if lang != "en" and lang not in INDIAN_LANGUAGES
    ]


def validate_role_assignment(
    role: RoleName,
    entry: RegistryEntry,
    enabled_languages: Sequence[str],
) -> tuple[bool, str | None]:
    if entry.category != "transcription":
        return False, f"{entry.name} is not a transcription model."
    if entry.status == "unavailable":
        return False, entry.unavailable_reason or f"{entry.name} is unavailable."
    if role == "other" and (
        len(entry.languages) <= 1 or entry.id == "hima-asr-onnx-int8"
    ):
        return False, f"{entry.name} is not a general multilingual model."
    needed = languages_for_role(role, enabled_languages)
    if role == "english" and not needed:
        needed = ["en"]
    missing = [lang for lang in needed if lang not in entry.languages]
    if missing:
        return False, f"{entry.name} does not support: {', '.join(missing)}"
    return True, None


def migrate_roles(raw_data: Mapping[str, Any]) -> dict[str, str]:
    raw_roles = raw_data.get("roles")
    if isinstance(raw_roles, dict):
        return {
            "english": str(raw_roles.get("english") or ""),
            "indian": str(raw_roles.get("indian") or ""),
            "other": str(raw_roles.get("other") or ""),
        }

    whisper_model = str(raw_data.get("whisper_model") or "small.en").strip()
    engines = raw_data.get("engines")
    if isinstance(engines, dict):
        whisper_enabled = bool(engines.get("whisper_enabled", True))
        hima_enabled = bool(engines.get("hima_enabled", True))
        english_engine = str(engines.get("english_engine") or "whisper")
    else:
        whisper_enabled = True
        hima_enabled = True
        english_engine = "whisper"

    if (english_engine == "hima" and hima_enabled) or (
        not whisper_enabled and hima_enabled
    ):
        english_id = "hima-asr-onnx-int8"
    elif whisper_enabled:
        english_id = f"whisper-{whisper_model}"
    else:
        english_id = ""

    indian_id = "hima-asr-onnx-int8" if hima_enabled else ""
    return {
        "english": english_id,
        "indian": indian_id,
        "other": "",
    }
