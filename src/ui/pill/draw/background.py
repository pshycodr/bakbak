from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen

from ui.pill.context import RenderContext
from ui.pill.draw.shapes import pill_body_path
from ui.pill.theme import with_alpha

BORDER_WIDTH = 1.0


def draw_background(
    painter: QPainter,
    ctx: RenderContext,
    tint: float = 0.0,
    border: QColor | None = None,
) -> None:
    path = pill_body_path()

    if ctx.with_background:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ctx.theme.bg)
        painter.drawPath(path)

    if tint > 0.0:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(ctx.theme.err, tint))
        painter.drawPath(path)

    if ctx.with_background or border is not None:
        stroke = border if border is not None else ctx.theme.border
        painter.setPen(QPen(stroke, BORDER_WIDTH))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
