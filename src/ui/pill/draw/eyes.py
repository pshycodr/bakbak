import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPen

from ui.pill.theme import PillTheme

EYE_X0 = -0.14
EYE_Y0 = 0.02
EYE_X1 = 0.38
EYE_Y1 = -0.10
LOOK_SHIFT = 0.12
EYE_STROKE = 0.12
X_STROKE = 0.10
OPEN_TILT_RAD = -0.12
SAD_TILT_RAD = 0.4


def _draw_single_eye(
    painter: QPainter,
    theme: PillTheme,
    idx: int,
    eye: str,
    blink: float,
) -> None:
    if eye == "open":
        k = max(0.05, 1.0 - blink)
        painter.rotate(math.degrees(OPEN_TILT_RAD))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.ink)
        painter.drawRoundedRect(QRectF(-0.085, -0.22 * k, 0.17, 0.44 * k), 0.085, 0.085)
        return

    if eye == "happy":
        pen = QPen(theme.ink, EYE_STROKE)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(-0.12, 0.07)
        path.quadTo(0.0, -0.17, 0.12, 0.07)
        painter.drawPath(path)
        return

    if eye == "x":
        pen = QPen(theme.ink, X_STROKE)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(-0.1, -0.1), QPointF(0.1, 0.1))
        painter.drawLine(QPointF(0.1, -0.1), QPointF(-0.1, 0.1))
        return

    if eye == "sad":
        angle = SAD_TILT_RAD if idx == 1 else -SAD_TILT_RAD
        painter.rotate(math.degrees(angle))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.ink)
        painter.drawRoundedRect(QRectF(-0.085, -0.16, 0.17, 0.32), 0.085, 0.085)


def draw_eyes(
    painter: QPainter,
    theme: PillTheme,
    eye: str = "open",
    look: float = 0.0,
    blink: float = 0.0,
) -> None:
    positions = (
        (EYE_X0 + look * LOOK_SHIFT, EYE_Y0),
        (EYE_X1 + look * LOOK_SHIFT, EYE_Y1),
    )
    for idx, (ex, ey) in enumerate(positions):
        painter.save()
        painter.translate(ex, ey)
        _draw_single_eye(painter, theme, idx, eye, blink)
        painter.restore()
