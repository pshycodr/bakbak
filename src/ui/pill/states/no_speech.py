from PySide6.QtGui import QPainter

from ui.pill.constants import (
    BAR_MIN_HEIGHT,
    BAR_PITCH,
    BAR_WIDTH,
    CENTER_Y,
    MASCOT_SCALE,
    MASCOT_X,
    MASCOT_Y,
    SHAPE,
)
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.bars import draw_bar
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.easing import clamp, in_out, lerp
from ui.pill.layout import value_center
from ui.pill.states.base import StateId

SETTLE_SECONDS = 0.7
BAR_COUNT = 5
LABEL_ALPHA = 0.8


class NoSpeechState:
    state_id = StateId.NO_SPEECH
    loops = False
    settle_seconds = SETTLE_SECONDS

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        t = min(u, SETTLE_SECONDS)
        k = in_out(clamp(t / SETTLE_SECONDS))

        draw_background(painter, ctx)
        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y + 1.5 * k,
            MASCOT_SCALE,
            blink=0.92 * k,
            look=-0.4 * k,
        )

        cx = value_center(ctx.show_label)
        alpha = lerp(1.0, 0.35, k)
        for i in range(BAR_COUNT):
            h = lerp(BAR_MIN_HEIGHT + 34.0 * SHAPE[i] * 0.6, 3.0, k)
            draw_bar(
                painter,
                ctx.theme,
                cx + (i - 2) * BAR_PITCH,
                CENTER_Y,
                BAR_WIDTH,
                h,
                alpha=alpha,
            )

        draw_label(painter, ctx, "No speech", alpha=LABEL_ALPHA)
