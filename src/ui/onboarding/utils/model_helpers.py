from collections.abc import Sequence

from schemas.models import RegistryEntry
from ui.onboarding.constants.models_page import (
    DEFAULT_EN_MODEL,
    DEFAULT_IN_MODEL,
    INDIC_CODES,
    LANG_NAMES,
)
from ui.onboarding.utils.formatting import format_size_mb_gb


def format_ram_label(entry: RegistryEntry) -> str:
    if entry.est_ram_mb is None or entry.est_ram_mb <= 0:
        return "\u2014"
    size_text = format_size_mb_gb(entry.est_ram_mb * 1024 * 1024)
    return size_text if entry.ram_source == "measured" else f"~{size_text}"


def format_params_label(params_m: float) -> str:
    if params_m <= 0:
        return "\u2014"
    if params_m >= 1000.0:
        return f"{params_m / 1000.0:.1f}B"
    return f"{round(params_m)}M"


def language_name(code: str) -> str:
    return LANG_NAMES.get(code, code.upper())


def language_summary(entry: RegistryEntry) -> str:
    langs = entry.languages
    if not langs:
        return "Language-agnostic"
    if len(langs) == 1:
        return language_name(langs[0])
    if len(langs) <= 3:
        return ", ".join(language_name(code) for code in langs)
    head = ", ".join(language_name(code) for code in langs[:2])
    return f"{head} + {len(langs) - 2} more"


def format_language_list(names: Sequence[str]) -> str:
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def covers_english(entry: RegistryEntry) -> bool:
    return "en" in entry.languages


def covers_indic(entry: RegistryEntry) -> bool:
    return any(code in INDIC_CODES for code in entry.languages)


def compute_role_picks(
    selected_entries: Sequence[RegistryEntry],
) -> tuple[RegistryEntry | None, RegistryEntry | None, RegistryEntry | None]:
    english = (
        next((e for e in selected_entries if e.id == DEFAULT_EN_MODEL), None)
        or next(
            (
                e
                for e in selected_entries
                if covers_english(e) and len(e.languages) == 1
            ),
            None,
        )
        or next((e for e in selected_entries if covers_english(e)), None)
    )
    indian = next(
        (e for e in selected_entries if e.id == DEFAULT_IN_MODEL), None
    ) or next((e for e in selected_entries if covers_indic(e)), None)
    extra = next(
        (e for e in selected_entries if e is not english and e is not indian), None
    )
    return english, indian, extra
