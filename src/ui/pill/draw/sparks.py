import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from ui.pill.easing import clamp

SPARK_MIN_LENGTH = 0.3
SPARK_WIDTH_RATIO = 0.2
SPARK_STROKE_WIDTH = 1.4


def draw_spark(
    painter: QPainter,
    x: float,
    y: float,
    length: float,
    angle: float,
    color: QColor,
    alpha: float = 1.0,
) -> None:
    if length <= SPARK_MIN_LENGTH or alpha <= 0.0:
        return

    w = length * SPARK_WIDTH_RATIO
    half_len = length / 2.0
    poly = QPolygonF(
        [
            QPointF(0.0, half_len),
            QPointF(-w, -half_len),
            QPointF(w, -half_len),
        ]
    )

    pen = QPen(color, SPARK_STROKE_WIDTH)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

    painter.save()
    painter.translate(x, y)
    painter.rotate(math.degrees(angle))
    painter.setOpacity(clamp(alpha))
    painter.setPen(pen)
    painter.setBrush(color)
    painter.drawPolygon(poly)
    painter.restore()
