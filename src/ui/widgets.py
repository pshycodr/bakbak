from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QEvent,
    QObject,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ui.theme import get_theme

_MODIFIER_KEYS = {
    Qt.Key.Key_Control,
    Qt.Key.Key_Shift,
    Qt.Key.Key_Alt,
    Qt.Key.Key_Meta,
    Qt.Key.Key_Super_L,
    Qt.Key.Key_Super_R,
    Qt.Key.Key_AltGr,
}

_KEY_NAMES = {
    Qt.Key.Key_Space: "space",
    Qt.Key.Key_Tab: "tab",
    Qt.Key.Key_Return: "enter",
    Qt.Key.Key_Enter: "enter",
    Qt.Key.Key_Backspace: "backspace",
    Qt.Key.Key_CapsLock: "capslock",
    Qt.Key.Key_Minus: "minus",
    Qt.Key.Key_Equal: "equal",
    Qt.Key.Key_Comma: "comma",
    Qt.Key.Key_Period: "dot",
    Qt.Key.Key_Slash: "slash",
    Qt.Key.Key_Semicolon: "semicolon",
    Qt.Key.Key_Apostrophe: "apostrophe",
    Qt.Key.Key_BracketLeft: "leftbrace",
    Qt.Key.Key_BracketRight: "rightbrace",
    Qt.Key.Key_Backslash: "backslash",
    Qt.Key.Key_QuoteLeft: "grave",
}


class ToggleSwitch(QAbstractButton):
    """Animated pill toggle switch with keyboard focus ring."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(50, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._offset = 0.0
        self._theme = get_theme()
        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.update()

    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, value: float) -> None:
        self._offset = value
        self.update()

    offset = Property(float, _get_offset, _set_offset)

    def setChecked(self, checked: bool) -> None:
        super().setChecked(checked)
        self._offset = 1.0 if checked else 0.0
        self.update()

    def _animate(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._offset)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def sizeHint(self) -> QSize:
        return QSize(50, 28)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        track = QRectF(2, 2, self.width() - 4, self.height() - 4)
        if self.isChecked():
            bg = QColor(self._theme["accent_fill"])
        else:
            bg = QColor(self._theme["muted"])
            bg.setAlphaF(0.35)
        if not self.isEnabled():
            bg.setAlphaF(0.45)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(track, track.height() / 2, track.height() / 2)

        if self.hasFocus():
            p.setPen(QPen(QColor(self._theme["accent"]), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(
                QRectF(1, 1, self.width() - 2, self.height() - 2),
                (self.height() - 2) / 2,
                (self.height() - 2) / 2,
            )

        knob_d = track.height() - 4
        x_min = track.left() + 2
        x_max = track.right() - knob_d - 2
        kx = x_min + (x_max - x_min) * self._offset
        p.setPen(Qt.PenStyle.NoPen)
        knob_color = (
            QColor(self._theme["on_accent"])
            if self.isChecked()
            else QColor(self._theme["surface"])
        )
        p.setBrush(knob_color)
        p.drawEllipse(QRectF(kx, track.top() + 2, knob_d, knob_d))
        p.end()


def _qt_key_to_name(key: int) -> str | None:
    if key in _KEY_NAMES:
        return _KEY_NAMES[key]
    if Qt.Key.Key_A <= key <= Qt.Key.Key_Z:
        return chr(key).lower()
    if Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
        return chr(key)
    if Qt.Key.Key_F1 <= key <= Qt.Key.Key_F12:
        return f"f{key - Qt.Key.Key_F1 + 1}"
    return None


class ShortcutRecorder(QPushButton):
    """Push-to-talk shortcut capture button rejecting modifier-only chords."""

    shortcut_changed = Signal(str)
    validation_failed = Signal(str)

    def __init__(self, shortcut: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ControlButton")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._shortcut = shortcut
        self._capturing = False
        self._sync_label()
        self.clicked.connect(self._toggle_capture)

    def set_shortcut(self, shortcut: str) -> None:
        self._shortcut = shortcut
        self._stop_capture()

    def _toggle_capture(self) -> None:
        if self._capturing:
            self._stop_capture()
        else:
            self._capturing = True
            self.setProperty("recording", True)
            self.style().unpolish(self)
            self.style().polish(self)
            self.setText("Press shortcut... (Esc cancels)")

    def _stop_capture(self) -> None:
        self._capturing = False
        self.setProperty("recording", False)
        self.style().unpolish(self)
        self.style().polish(self)
        self._sync_label()

    def _sync_label(self) -> None:
        self.setText(self._shortcut.replace("+", " + "))

    def focusOutEvent(self, event) -> None:
        if self._capturing:
            self._stop_capture()
        super().focusOutEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not self._capturing:
            super().keyPressEvent(event)
            return

        key = Qt.Key(event.key())
        if key == Qt.Key.Key_Escape:
            self._stop_capture()
            return

        if key in _MODIFIER_KEYS:
            self.validation_failed.emit(
                "Add a non-modifier key to complete the shortcut"
            )
            return

        key_name = _qt_key_to_name(key)
        if key_name is None:
            self.validation_failed.emit("Unsupported key for global shortcut")
            return

        mods = event.modifiers()
        parts: list[str] = []
        if mods & Qt.KeyboardModifier.ControlModifier:
            parts.append("ctrl")
        if mods & Qt.KeyboardModifier.AltModifier:
            parts.append("alt")
        if mods & Qt.KeyboardModifier.ShiftModifier:
            parts.append("shift")
        if mods & Qt.KeyboardModifier.MetaModifier:
            parts.append("super")
        parts.append(key_name)

        chord = "+".join(parts)
        self._shortcut = chord
        self._stop_capture()
        self.shortcut_changed.emit(chord)


class SettingRow(QWidget):
    """Standard row with title, helper description, optional status badge, and control."""

    def __init__(
        self,
        title: str,
        helper: str,
        control: QWidget,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(8)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("SettingTitle")
        title_row.addWidget(self.title_label)

        self.badge_label = QLabel()
        self.badge_label.setObjectName("EnvBadge")
        self.badge_label.hide()
        title_row.addWidget(self.badge_label)
        title_row.addStretch(1)

        self.helper_label = QLabel(helper)
        self.helper_label.setObjectName("SettingHelper")
        self.helper_label.setWordWrap(True)

        self.status_label = QLabel()
        self.status_label.setObjectName("StatusNote")
        self.status_label.setWordWrap(True)
        self.status_label.hide()

        text_col.addLayout(title_row)
        text_col.addWidget(self.helper_label)
        text_col.addWidget(self.status_label)

        self.control = control
        root.addLayout(text_col, 1)
        root.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_env_locked(self, env_name: str | None) -> None:
        if env_name:
            self.control.setEnabled(False)
            self.badge_label.setText(f"Overridden by {env_name}")
            self.badge_label.show()
        else:
            self.control.setEnabled(True)
            self.badge_label.hide()

    def set_status_note(self, text: str) -> None:
        if text:
            self.status_label.setText(text)
            self.status_label.show()
        else:
            self.status_label.hide()


class SettingCard(QFrame):
    """Rounded card grouping related setting rows with 8px spacing."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SettingCard")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(20, 16, 20, 16)
        self._layout.setSpacing(14)
        self._rows: list[tuple[QFrame | None, QWidget]] = []

    def add_row(self, widget: QWidget) -> None:
        divider: QFrame | None = None
        if self._rows:
            divider = QFrame()
            divider.setObjectName("CardDivider")
            divider.setFrameShape(QFrame.Shape.HLine)
            self._layout.addWidget(divider)
        self._rows.append((divider, widget))
        widget.installEventFilter(self)
        self._layout.addWidget(widget)
        self.sync_dividers()

    def sync_dividers(self) -> None:
        has_visible_above = False
        for divider, row in self._rows:
            row_visible = not row.isHidden()
            if divider is not None:
                divider.setVisible(row_visible and has_visible_above)
            if row_visible:
                has_visible_above = True

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.ShowToParent,
            QEvent.Type.HideToParent,
        ):
            self.sync_dividers()
        return super().eventFilter(watched, event)


class AnimatedStackedWidget(QStackedWidget):
    """Stacked widget with a subtle fade transition when switching pages."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(1.0)
        self.setGraphicsEffect(self._effect)
        self._anim = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def setCurrentIndex(self, index: int) -> None:
        if index == self.currentIndex():
            return
        super().setCurrentIndex(index)
        self._anim.stop()
        self._anim.setStartValue(0.65)
        self._anim.setEndValue(1.0)
        self._anim.start()


class SegmentedControl(QWidget):
    """Horizontal segmented button group with keyboard focus and single selection."""

    changed = Signal(str)

    def __init__(
        self, options: list[tuple[str, str]], parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._buttons: list[tuple[str, QPushButton]] = []
        self._value = options[0][0] if options else ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        for key, label in options:
            btn = QPushButton(label)
            btn.setObjectName("SegmentButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            btn.clicked.connect(lambda _=False, k=key: self._select(k, emit=True))
            self._buttons.append((key, btn))
            layout.addWidget(btn)

        self.set_value(self._value)

    def value(self) -> str:
        return self._value

    def set_value(self, value: str) -> None:
        self._value = value
        for key, btn in self._buttons:
            btn.setChecked(key == value)

    def _select(self, value: str, emit: bool) -> None:
        if value == self._value:
            self.set_value(value)
            return
        self.set_value(value)
        if emit:
            self.changed.emit(value)
