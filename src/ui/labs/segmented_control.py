"""Cohesive segmented control matching the bakbak-labs.html pill track."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QWidget


class SegmentedControl(QFrame):
    """Single-choice segmented control rendered inside a soft inset track."""

    value_changed = Signal(str)

    def __init__(
        self,
        options: tuple[tuple[str, str], ...],
        initial_value: str,
        *,
        accessible_prefix: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("LabsSegmentTrack")
        self._value = initial_value
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self.buttons: dict[str, QPushButton] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)

        for value, label in options:
            button = QPushButton(label)
            button.setObjectName("LabsSegmentOption")
            button.setCheckable(True)
            if accessible_prefix:
                button.setAccessibleName(f"{accessible_prefix} {label.lower()}")
            button.clicked.connect(lambda _checked, v=value: self._select(v, emit=True))
            self._group.addButton(button)
            self.buttons[value] = button
            layout.addWidget(button)

        self.set_value(initial_value)

    def value(self) -> str:
        return self._value

    def set_value(self, value: str) -> None:
        fallback = next(iter(self.buttons))
        resolved = value if value in self.buttons else fallback
        self._value = resolved
        self.buttons[resolved].setChecked(True)

    def _select(self, value: str, *, emit: bool) -> None:
        if self._value == value:
            return
        self._value = value
        if emit:
            self.value_changed.emit(value)
