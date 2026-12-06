from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter

from ui.pill.easing import clamp
from ui.pill.theme import PillTheme

LINE_BAR_HEIGHT = 5.0
LINE_BAR_RADIUS = 2.5


def draw_bar(
    painter: QPainter,
    theme: PillTheme,
    x: float,
    y_center: float,
    width: float,
    height: float,
    alpha: float = 1.0,
) -> None:
    h = max(height, width)
    top = y_center - h / 2.0
    grad = QLinearGradient(x, top, x, top + h)
    grad.setColorAt(0.0, theme.hi)
    grad.setColorAt(1.0, theme.a1)

    painter.save()
    painter.setOpacity(clamp(alpha))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(grad)
    painter.drawRoundedRect(
        QRectF(x - width / 2.0, top, width, h), width / 2.0, width / 2.0
    )
    painter.restore()


def draw_line_bar(
    painter: QPainter,
    theme: PillTheme,
    x: float,
    y: float,
    width: float,
    alpha: float = 1.0,
) -> None:
    w = max(width, LINE_BAR_HEIGHT)
    grad = QLinearGradient(x, y, x + max(width, 1.0), y)
    grad.setColorAt(0.0, theme.a1)
    grad.setColorAt(1.0, theme.a2)

    painter.save()
    painter.setOpacity(clamp(alpha))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(grad)
    painter.drawRoundedRect(
        QRectF(x, y - LINE_BAR_RADIUS, w, LINE_BAR_HEIGHT),
        LINE_BAR_RADIUS,
        LINE_BAR_RADIUS,
    )
    painter.restore()
