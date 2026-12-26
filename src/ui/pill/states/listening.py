from PySide6.QtGui import QPainter

from ui.pill.constants import MASCOT_SCALE, MASCOT_X, MASCOT_Y
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.draw.voice_bars import draw_voice_bars
from ui.pill.easing import blink_at
from ui.pill.handsfree.armed_hint import (
    armed_bar_alpha,
    draw_armed_hint,
    draw_armed_label,
)
from ui.pill.handsfree.constants import (
    HANDS_FREE_LABEL,
    LISTENING_LABEL,
    LISTENING_LOOK,
)
from ui.pill.handsfree.frame import HandsFreeFrame, armed_amount, hands_free_amount
from ui.pill.handsfree.label_swap import swap_labels
from ui.pill.handsfree.lift_off import (
    MascotModifiers,
    draw_lift_off_shadow,
    draw_lift_off_sparks,
    lift_off_modifiers,
)
from ui.pill.states.base import StateId


def _draw_labels(
    painter: QPainter,
    ctx: RenderContext,
    amount: float,
    has_hf: bool,
    armed_level: float,
) -> None:
    multiplier = 1.0 - armed_level
    if has_hf:
        swap_labels(
            painter,
            ctx,
            LISTENING_LABEL,
            HANDS_FREE_LABEL,
            amount,
            multiplier=multiplier,
            new_color=ctx.theme.acc_text,
        )
    else:
        draw_label(painter, ctx, LISTENING_LABEL, alpha=multiplier)
    if armed_level > 0.0:
        draw_armed_label(painter, ctx, armed_level)


class ListeningState:
    state_id = StateId.LISTENING
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        hf = ctx.hands_free or HandsFreeFrame()
        clock = ctx.clock_seconds if ctx.clock_seconds > 0.0 else u
        enter_s = hf.enter_seconds
        amount = hands_free_amount(enter_s, hf.exit_seconds)
        has_hf = enter_s is not None
        armed_s = hf.armed_seconds
        armed_level = armed_amount(armed_s) if armed_s is not None else 0.0

        draw_background(painter, ctx)
        if has_hf and enter_s is not None and amount > 0.0:
            draw_lift_off_shadow(painter, ctx.theme, enter_s, amount, clock)

        mods = (
            lift_off_modifiers(enter_s, amount, clock)
            if has_hf and enter_s is not None and amount > 0.0
            else MascotModifiers()
        )
        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y + mods.dy,
            MASCOT_SCALE,
            look=LISTENING_LOOK,
            blink=blink_at(clock),
            sx=mods.sx,
            sy=mods.sy,
            glow=mods.glow,
        )
        if has_hf and enter_s is not None and amount > 0.0:
            draw_lift_off_sparks(painter, ctx.theme, enter_s)

        draw_voice_bars(painter, ctx, alpha=armed_bar_alpha(armed_level))
        _draw_labels(painter, ctx, amount, has_hf, armed_level)
        if armed_s is not None:
            draw_armed_hint(painter, ctx, armed_s, armed_level)
