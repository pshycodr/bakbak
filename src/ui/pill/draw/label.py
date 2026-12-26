from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter

from ui.pill.constants import LABEL_CENTER_Y, PILL_H
from ui.pill.context import RenderContext
from ui.pill.easing import clamp
from ui.pill.layout import label_rect

LABEL_FONT_PX = 12
PERCENT_FONT_PX = 15
PERCENT_BOX_HALF_W = 40.0


def _make_font(pixel_size: int, weight: QFont.Weight) -> QFont:
    font = QFont()
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    return font


_LABEL_FONT = _make_font(LABEL_FONT_PX, QFont.Weight.DemiBold)
_PERCENT_FONT = _make_font(PERCENT_FONT_PX, QFont.Weight.Bold)


def draw_label(
    painter: QPainter,
    ctx: RenderContext,
    text: str,
    alpha: float = 1.0,
    color: QColor | None = None,
    dy: float = 0.0,
) -> None:
    if not ctx.show_label or not text or alpha <= 0.0:
        return

    rect = label_rect()
    if dy != 0.0:
        rect = rect.translated(0.0, dy)
    painter.save()
    painter.setOpacity(clamp(alpha))
    painter.setFont(_LABEL_FONT)
    painter.setPen(color if color is not None else ctx.theme.fg)
    painter.drawText(
        rect,
        int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
        text,
    )
    painter.restore()


def draw_percent(
    painter: QPainter,
    ctx: RenderContext,
    text: str,
    center_x: float,
) -> None:
    if not text:
        return

    rect = QRectF(
        center_x - PERCENT_BOX_HALF_W,
        LABEL_CENTER_Y - PILL_H / 2.0,
        PERCENT_BOX_HALF_W * 2.0,
        float(PILL_H),
    )
    painter.save()
    painter.setFont(_PERCENT_FONT)
    painter.setPen(ctx.theme.fg)
    painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), text)
    painter.restore()
