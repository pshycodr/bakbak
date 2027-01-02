from PySide6.QtCore import QEvent, QObject, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QWidget,
)

from ui.theme import get_theme, svg_icon

STEPPER_WIDTH = 160
STEPPER_HEIGHT = 38
STEPPER_BUTTON_WIDTH = 38
_ICON_SIZE = 14
_REPEAT_DELAY_MS = 350
_REPEAT_INTERVAL_MS = 60


class NumberStepper(QFrame):
    """Unified numeric stepper with explicit minus/plus buttons and shared width."""

    valueChanged = Signal(int)

    def __init__(
        self,
        *,
        label: str = "value",
        width: int = STEPPER_WIDTH,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("StepperFrame")
        self.setFixedWidth(width)
        self.setFixedHeight(STEPPER_HEIGHT)
        self.setProperty("focused", False)
        self._theme = get_theme()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.decrease_button = self._make_button(
            object_name="StepperDec",
            accessible_name=f"Decrease {label}",
        )
        self.increase_button = self._make_button(
            object_name="StepperInc",
            accessible_name=f"Increase {label}",
        )

        self.spin_box = QSpinBox(self)
        self.spin_box.setObjectName("StepperInput")
        self.spin_box.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.spin_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_box.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.spin_box.setAccessibleName(label)
        self.spin_box.installEventFilter(self)

        self.decrease_button.clicked.connect(self.spin_box.stepDown)
        self.increase_button.clicked.connect(self.spin_box.stepUp)
        self.spin_box.valueChanged.connect(self._on_value_changed)

        layout.addWidget(self.decrease_button)
        layout.addWidget(self.spin_box, 1)
        layout.addWidget(self.increase_button)

        self._refresh_icons()
        self._sync_button_states()

    @staticmethod
    def _make_button(*, object_name: str, accessible_name: str) -> QPushButton:
        btn = QPushButton()
        btn.setObjectName(object_name)
        btn.setFixedWidth(STEPPER_BUTTON_WIDTH)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        btn.setAutoRepeat(True)
        btn.setAutoRepeatDelay(_REPEAT_DELAY_MS)
        btn.setAutoRepeatInterval(_REPEAT_INTERVAL_MS)
        btn.setAccessibleName(accessible_name)
        btn.setToolTip(accessible_name)
        btn.setIconSize(QSize(_ICON_SIZE, _ICON_SIZE))
        return btn

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.spin_box and event.type() in (
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
        ):
            self.setProperty("focused", event.type() == QEvent.Type.FocusIn)
            self.style().unpolish(self)
            self.style().polish(self)
        return super().eventFilter(watched, event)

    def _on_value_changed(self, value: int) -> None:
        self._sync_button_states()
        self.valueChanged.emit(value)

    def _refresh_icons(self) -> None:
        fg = self._theme["text"]
        muted = self._theme["muted"]
        dec_color = fg if self.decrease_button.isEnabled() else muted
        inc_color = fg if self.increase_button.isEnabled() else muted
        self.decrease_button.setIcon(svg_icon("minus", dec_color, _ICON_SIZE))
        self.increase_button.setIcon(svg_icon("plus", inc_color, _ICON_SIZE))

    def _sync_button_states(self) -> None:
        enabled = self.isEnabled()
        val = self.spin_box.value()
        self.decrease_button.setEnabled(enabled and val > self.spin_box.minimum())
        self.increase_button.setEnabled(enabled and val < self.spin_box.maximum())
        self._refresh_icons()

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self._refresh_icons()

    def setEnabled(self, enabled: bool) -> None:
        super().setEnabled(enabled)
        self.spin_box.setEnabled(enabled)
        self._sync_button_states()

    def value(self) -> int:
        return self.spin_box.value()

    def setValue(self, value: int) -> None:
        self.spin_box.setValue(value)
        self._sync_button_states()

    def setRange(self, minimum: int, maximum: int) -> None:
        self.spin_box.setRange(minimum, maximum)
        self._sync_button_states()

    def minimum(self) -> int:
        return self.spin_box.minimum()

    def maximum(self) -> int:
        return self.spin_box.maximum()

    def setSingleStep(self, step: int) -> None:
        self.spin_box.setSingleStep(step)

    def setSuffix(self, suffix: str) -> None:
        self.spin_box.setSuffix(suffix)
