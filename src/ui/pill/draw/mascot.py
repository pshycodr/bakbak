import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import (
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from ui.pill.draw.eyes import draw_eyes
from ui.pill.theme import PillTheme, with_alpha

GLOW_RADIUS = 2.0
GLOW_INNER_STOP = 0.35
GLOW_ALPHA = 0.32
BACK_X = -0.06
BACK_Y = 0.10
BACK_RADIUS = 0.95
FRONT_X = 0.06
FRONT_Y = -0.04
FRONT_RADIUS = 0.88
BODY_STROKE_WIDTH = 0.05


def _draw_glow(painter: QPainter, theme: PillTheme, glow: float) -> None:
    grad = QRadialGradient(0.0, 0.0, GLOW_RADIUS)
    c0 = with_alpha(theme.a1, GLOW_ALPHA * glow)
    c1 = with_alpha(theme.a1, 0.0)
    grad.setColorAt(0.0, c0)
    grad.setColorAt(GLOW_INNER_STOP, c0)
    grad.setColorAt(1.0, c1)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(grad)
    painter.drawEllipse(QPointF(0.0, 0.0), GLOW_RADIUS, GLOW_RADIUS)


def _draw_back_and_tail(painter: QPainter, theme: PillTheme) -> None:
    grad = QLinearGradient(-0.9, 0.9, 0.7, 0.95)
    grad.setColorAt(0.0, theme.lo)
    grad.setColorAt(0.55, theme.a2)
    grad.setColorAt(1.0, theme.hi)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(grad)
    painter.drawEllipse(QPointF(BACK_X, BACK_Y), BACK_RADIUS, BACK_RADIUS)

    tail = QPainterPath()
    tail.moveTo(-0.62, 0.7)
    tail.quadTo(-0.78, 1.05, -0.72, 1.2)
    tail.quadTo(-0.4, 1.05, -0.1, 0.92)
    tail.closeSubpath()
    painter.setBrush(theme.a2)
    painter.drawPath(tail)


def draw_mascot(
    painter: QPainter,
    theme: PillTheme,
    cx: float,
    cy: float,
    scale: float,
    eye: str = "open",
    look: float = 0.0,
    blink: float = 0.0,
    sx: float = 1.0,
    sy: float = 1.0,
    rot: float = 0.0,
    glow: float = 0.0,
) -> None:
    painter.save()
    painter.translate(cx, cy)
    if rot != 0.0:
        painter.rotate(math.degrees(rot))
    painter.scale(scale * sx, scale * sy)

    if glow > 0.0:
        _draw_glow(painter, theme, glow)

    _draw_back_and_tail(painter, theme)

    if theme.body_stroke is not None:
        painter.setPen(QPen(theme.body_stroke, BODY_STROKE_WIDTH))
    else:
        painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme.body)
    painter.drawEllipse(QPointF(FRONT_X, FRONT_Y), FRONT_RADIUS, FRONT_RADIUS)

    draw_eyes(painter, theme, eye=eye, look=look, blink=blink)
    painter.restore()
