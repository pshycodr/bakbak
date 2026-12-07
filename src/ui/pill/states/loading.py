from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPen

from ui.pill.constants import MASCOT_X, MASCOT_Y
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.label import draw_label, draw_percent
from ui.pill.draw.mascot import draw_mascot
from ui.pill.easing import blink_at, clamp, mod
from ui.pill.layout import value_center
from ui.pill.states.base import StateId

RING_RADIUS = 21.0
RING_STROKE = 3.0
LOADING_MASCOT_SCALE = 10.5
LOADING_LOOK = 0.5
INDETERMINATE_SPAN_DEG = 90.0
INDETERMINATE_PERIOD = 1.2
TOP_ANGLE_DEG = 90.0
PERCENT_X_OFFSET = 4.0
QT_ANGLE_UNIT = 16


class LoadingState:
    state_id = StateId.LOADING
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        draw_background(painter, ctx)

        ring_rect = QRectF(
            MASCOT_X - RING_RADIUS,
            MASCOT_Y - RING_RADIUS,
            RING_RADIUS * 2.0,
            RING_RADIUS * 2.0,
        )
        painter.setPen(QPen(ctx.theme.faint, RING_STROKE))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(MASCOT_X, MASCOT_Y), RING_RADIUS, RING_RADIUS)

        arc_pen = QPen(ctx.theme.a1, RING_STROKE)
        arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(arc_pen)

        if ctx.progress is not None:
            prog = clamp(ctx.progress)
            sweep_deg = max(0.02, prog) * 360.0
            painter.drawArc(
                ring_rect,
                round(TOP_ANGLE_DEG * QT_ANGLE_UNIT),
                round(-sweep_deg * QT_ANGLE_UNIT),
            )
            cx = value_center(ctx.show_label)
            draw_percent(painter, ctx, f"{round(prog * 100)}%", cx + PERCENT_X_OFFSET)
        else:
            start_deg = TOP_ANGLE_DEG - 360.0 * mod(u / INDETERMINATE_PERIOD, 1.0)
            painter.drawArc(
                ring_rect,
                round(start_deg * QT_ANGLE_UNIT),
                round(-INDETERMINATE_SPAN_DEG * QT_ANGLE_UNIT),
            )

        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            LOADING_MASCOT_SCALE,
            look=LOADING_LOOK,
            blink=blink_at(u),
        )
        draw_label(painter, ctx, "Loading")
