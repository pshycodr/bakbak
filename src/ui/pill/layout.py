from PySide6.QtCore import QRectF

from ui.pill.constants import (
    LABEL_CENTER_Y,
    LABEL_RIGHT,
    PILL_H,
    VALUE_X0,
    VALUE_X1_NO_LABEL,
    VALUE_X1_WITH_LABEL,
)


def value_x1(show_label: bool) -> float:
    return float(VALUE_X1_WITH_LABEL if show_label else VALUE_X1_NO_LABEL)


def value_center(show_label: bool) -> float:
    return (VALUE_X0 + value_x1(show_label)) / 2.0


def label_rect() -> QRectF:
    left = float(VALUE_X1_WITH_LABEL)
    width = float(LABEL_RIGHT - left)
    top = LABEL_CENTER_Y - PILL_H / 2.0
    return QRectF(left, top, width, float(PILL_H))
