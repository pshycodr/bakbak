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
from ui.pill.easing import blink_at, clamp
from ui.pill.layout import value_center
from ui.pill.states.base import StateId

BAR_COUNT = 5
BAR_DELAY_STEP = 0.08
BAR_BASE_RATIO = 0.25
BAR_LEVEL_RATIO = 0.75
BAR_MAX_EXTRA = 34.0
MASCOT_LOOK = 0.7


class ListeningState:
    state_id = StateId.LISTENING
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        draw_background(painter, ctx)
        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            MASCOT_SCALE,
            look=MASCOT_LOOK,
            blink=blink_at(u),
        )
        cx = value_center(ctx.show_label)
        for i in range(BAR_COUNT):
            x = cx + (i - 2) * BAR_PITCH
            level = ctx.level_at(abs(i - 2) * BAR_DELAY_STEP)
            amp = clamp(SHAPE[i] * (BAR_BASE_RATIO + BAR_LEVEL_RATIO * level))
            h = BAR_MIN_HEIGHT + BAR_MAX_EXTRA * amp
            draw_bar(painter, ctx.theme, x, CENTER_Y, BAR_WIDTH, h)
        draw_label(painter, ctx, "Listening")
