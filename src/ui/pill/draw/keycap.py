from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QFont, QPainter, QPen

from ui.pill.easing import clamp
from ui.pill.theme import PillTheme, with_alpha

KEYCAP_HALF_W = 15.0
KEYCAP_HALF_H = 10.0
KEYCAP_RADIUS = 6.0
KEYCAP_STROKE_WIDTH = 1.2
KEYCAP_STROKE_ALPHA = 0.55
KEYCAP_FONT_PX = 11
KEYCAP_TEXT_OFFSET_Y = 0.5


def _make_keycap_font() -> QFont:
    font = QFont()
    font.setPixelSize(KEYCAP_FONT_PX)
    font.setWeight(QFont.Weight.Bold)
    return font


_KEYCAP_FONT = _make_keycap_font()


def draw_keycap(
    painter: QPainter,
    theme: PillTheme,
    center_x: float,
    center_y: float,
    label: str,
    scale: float,
    alpha: float,
) -> None:
    if alpha <= 0.0:
        return
    box = QRectF(
        -KEYCAP_HALF_W,
        -KEYCAP_HALF_H,
        KEYCAP_HALF_W * 2.0,
        KEYCAP_HALF_H * 2.0,
    )
    text_box = QRectF(
        -KEYCAP_HALF_W,
        -KEYCAP_HALF_H + KEYCAP_TEXT_OFFSET_Y,
        KEYCAP_HALF_W * 2.0,
        KEYCAP_HALF_H * 2.0,
    )
    painter.save()
    painter.setOpacity(clamp(alpha))
    painter.translate(center_x, center_y)
    painter.scale(scale, scale)
    painter.setBrush(theme.faint)
    painter.setPen(QPen(with_alpha(theme.fg, KEYCAP_STROKE_ALPHA), KEYCAP_STROKE_WIDTH))
    painter.drawRoundedRect(box, KEYCAP_RADIUS, KEYCAP_RADIUS)
    painter.setFont(_KEYCAP_FONT)
    painter.setPen(theme.fg)
    painter.drawText(text_box, int(Qt.AlignmentFlag.AlignCenter), label)
    painter.restore()
