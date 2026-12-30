"""Shared alignment helpers for compact Labs feature cards."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

# Compact label column sized for 2-column feature cards.
LABEL_COLUMN_WIDTH = 104
CONTROL_GAP = 10


def make_field_label(text: str, *, width: int = LABEL_COLUMN_WIDTH) -> QLabel:
    label = QLabel(text)
    label.setObjectName("FieldLabel")
    label.setFixedWidth(width)
    label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    return label


def make_field_row(
    label_text: str,
    control: QWidget,
    *,
    label_width: int = LABEL_COLUMN_WIDTH,
) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(CONTROL_GAP)
    row.addWidget(make_field_label(label_text, width=label_width))
    row.addWidget(control, 1 if control.objectName() == "LabsInput" else 0)
    if control.objectName() != "LabsInput":
        row.addStretch(1)
    return row
