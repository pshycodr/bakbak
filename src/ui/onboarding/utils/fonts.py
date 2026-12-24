from PySide6.QtGui import QFont, QFontDatabase

from system.paths import assets_dir

_FONT_FILES: tuple[tuple[str, str], ...] = (
    ("display", "bricolage-grotesque.woff2"),
    ("body", "figtree.woff2"),
    ("latin", "anek-latin.woff2"),
    ("devanagari", "anek-devanagari.woff2"),
    ("bangla", "anek-bangla.woff2"),
    ("tamil", "anek-tamil.woff2"),
    ("telugu", "anek-telugu.woff2"),
    ("kannada", "anek-kannada.woff2"),
    ("malayalam", "anek-malayalam.woff2"),
    ("gujarati", "anek-gujarati.woff2"),
    ("gurmukhi", "anek-gurmukhi.woff2"),
)

_loaded = False
_families: dict[str, str] = {}


def load_onboarding_fonts() -> dict[str, str]:
    global _loaded
    if _loaded:
        return _families
    fonts_root = assets_dir() / "fonts"
    for key, filename in _FONT_FILES:
        path = fonts_root / filename
        if not path.is_file():
            continue
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id < 0:
            continue
        names = QFontDatabase.applicationFontFamilies(font_id)
        if names:
            _families[key] = names[0]
    _loaded = True
    return _families


def _fallback_script_families() -> list[str]:
    loaded = load_onboarding_fonts()
    keys = (
        "devanagari",
        "bangla",
        "tamil",
        "telugu",
        "kannada",
        "malayalam",
        "gujarati",
        "gurmukhi",
    )
    return [loaded[k] for k in keys if k in loaded]


def _make_font(
    primary: str,
    pixel_size: int,
    weight: QFont.Weight,
    *,
    fallbacks: list[str] | None = None,
    letter_spacing_em: float | None = None,
) -> QFont:
    font = QFont()
    if fallbacks:
        font.setFamilies([primary, *fallbacks])
    else:
        font.setFamily(primary)
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    if letter_spacing_em is not None:
        font.setLetterSpacing(
            QFont.SpacingType.PercentageSpacing, 100.0 + letter_spacing_em * 100.0
        )
    return font


def display_font(
    pixel_size: int,
    weight: QFont.Weight = QFont.Weight.ExtraBold,
    *,
    letter_spacing_em: float = -0.025,
) -> QFont:
    loaded = load_onboarding_fonts()
    primary = loaded.get("display", "Sans Serif")
    return _make_font(
        primary,
        pixel_size,
        weight,
        fallbacks=_fallback_script_families(),
        letter_spacing_em=letter_spacing_em,
    )


def body_font(
    pixel_size: int = 16,
    weight: QFont.Weight = QFont.Weight.DemiBold,
) -> QFont:
    loaded = load_onboarding_fonts()
    primary = loaded.get("body", "Sans Serif")
    return _make_font(
        primary,
        pixel_size,
        weight,
        fallbacks=_fallback_script_families(),
    )


def script_font(
    font_key: str,
    pixel_size: int,
    weight: QFont.Weight = QFont.Weight.ExtraBold,
    *,
    letter_spacing_em: float | None = None,
) -> QFont:
    loaded = load_onboarding_fonts()
    if font_key == "latin":
        primary = loaded.get("display", loaded.get("latin", "Sans Serif"))
    else:
        primary = loaded.get(font_key, loaded.get("body", "Sans Serif"))
    fallbacks = [f for f in _fallback_script_families() if f != primary]
    return _make_font(
        primary,
        pixel_size,
        weight,
        fallbacks=fallbacks,
        letter_spacing_em=letter_spacing_em,
    )
