from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter

from ui.pill.easing import clamp
from ui.pill.theme import PillTheme


def draw_shadow(
    painter: QPainter,
    theme: PillTheme,
    center_x: float,
    center_y: float,
    radius_x: float,
    radius_y: float,
    alpha: float,
) -> None:
    if alpha <= 0.0 or radius_x <= 0.0 or radius_y <= 0.0:
        return
    painter.save()
    painter.setOpacity(clamp(alpha))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme.shadow)
    painter.drawEllipse(QPointF(center_x, center_y), radius_x, radius_y)
    painter.restore()
