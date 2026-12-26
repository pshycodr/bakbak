from dataclasses import dataclass
from functools import lru_cache

from PySide6.QtGui import QColor

from ui.pill.easing import clamp
from ui.theme import (
    CORAL,
    CREAM,
    FOREST,
    GREEN,
    GREEN_DEEP,
    INK,
    LIME,
    MINT,
    PALE_MINT,
    SEAFOAM,
    is_dark_theme,
)

LIGHT_ACCENT_1 = "#2A9B58"
LIGHT_ACCENT_3 = "#4FA82A"
LIGHT_ERROR = "#E5484D"
WHITE = "#FFFFFF"


def _rgba(r: int, g: int, b: int, a: float) -> QColor:
    return QColor(r, g, b, round(clamp(a) * 255))


@lru_cache(maxsize=256)
def _cached_alpha(rgba_key: int, alpha_byte: int) -> QColor:
    c = QColor.fromRgba(rgba_key)
    c.setAlpha(alpha_byte)
    return c


def with_alpha(color: QColor, a: float) -> QColor:
    return _cached_alpha(color.rgba(), round(clamp(a) * 255))


@dataclass(frozen=True)
class PillTheme:
    bg: QColor
    border: QColor
    fg: QColor
    dim: QColor
    faint: QColor
    a1: QColor
    a2: QColor
    a3: QColor
    hi: QColor
    lo: QColor
    err: QColor
    ink: QColor
    body: QColor
    body_stroke: QColor | None
    shadow: QColor
    acc_text: QColor


DARK_PILL = PillTheme(
    bg=QColor(INK),
    border=_rgba(80, 239, 167, 0.30),
    fg=QColor(CREAM),
    dim=_rgba(250, 247, 236, 0.50),
    faint=_rgba(250, 247, 236, 0.14),
    a1=QColor(MINT),
    a2=QColor(SEAFOAM),
    a3=QColor(LIME),
    hi=QColor(PALE_MINT),
    lo=QColor(GREEN_DEEP),
    err=QColor(CORAL),
    ink=QColor(INK),
    body=QColor(CREAM),
    body_stroke=None,
    shadow=_rgba(80, 239, 167, 0.22),
    acc_text=QColor(MINT),
)

LIGHT_PILL = PillTheme(
    bg=QColor(CREAM),
    border=_rgba(6, 22, 42, 0.18),
    fg=QColor(INK),
    dim=_rgba(6, 22, 42, 0.50),
    faint=_rgba(6, 22, 42, 0.10),
    a1=QColor(LIGHT_ACCENT_1),
    a2=QColor(GREEN_DEEP),
    a3=QColor(LIGHT_ACCENT_3),
    hi=QColor(GREEN),
    lo=QColor(FOREST),
    err=QColor(LIGHT_ERROR),
    ink=QColor(INK),
    body=QColor(WHITE),
    body_stroke=_rgba(6, 22, 42, 0.20),
    shadow=_rgba(6, 22, 42, 0.16),
    acc_text=QColor("#1F8A4C"),
)


def get_pill_theme(mode: str = "system") -> PillTheme:
    return DARK_PILL if is_dark_theme(mode) else LIGHT_PILL
