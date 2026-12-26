from PySide6.QtGui import QPainter

from ui.pill.context import RenderContext
from ui.pill.handsfree.cancel_shake import draw_cancel_shake
from ui.pill.handsfree.constants import CANCEL_TOTAL_SECONDS
from ui.pill.states.base import StateId


class CancelledState:
    state_id = StateId.CANCELLED
    loops = False
    settle_seconds = CANCEL_TOTAL_SECONDS

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None:
        hf = ctx.hands_free
        elapsed = hf.cancel_seconds if hf and hf.cancel_seconds is not None else u
        enter_s = hf.enter_seconds if hf else None
        draw_cancel_shake(painter, ctx, elapsed, enter_s)
