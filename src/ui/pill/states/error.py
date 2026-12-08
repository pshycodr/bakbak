from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter

from ui.pill.constants import (
    BAR_PITCH,
    BAR_WIDTH,
    CENTER_Y,
    MASCOT_SCALE,
    MASCOT_X,
    MASCOT_Y,
    SHAPE,
    SPARK_ANGLE_A,
)
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.bars import draw_bar
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.draw.sparks import draw_spark
from ui.pill.easing import back, clamp, in_out, lerp, out
from ui.pill.layout import value_center
from ui.pill.states.base import StateId
from ui.pill.theme import with_alpha

SETTLE_SECONDS = 1.4
BAR_COUNT = 5
ERROR_TINT = 0.06
ERROR_BORDER_ALPHA = 0.45


class ErrorState:
    state_id = StateId.ERROR
    loops = False
    settle_seconds = SETTLE_SECONDS

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        t_u = min(u, SETTLE_SECONDS)
        draw_background(
            painter,
            ctx,
            tint=ERROR_TINT,
            border=with_alpha(ctx.theme.err, ERROR_BORDER_ALPHA),
        )

        k = out(clamp(t_u / 0.5))
        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y + 2.0 * k,
            MASCOT_SCALE,
            eye="sad" if k > 0.3 else "open",
            rot=-0.14 * k,
            sy=1.0 - 0.04 * k,
        )

        cx = value_center(ctx.show_label)
        for i in range(BAR_COUNT):
            x = cx + (i - 2) * BAR_PITCH
            t = in_out(clamp((t_u - 0.1 - i * 0.05) / 0.4))
            h = lerp(6.0 + 30.0 * SHAPE[i], 3.0, t)
            if t < 1.0:
                draw_bar(painter, ctx.theme, x, CENTER_Y, BAR_WIDTH, h, alpha=1.0 - t)
            if t > 0.0:
                bh = max(h, 6.0)
                painter.save()
                painter.setOpacity(t)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(ctx.theme.err)
                painter.drawRoundedRect(
                    QRectF(x - 3.0, CENTER_Y - bh / 2.0, BAR_WIDTH, bh), 3.0, 3.0
                )
                painter.restore()

        spark_len = 10.0 * back(clamp((t_u - 0.3) / 0.3))
        draw_spark(painter, 52.0, 12.0, spark_len, SPARK_ANGLE_A, ctx.theme.err, 1.0)
        draw_label(painter, ctx, ctx.label_override or "Failed", color=ctx.theme.err)
