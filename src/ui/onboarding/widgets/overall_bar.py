from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from ui.onboarding.constants.tokens import (
    COLOR_AMBER,
    COLOR_GREEN,
    COLOR_SAND,
)


class PillProgressBar(QWidget):
    def __init__(self, height: int = 18, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = 0.0
        self._is_stalled = False
        self._has_border = True
        self.setFixedHeight(height)

    def set_track_style(self, *, has_border: bool) -> None:
        self._has_border = has_border
        self.update()

    def set_value(self, fraction: float, *, is_stalled: bool = False) -> None:
        self._value = max(0.0, min(1.0, fraction))
        self._is_stalled = is_stalled
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        radius = self.height() / 2.0
        rect = QRectF(0.0, 0.0, float(self.width()), float(self.height()))
        track = QColor(COLOR_SAND) if self._has_border else QColor(0, 0, 0, 26)
        painter.setPen(
            QPen(QColor(6, 22, 42, 36), 1.5)
            if self._has_border
            else QPen(QColor(0, 0, 0, 0))
        )
        painter.setBrush(track)
        painter.drawRoundedRect(rect.adjusted(0.75, 0.75, -0.75, -0.75), radius, radius)

        if self._value > 0.001:
            fill_w = (
                max(self.height(), rect.width() * self._value)
                if self._value > 0.02
                else rect.width() * self._value
            )
            fill_rect = QRectF(0.0, 0.0, min(rect.width(), fill_w), rect.height())
            painter.setPen(QPen(QColor(0, 0, 0, 0)))
            painter.setBrush(QColor(COLOR_AMBER if self._is_stalled else COLOR_GREEN))
            painter.drawRoundedRect(fill_rect, radius, radius)
