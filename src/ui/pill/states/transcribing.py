from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter

from ui.pill.constants import CENTER_Y, MASCOT_SCALE, MASCOT_X, MASCOT_Y, VALUE_X0
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.easing import blink_at, clamp, hash01, in_out, lerp, mix_color, mod
from ui.pill.layout import value_x1
from ui.pill.states.base import StateId

ITEM_COUNT = 6
START_OFFSET = 4.0
END_INSET = 12.0
SPEED = 0.5
MASCOT_LOOK = 0.9


class TranscribingState:
    state_id = StateId.TRANSCRIBING
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        draw_background(painter, ctx)
        x0 = float(VALUE_X0) + START_OFFSET
        x_end = value_x1(ctx.show_label) - END_INSET

        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(ITEM_COUNT):
            p = mod(u * SPEED + i / ITEM_COUNT, 1.0)
            x = lerp(x0, x_end, p)
            m = in_out(clamp(p * 1.5))
            w = lerp(5.0, 15.0 + hash01(i * 2.2) * 8.0, m)
            h = lerp(24.0 + hash01(float(i)) * 8.0, 5.0, m)
            alpha = clamp(p / 0.08) * clamp((1.0 - p) / 0.1)
            color = mix_color(ctx.theme.hi, ctx.theme.a1, m)
            r = min(w, h) / 2.0

            painter.save()
            painter.setOpacity(alpha)
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x - w / 2.0, CENTER_Y - h / 2.0, w, h), r, r)
            painter.restore()

        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            MASCOT_SCALE,
            look=MASCOT_LOOK,
            blink=blink_at(u),
        )
        draw_label(painter, ctx, "Transcribing")
