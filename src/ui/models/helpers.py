from schemas.models import RegistryEntry


def format_size_mb(size_bytes: int | None) -> str:
    if size_bytes is None or size_bytes <= 0:
        return "—"
    mb = size_bytes / (1024 * 1024)
    if mb >= 1000:
        return f"{size_bytes / (1024**3):.1f} GB"
    return f"{round(mb)} MB"


def format_ram_mb(ram_mb: int | None) -> str:
    if ram_mb is None or ram_mb <= 0:
        return "—"
    if ram_mb >= 1000:
        return f"{ram_mb / 1024:.1f} GB"
    return f"{ram_mb} MB"


def short_languages(entry: RegistryEntry) -> str:
    langs = entry.languages
    if not langs:
        return entry.description
    if len(langs) == 1 and langs[0] == "en":
        return "English"
    if len(langs) > 10:
        return f"{len(langs)} languages"
    return ", ".join(langs)
