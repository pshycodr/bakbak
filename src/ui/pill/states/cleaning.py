import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter

from ui.pill.constants import (
    BAR_WIDTH,
    CENTER_Y,
    MASCOT_SCALE,
    MASCOT_X,
    MASCOT_Y,
    PILL_H,
    SHAPE,
    VALUE_X0,
)
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.bars import draw_bar
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.easing import blink_at, clamp, hash01, in_out, lerp, mod
from ui.pill.layout import value_x1
from ui.pill.states.base import StateId
from ui.pill.theme import with_alpha

CLEANING_PERIOD = 2.2
CLEANING_PITCH = 13.0
WIPE_PAD = 4.0
WIPE_FRAC = 0.8
WIPE_LINE_MAX_P = 0.88
BAR_COUNT = 5
DUST_COUNT = 3
MASCOT_LOOK = 0.7


def _draw_clean_bars(
    painter: QPainter, ctx: RenderContext, bar_cx: float, wipe_x: float
) -> None:
    painter.save()
    painter.setClipRect(QRectF(0.0, 0.0, max(0.0, wipe_x), float(PILL_H)))
    for i in range(BAR_COUNT):
        bar_x = bar_cx + (i - 2) * CLEANING_PITCH
        base_h = 6.0 + 30.0 * SHAPE[i]
        draw_bar(painter, ctx.theme, bar_x, CENTER_Y, BAR_WIDTH, base_h)
    painter.restore()


def _draw_dirty_bars(
    painter: QPainter,
    ctx: RenderContext,
    u: float,
    bar_cx: float,
    wipe_x: float,
    x1: float,
) -> None:
    painter.save()
    clip_w = max(0.0, x1 + WIPE_PAD - wipe_x)
    painter.setClipRect(QRectF(wipe_x, 0.0, clip_w, float(PILL_H)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(ctx.theme.dim)
    tick = math.floor(u * 10.0)
    for i in range(BAR_COUNT):
        bar_x = bar_cx + (i - 2) * CLEANING_PITCH
        base_h = 6.0 + 30.0 * SHAPE[i]
        h = base_h * (0.5 + 0.9 * hash01(i * 5.7 + tick))
        painter.drawRoundedRect(
            QRectF(bar_x - 3.0, CENTER_Y - h / 2.0, BAR_WIDTH, h), 3.0, 3.0
        )
        for j in range(DUST_COUNT):
            dx = (hash01(i + j * 3.3) - 0.5) * 12.0
            dy = (hash01(i * 2.0 + j * 1.7) - 0.5) * 34.0
            painter.drawEllipse(QPointF(bar_x + dx, CENTER_Y + dy), 1.0, 1.0)
    painter.restore()


class CleaningState:
    state_id = StateId.CLEANING
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        draw_background(painter, ctx)
        x0 = float(VALUE_X0)
        x1 = value_x1(ctx.show_label)
        p = mod(u, CLEANING_PERIOD) / CLEANING_PERIOD
        wipe_x = lerp(x0 - WIPE_PAD, x1 + WIPE_PAD, in_out(clamp(p / WIPE_FRAC)))
        bar_cx = (x0 + x1) / 2.0

        _draw_clean_bars(painter, ctx, bar_cx, wipe_x)
        _draw_dirty_bars(painter, ctx, u, bar_cx, wipe_x, x1)

        if p < WIPE_LINE_MAX_P:
            grad = QLinearGradient(wipe_x, 6.0, wipe_x, 46.0)
            grad.setColorAt(0.0, with_alpha(ctx.theme.a3, 0.0))
            grad.setColorAt(0.5, with_alpha(ctx.theme.a3, 0.9))
            grad.setColorAt(1.0, with_alpha(ctx.theme.a3, 0.0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(grad)
            painter.drawRect(QRectF(wipe_x - 1.0, 6.0, 2.0, 40.0))

        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            MASCOT_SCALE,
            look=MASCOT_LOOK,
            blink=blink_at(u),
        )
        draw_label(painter, ctx, "Cleaning")
