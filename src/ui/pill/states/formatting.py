from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QLinearGradient, QPainter

from ui.pill.constants import MASCOT_SCALE, MASCOT_X, MASCOT_Y, VALUE_X0
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.easing import blink_at, clamp, in_out, lerp, mod
from ui.pill.layout import value_x1
from ui.pill.states.base import StateId
from ui.pill.theme import with_alpha

FORMATTING_PERIOD = 2.6
CARET_DURATION = 1.9
CARET_VISIBLE_UNTIL = 2.1
CARET_PAD = 3.0
CHIP_GAP = 3.0
CHIP_HALF_H = 2.6
CHIP_ROWS = (
    (16.0, (12.0, 20.0, 8.0, 15.0, 9.0)),
    (32.0, (16.0, 9.0, 22.0, 11.0)),
)
MASCOT_LOOK = 0.8


def _draw_chips(painter: QPainter, ctx: RenderContext, caret_x: float) -> None:
    painter.setPen(Qt.PenStyle.NoPen)
    for row_y, widths in CHIP_ROWS:
        x = float(VALUE_X0)
        for width in widths:
            mid = x + width / 2.0
            passed = caret_x > mid
            pop = 1.0 + 0.18 * max(0.0, 1.0 - (caret_x - mid) / 10.0) if passed else 1.0
            r = CHIP_HALF_H * pop
            painter.setBrush(ctx.theme.a1 if passed else ctx.theme.faint)
            painter.drawRoundedRect(QRectF(x, row_y - r, width, r * 2.0), r, r)
            x += width + CHIP_GAP


class FormattingState:
    state_id = StateId.FORMATTING
    loops = True
    settle_seconds = 0.0

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        draw_background(painter, ctx)
        x0 = float(VALUE_X0)
        x1 = value_x1(ctx.show_label)
        t = mod(u, FORMATTING_PERIOD)
        caret_x = lerp(
            x0 - CARET_PAD, x1 + CARET_PAD, in_out(clamp(t / CARET_DURATION))
        )

        _draw_chips(painter, ctx, caret_x)

        if t < CARET_VISIBLE_UNTIL:
            grad = QLinearGradient(caret_x, 5.0, caret_x, 47.0)
            grad.setColorAt(0.0, with_alpha(ctx.theme.hi, 0.0))
            grad.setColorAt(0.5, ctx.theme.hi)
            grad.setColorAt(1.0, with_alpha(ctx.theme.hi, 0.0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(grad)
            painter.drawRoundedRect(QRectF(caret_x - 1.0, 5.0, 2.0, 42.0), 1.0, 1.0)

        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            MASCOT_SCALE,
            look=MASCOT_LOOK,
            blink=blink_at(u),
        )
        draw_label(painter, ctx, "Formatting")
