from PySide6.QtCore import QEasingCurve, QPropertyAnimation
from PySide6.QtWidgets import QVBoxLayout, QWidget

_EXPAND_DURATION_MS = 220
_COLLAPSE_DURATION_MS = 160
_UNLIMITED_HEIGHT = 16_777_215


class CollapsibleSection(QWidget):
    """Smoothly animates content height open and closed without opacity nesting."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._is_open = False
        self._reduce_motion = False

        self._outer = QVBoxLayout(self)
        self._outer.setContentsMargins(0, 0, 0, 0)
        self._outer.setSpacing(0)

        self._content = QWidget(self)
        self._outer.addWidget(self._content)

        self._animation = QPropertyAnimation(self, b"maximumHeight", self)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.finished.connect(self._on_animation_finished)

        self.setMaximumHeight(0)
        self.setVisible(False)

    def content_widget(self) -> QWidget:
        return self._content

    def is_expanded(self) -> bool:
        return self._is_open

    def set_reduce_motion(self, *, enabled: bool) -> None:
        self._reduce_motion = enabled

    def set_expanded(self, *, is_open: bool, animate: bool = True) -> None:
        if is_open == self._is_open and not self._animation.state():
            return
        self._is_open = is_open
        self._animation.stop()

        if not animate or self._reduce_motion:
            self.setVisible(is_open)
            self.setMaximumHeight(_UNLIMITED_HEIGHT if is_open else 0)
            return

        if is_open:
            self.setVisible(True)
            target_height = max(self._content.sizeHint().height(), 1)
            start_height = self.height() if self.isVisible() else 0
            self._animation.setDuration(_EXPAND_DURATION_MS)
            self._animation.setStartValue(min(start_height, target_height))
            self._animation.setEndValue(target_height)
            self._animation.start()
            return

        start_height = self.height()
        if start_height <= 0:
            self.setVisible(False)
            self.setMaximumHeight(0)
            return
        self._animation.setDuration(_COLLAPSE_DURATION_MS)
        self._animation.setStartValue(start_height)
        self._animation.setEndValue(0)
        self._animation.start()

    def _on_animation_finished(self) -> None:
        if self._is_open:
            self.setMaximumHeight(_UNLIMITED_HEIGHT)
            return
        self.setMaximumHeight(0)
        self.setVisible(False)
