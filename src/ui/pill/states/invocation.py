import math

from PySide6.QtGui import QPainter

from ui.pill.constants import (
    BAR_MIN_HEIGHT,
    BAR_PITCH,
    BAR_WIDTH,
    CENTER_Y,
    MASCOT_SCALE,
    MASCOT_X,
    MASCOT_Y,
    PILL_H,
    PILL_W,
    SPARK_ANGLE_A,
    SPARK_ANGLE_B,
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

SETTLE_SECONDS = 1.1
MIN_SCALE = 0.72
SCALE_DURATION = 0.32
BLINK_OPEN_START = 0.22
BLINK_OPEN_DUR = 0.26
GLANCE_START = 0.48
GLANCE_DUR = 0.47
GLANCE_END = 0.95
SPARK_START = 0.45
SPARK_DUR = 0.3
SPARK_FADE_START = 0.85
SPARK_FADE_DUR = 0.25
BAR_COUNT = 5


def _mascot_params(u: float) -> tuple[float, float, float, float]:
    blink = (
        1.0
        if u < BLINK_OPEN_START
        else 1.0 - out(clamp((u - BLINK_OPEN_START) / BLINK_OPEN_DUR))
    )
    g = clamp((u - GLANCE_START) / GLANCE_DUR)
    if u < GLANCE_START:
        look = 0.0
    elif u < GLANCE_END:
        look = lerp(0.0, 0.7, in_out(g)) + 0.5 * math.sin(g * math.pi)
    else:
        look = 0.7
    glow = 0.8 * out(clamp((u - 0.25) / 0.3)) * (1.0 - clamp((u - 0.8) / 0.3))
    m_scale = MASCOT_SCALE * (1.0 + 0.06 * math.sin(clamp((u - 0.25) / 0.3) * math.pi))
    return blink, look, glow, m_scale


class InvocationState:
    state_id = StateId.INVOCATION
    loops = False
    settle_seconds = SETTLE_SECONDS

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        t = min(u, SETTLE_SECONDS)
        k = back(clamp(t / SCALE_DURATION))
        scale = lerp(MIN_SCALE, 1.0, min(k, 1.0))

        painter.save()
        painter.translate(PILL_W / 2.0, PILL_H / 2.0)
        painter.scale(scale, scale)
        painter.translate(-PILL_W / 2.0, -PILL_H / 2.0)

        draw_background(painter, ctx)
        blink, look, glow, m_scale = _mascot_params(t)
        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            m_scale,
            eye="open",
            look=look,
            blink=blink,
            glow=glow,
        )

        ks = back(clamp((t - SPARK_START) / SPARK_DUR))
        fade = 1.0 - clamp((t - SPARK_FADE_START) / SPARK_FADE_DUR)
        draw_spark(painter, 52.0, 13.0, 11.0 * ks, SPARK_ANGLE_A, ctx.theme.a3, fade)
        draw_spark(painter, 62.0, 22.0, 8.0 * ks, SPARK_ANGLE_B, ctx.theme.a1, fade)

        cx = value_center(ctx.show_label)
        for i in range(BAR_COUNT):
            alpha = out(clamp((t - 0.4 - abs(i - 2) * 0.05) / 0.35))
            draw_bar(
                painter,
                ctx.theme,
                cx + (i - 2) * BAR_PITCH,
                CENTER_Y,
                BAR_WIDTH,
                BAR_MIN_HEIGHT,
                alpha=alpha,
            )

        draw_label(painter, ctx, "Ready", alpha=clamp((t - 0.6) / 0.3))
        painter.restore()
