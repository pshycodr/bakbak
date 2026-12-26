import math

from PySide6.QtGui import QPainter

from ui.pill.constants import (
    BAR_PITCH,
    BAR_WIDTH,
    CENTER_Y,
    MASCOT_SCALE,
    MASCOT_X,
    MASCOT_Y,
)
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.bars import draw_bar
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.draw.voice_bars import BAR_COUNT, BAR_DELAY_STEP, bar_height
from ui.pill.easing import blink_at, clamp, in_out, inn, lerp, out
from ui.pill.handsfree.constants import (
    ARMED_BAR_DIM,
    ARMED_LABEL,
    CANCEL_BAR_DELAY_SECONDS,
    CANCEL_BAR_DURATION_SECONDS,
    CANCEL_BAR_END_ALPHA,
    CANCEL_BAR_END_HEIGHT,
    CANCEL_BAR_STAGGER_SECONDS,
    CANCEL_FADE_SECONDS,
    CANCEL_HOLD_SECONDS,
    CANCEL_LABEL_DELAY_SECONDS,
    CANCEL_LABEL_END_ALPHA,
    CANCEL_LABEL_SECONDS,
    CANCEL_LOOK_DELAY_SECONDS,
    CANCEL_LOOK_END,
    CANCEL_LOOK_SECONDS,
    CANCEL_SHAKE_AMP,
    CANCEL_SHAKE_OMEGA,
    CANCEL_SHAKE_SECONDS,
    CANCEL_UNWIND_SECONDS,
    CANCELLED_LABEL,
    LABEL_SHIFT_Y,
    LISTENING_LOOK,
)
from ui.pill.handsfree.lift_off import (
    MascotModifiers,
    draw_lift_off_shadow,
    lift_off_modifiers,
)
from ui.pill.layout import value_center


def _draw_cancel_bars(painter: QPainter, ctx: RenderContext, elapsed: float) -> None:
    center_x = value_center(ctx.show_label)
    for index in range(BAR_COUNT):
        start = CANCEL_BAR_DELAY_SECONDS + index * CANCEL_BAR_STAGGER_SECONDS
        progress = in_out(clamp((elapsed - start) / CANCEL_BAR_DURATION_SECONDS))
        level = ctx.level_at(abs(index - 2) * BAR_DELAY_STEP)
        height = lerp(bar_height(index, level), CANCEL_BAR_END_HEIGHT, progress)
        alpha = lerp(ARMED_BAR_DIM, CANCEL_BAR_END_ALPHA, progress)
        draw_bar(
            painter,
            ctx.theme,
            center_x + (index - 2) * BAR_PITCH,
            CENTER_Y,
            BAR_WIDTH,
            height,
            alpha=alpha,
        )


def _draw_cancel_labels(painter: QPainter, ctx: RenderContext, elapsed: float) -> None:
    progress = out(clamp((elapsed - CANCEL_LABEL_DELAY_SECONDS) / CANCEL_LABEL_SECONDS))
    draw_label(
        painter, ctx, ARMED_LABEL, alpha=1.0 - progress, dy=-LABEL_SHIFT_Y * progress
    )
    draw_label(
        painter,
        ctx,
        CANCELLED_LABEL,
        alpha=progress * CANCEL_LABEL_END_ALPHA,
        dy=LABEL_SHIFT_Y * (1.0 - progress),
    )


def draw_cancel_shake(
    painter: QPainter,
    ctx: RenderContext,
    elapsed: float,
    enter_seconds: float | None,
) -> None:
    fade = clamp((elapsed - CANCEL_HOLD_SECONDS) / CANCEL_FADE_SECONDS)
    amount = 1.0 - out(clamp(elapsed / CANCEL_UNWIND_SECONDS))
    shake = (
        CANCEL_SHAKE_AMP
        * math.sin(elapsed * CANCEL_SHAKE_OMEGA)
        * (1.0 - inn(clamp(elapsed / CANCEL_SHAKE_SECONDS)))
    )
    look = lerp(
        LISTENING_LOOK,
        CANCEL_LOOK_END,
        out(clamp((elapsed - CANCEL_LOOK_DELAY_SECONDS) / CANCEL_LOOK_SECONDS)),
    )
    mods = (
        lift_off_modifiers(enter_seconds, amount, ctx.clock_seconds)
        if enter_seconds is not None and amount > 0.0
        else MascotModifiers()
    )

    painter.save()
    if fade > 0.0:
        painter.setOpacity(1.0 - fade)
    draw_background(painter, ctx)
    if enter_seconds is not None and amount > 0.0:
        draw_lift_off_shadow(
            painter, ctx.theme, enter_seconds, amount, ctx.clock_seconds
        )
    draw_mascot(
        painter,
        ctx.theme,
        MASCOT_X,
        MASCOT_Y + mods.dy,
        MASCOT_SCALE,
        look=look,
        blink=blink_at(ctx.clock_seconds),
        sx=mods.sx,
        sy=mods.sy,
        rot=shake,
        glow=mods.glow,
    )
    _draw_cancel_bars(painter, ctx, elapsed)
    _draw_cancel_labels(painter, ctx, elapsed)
    painter.restore()
