from PySide6.QtGui import QPainter

from ui.pill.constants import BAR_MIN_HEIGHT, BAR_PITCH, BAR_WIDTH, CENTER_Y, SHAPE
from ui.pill.context import RenderContext
from ui.pill.draw.bars import draw_bar
from ui.pill.easing import clamp
from ui.pill.layout import value_center

BAR_COUNT = 5
BAR_DELAY_STEP = 0.08
BAR_BASE_RATIO = 0.25
BAR_LEVEL_RATIO = 0.75
BAR_MAX_EXTRA = 34.0


def bar_height(index: int, level: float) -> float:
    return BAR_MIN_HEIGHT + BAR_MAX_EXTRA * clamp(
        SHAPE[index] * (BAR_BASE_RATIO + BAR_LEVEL_RATIO * level)
    )


def draw_voice_bars(
    painter: QPainter,
    ctx: RenderContext,
    alpha: float = 1.0,
) -> None:
    center_x = value_center(ctx.show_label)
    for index in range(BAR_COUNT):
        bar_x = center_x + (index - 2) * BAR_PITCH
        level = ctx.level_at(abs(index - 2) * BAR_DELAY_STEP)
        draw_bar(
            painter,
            ctx.theme,
            bar_x,
            CENTER_Y,
            BAR_WIDTH,
            bar_height(index, level),
            alpha=alpha,
        )
