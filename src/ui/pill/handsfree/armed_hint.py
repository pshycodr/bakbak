import math

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter

from ui.pill.context import RenderContext
from ui.pill.draw.keycap import draw_keycap
from ui.pill.draw.label import draw_label
from ui.pill.easing import clamp, lerp
from ui.pill.handsfree.constants import (
    ARMED_BAR_DIM,
    ARMED_KEYCAP_LABEL,
    ARMED_KEYCAP_X,
    ARMED_KEYCAP_Y,
    ARMED_LABEL,
    ARMED_PULSE_AMP,
    ARMED_PULSE_OMEGA,
    COUNTDOWN_H,
    COUNTDOWN_MAX_LEN,
    COUNTDOWN_MIN_LEN,
    COUNTDOWN_RADIUS,
    COUNTDOWN_RIGHT_X,
    COUNTDOWN_Y,
    LABEL_SHIFT_Y,
)
from ui.pill.handsfree.frame import armed_countdown


def armed_bar_alpha(armed_level: float) -> float:
    return lerp(1.0, ARMED_BAR_DIM, armed_level)


def draw_armed_label(
    painter: QPainter,
    ctx: RenderContext,
    armed_level: float,
) -> None:
    draw_label(
        painter,
        ctx,
        ARMED_LABEL,
        alpha=armed_level,
        dy=LABEL_SHIFT_Y * (1.0 - armed_level),
    )


def draw_armed_hint(
    painter: QPainter,
    ctx: RenderContext,
    armed_seconds: float,
    armed_level: float,
) -> None:
    if not ctx.show_label or armed_level <= 0.0:
        return
    pulse = 1.0 + ARMED_PULSE_AMP * math.sin(armed_seconds * ARMED_PULSE_OMEGA)
    keycap_y = ARMED_KEYCAP_Y + LABEL_SHIFT_Y * (1.0 - armed_level)
    draw_keycap(
        painter,
        ctx.theme,
        ARMED_KEYCAP_X,
        keycap_y,
        ARMED_KEYCAP_LABEL,
        pulse,
        armed_level,
    )
    length = COUNTDOWN_MAX_LEN * (1.0 - armed_countdown(armed_seconds))
    if length > COUNTDOWN_MIN_LEN:
        painter.save()
        painter.setOpacity(clamp(armed_level))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ctx.theme.a1)
        painter.drawRoundedRect(
            QRectF(COUNTDOWN_RIGHT_X - length, COUNTDOWN_Y, length, COUNTDOWN_H),
            COUNTDOWN_RADIUS,
            COUNTDOWN_RADIUS,
        )
        painter.restore()
