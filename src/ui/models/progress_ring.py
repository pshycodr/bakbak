from PySide6.QtCore import QElapsedTimer, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QHideEvent, QPainter, QPaintEvent, QPen, QShowEvent
from PySide6.QtWidgets import QWidget

from constants.settings import settings
from ui.theme import get_theme


class ProgressRing(QWidget):
    def __init__(self, size: int = 36, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._progress: float | None = None
        self._active = False
        self._theme: dict[str, str] | None = None
        self._elapsed = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self.update)

    def has_active_timer(self) -> bool:
        return self._timer.isActive()

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.update()

    def set_progress(self, fraction: float | None, active: bool) -> None:
        self._progress = max(0.0, min(1.0, fraction)) if fraction is not None else None
        self._active = active
        self._sync_timer()
        self.update()

    def _sync_timer(self) -> None:
        should_run = (
            self._active
            and self.isVisible()
            and not settings.reduce_motion
            and self._progress is None
        )
        if should_run:
            if not self._elapsed.isValid():
                self._elapsed.start()
            if not self._timer.isActive():
                self._timer.start()
        elif self._timer.isActive():
            self._timer.stop()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._sync_timer()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        if self._timer.isActive():
            self._timer.stop()

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        theme = self._theme or get_theme(settings.theme)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        margin = 2.5
        rect = QRectF(
            margin,
            margin,
            self.width() - 2 * margin,
            self.height() - 2 * margin,
        )
        track_pen = QPen(QColor(theme["line"]))
        track_pen.setWidthF(2.5)
        painter.setPen(track_pen)
        painter.drawEllipse(rect)

        fg_pen = QPen(QColor(theme["accent_fill"]))
        fg_pen.setWidthF(2.8)
        fg_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(fg_pen)

        if self._progress is not None:
            span = -round(self._progress * 360 * 16)
            painter.drawArc(rect, 90 * 16, span)
            return

        if self._active:
            ms = self._elapsed.elapsed() if self._elapsed.isValid() else 0
            start_deg = round((ms * 0.25) % 360)
            painter.drawArc(rect, (90 - start_deg) * 16, -90 * 16)
