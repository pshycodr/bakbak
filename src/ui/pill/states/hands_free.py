import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPen

from ui.pill.constants import (
    BAR_MIN_HEIGHT,
    BAR_PITCH,
    BAR_WIDTH,
    CENTER_Y,
    MASCOT_SCALE,
    MASCOT_X,
    MASCOT_Y,
    PILL_H,
    PILL_RADIUS,
    PILL_W,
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
from ui.pill.theme import with_alpha

BAR_COUNT = 5
BAR_DELAY_STEP = 0.08
BAR_BASE_RATIO = 0.25
BAR_LEVEL_RATIO = 0.75
BAR_MAX_EXTRA = 34.0
MASCOT_LOOK = 0.7
PULSE_PERIOD = 1.6
LOCK_BADGE_X = 36.0
LOCK_BADGE_Y = 36.0
LOCK_BADGE_R = 4.0


class HandsFreeState:
    """Placeholder hands-free pill state with pulsing accent ring and live bars."""

    state_id = StateId.HANDS_FREE
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        draw_background(painter, ctx)

        # Subtle pulsing border ring to clearly distinguish hands-free from hold mode.
        pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * u / PULSE_PERIOD)
        ring_alpha = 0.28 + 0.42 * pulse
        painter.save()
        painter.setPen(QPen(with_alpha(ctx.theme.a1, ring_alpha), 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(
            QRectF(0.8, 0.8, PILL_W - 1.6, PILL_H - 1.6), PILL_RADIUS, PILL_RADIUS
        )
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

        # Small pulsing dot badge near mascot indicating lock-on state.
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(ctx.theme.a1, 0.65 + 0.35 * pulse))
        painter.drawEllipse(
            QPointF(LOCK_BADGE_X, LOCK_BADGE_Y), LOCK_BADGE_R, LOCK_BADGE_R
        )
        painter.restore()

        cx = value_center(ctx.show_label)
        for i in range(BAR_COUNT):
            x = cx + (i - 2) * BAR_PITCH
            level = ctx.level_at(abs(i - 2) * BAR_DELAY_STEP)
            amp = clamp(SHAPE[i] * (BAR_BASE_RATIO + BAR_LEVEL_RATIO * level))
            h = BAR_MIN_HEIGHT + BAR_MAX_EXTRA * amp
            draw_bar(painter, ctx.theme, x, CENTER_Y, BAR_WIDTH, h)
        draw_label(painter, ctx, "Hands-free")
