from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from ui.theme import svg_icon

_DARK_BG_PREFIXES = ("#0", "#1")
_ACTIVE_DARK_BG = "#163524"
_ACTIVE_LIGHT_BG = "#dcf7e6"


def apply_icon_tile(
    tile: QLabel,
    icon_name: str,
    theme: dict[str, str],
    *,
    is_active: bool,
) -> None:
    is_dark = theme["bg"].lower().startswith(_DARK_BG_PREFIXES)
    if is_active:
        background = _ACTIVE_DARK_BG if is_dark else _ACTIVE_LIGHT_BG
        foreground = theme["accent"]
    else:
        background = theme["surface2"]
        foreground = theme["muted"]
    tile.setStyleSheet(f"background: {background}; border-radius: 9px;")
    tile.setPixmap(svg_icon(icon_name, foreground, 18).pixmap(18, 18))


def make_icon_tile(
    icon_name: str,
    theme: dict[str, str],
    *,
    is_active: bool,
) -> QLabel:
    tile = QLabel()
    tile.setFixedSize(34, 34)
    tile.setAlignment(Qt.AlignmentFlag.AlignCenter)
    apply_icon_tile(tile, icon_name, theme, is_active=is_active)
    return tile
