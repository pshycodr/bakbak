from PySide6.QtGui import QColor, QPainter

from ui.pill.context import RenderContext
from ui.pill.draw.label import draw_label
from ui.pill.handsfree.constants import LABEL_SHIFT_Y


def swap_labels(
    painter: QPainter,
    ctx: RenderContext,
    old_text: str,
    new_text: str,
    progress: float,
    multiplier: float = 1.0,
    new_color: QColor | None = None,
) -> None:
    draw_label(
        painter,
        ctx,
        old_text,
        alpha=(1.0 - progress) * multiplier,
        dy=-LABEL_SHIFT_Y * progress,
    )
    draw_label(
        painter,
        ctx,
        new_text,
        alpha=progress * multiplier,
        color=new_color,
        dy=LABEL_SHIFT_Y * (1.0 - progress),
    )
