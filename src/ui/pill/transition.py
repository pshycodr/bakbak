from dataclasses import replace

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QPixmap

from ui.pill.constants import PILL_H, PILL_W
from ui.pill.context import RenderContext
from ui.pill.draw.background import draw_background
from ui.pill.draw.shapes import pill_clip_path
from ui.pill.easing import clamp, out
from ui.pill.states.base import PillState

SLIDE_DISTANCE = PILL_H * 0.6


class SlideTransition:
    def __init__(self) -> None:
        self._buf_a: QPixmap | None = None
        self._buf_b: QPixmap | None = None
        self._dpr = 0.0

    def _ensure_buffers(self, dpr: float) -> tuple[QPixmap, QPixmap]:
        if self._buf_a is None or self._buf_b is None or abs(self._dpr - dpr) > 1e-3:
            w = round(PILL_W * dpr)
            h = round(PILL_H * dpr)
            self._buf_a = QPixmap(w, h)
            self._buf_b = QPixmap(w, h)
            self._buf_a.setDevicePixelRatio(dpr)
            self._buf_b.setDevicePixelRatio(dpr)
            self._dpr = dpr
        return self._buf_a, self._buf_b

    @staticmethod
    def _render_into(
        buf: QPixmap, state: PillState, u: float, ctx: RenderContext
    ) -> None:
        buf.fill(Qt.GlobalColor.transparent)
        painter = QPainter(buf)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        state.paint(painter, u, ctx)
        painter.end()

    def paint(
        self,
        painter: QPainter,
        old_state: PillState,
        old_u: float,
        old_ctx: RenderContext,
        new_state: PillState,
        new_u: float,
        new_ctx: RenderContext,
        p: float,
        dpr: float = 1.0,
    ) -> None:
        buf_a, buf_b = self._ensure_buffers(dpr)
        self._render_into(
            buf_a, old_state, old_u, replace(old_ctx, with_background=False)
        )
        self._render_into(
            buf_b, new_state, new_u, replace(new_ctx, with_background=False)
        )

        e = out(clamp(p))
        painter.save()
        painter.setClipPath(pill_clip_path())
        draw_background(painter, replace(new_ctx, with_background=True))

        if 1.0 - e > 0.0:
            painter.save()
            painter.setOpacity(1.0 - e)
            painter.drawPixmap(QPointF(0.0, -e * SLIDE_DISTANCE), buf_a)
            painter.restore()

        if e > 0.0:
            painter.save()
            painter.setOpacity(e)
            painter.drawPixmap(QPointF(0.0, (1.0 - e) * SLIDE_DISTANCE), buf_b)
            painter.restore()

        painter.restore()
