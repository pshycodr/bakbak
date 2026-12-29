import math

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen

from ui.pill.constants import MASCOT_SCALE, MASCOT_X, MASCOT_Y
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.label import draw_label
from ui.pill.draw.mascot import draw_mascot
from ui.pill.draw.shapes import done_outline_path, pill_body_path, polyline_prefix
from ui.pill.easing import clamp, in_out, lerp, out
from ui.pill.layout import value_center
from ui.pill.states.base import StateId
from ui.pill.theme import with_alpha

SETTLE_SECONDS = 2.0
TRACE_DURATION = 0.9
OUTLINE_WIDTH = 2.4
TICK_WIDTH = 3.0


class DoneState:
    state_id = StateId.DONE
    loops = False
    settle_seconds = SETTLE_SECONDS

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        t = min(u, SETTLE_SECONDS)
        p = in_out(clamp(t / TRACE_DURATION))

        draw_background(painter, ctx)

        fill_alpha = 0.14 * (1.0 - clamp((t - 0.9) / 0.7)) * p
        if fill_alpha > 0.0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(ctx.theme.a1, fill_alpha))
            painter.drawPath(pill_body_path())

        if p > 0.0:
            outline = done_outline_path()
            total_len = outline.length()
            dash_on = (total_len * p) / OUTLINE_WIDTH
            dash_off = total_len / OUTLINE_WIDTH
            pen = QPen(ctx.theme.a1, OUTLINE_WIDTH)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setDashPattern([max(dash_on, 0.001), max(dash_off, 1.0)])

            outline_alpha = 1.0 if t <= 1.4 else lerp(1.0, 0.3, clamp((t - 1.4) / 0.6))
            painter.save()
            painter.setOpacity(outline_alpha)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(outline)
            painter.restore()

        s = math.sin(clamp((t - 0.8) / 0.3) * math.pi)
        draw_mascot(
            painter,
            ctx.theme,
            MASCOT_X,
            MASCOT_Y,
            MASCOT_SCALE,
            eye="happy",
            sx=1.0 - 0.05 * s,
            sy=1.0 + 0.08 * s,
        )

        cx = value_center(ctx.show_label)
        tick_frac = out(clamp((t - 0.7) / 0.35))
        if tick_frac > 0.0:
            tick_pen = QPen(ctx.theme.a1, TICK_WIDTH)
            tick_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            tick_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(tick_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            pts = [(cx - 6.0, 27.0), (cx - 1.5, 31.5), (cx + 6.5, 21.5)]
            painter.drawPath(polyline_prefix(pts, tick_frac))

        draw_label(
            painter, ctx, ctx.label_override or "Done", alpha=clamp((t - 0.5) / 0.3)
        )
