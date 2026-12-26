import math

from PySide6.QtCore import QElapsedTimer, QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QWidget

from ui.onboarding.constants.tokens import (
    COLOR_INK,
    FLOAT_AMPLITUDE_PX,
    FLOAT_PERIOD_MS,
)
from ui.pill.draw.mascot import draw_mascot
from ui.pill.theme import DARK_PILL

_cached_outlined: dict[int, QPixmap] = {}
_cached_complete: dict[tuple[int, bool, bool], QPixmap] = {}


def _tint_alpha(image: QImage, color: QColor) -> QImage:
    tinted = QImage(image.size(), QImage.Format.Format_ARGB32_Premultiplied)
    tinted.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tinted)
    painter.drawImage(0, 0, image)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(tinted.rect(), color)
    painter.end()
    return tinted


def _render_closed_mascot_image(size: int, *, eye: str) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    draw_mascot(
        painter,
        DARK_PILL,
        cx=size * 0.50,
        cy=size * 0.45,
        scale=size * 0.36,
        eye=eye,
    )
    painter.end()
    return image


def get_outlined_mascot(size: int, *, include_shadow: bool = True) -> QPixmap:
    key = size * 2 + (1 if include_shadow else 0)
    cached = _cached_outlined.get(key)
    if cached is not None:
        return cached
    pix = _get_complete_mascot(size, is_happy=False, include_shadow=include_shadow)
    _cached_outlined[key] = pix
    return pix


def draw_mascot_eyes(
    _painter: QPainter,
    _top_left: QPointF,
    _size: float,
    *,
    is_happy: bool,
) -> None:
    del is_happy


def _get_complete_mascot(size: int, *, is_happy: bool, include_shadow: bool) -> QPixmap:
    key = (size, is_happy, include_shadow)
    cached = _cached_complete.get(key)
    if cached is not None:
        return cached
    pad = 16 if include_shadow else 4
    canvas = size + pad * 2
    base = _render_closed_mascot_image(size, eye="happy" if is_happy else "open")
    ink = _tint_alpha(base, QColor(COLOR_INK))
    result = QPixmap(canvas, canvas)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if include_shadow:
        shadow = _tint_alpha(base, QColor(6, 22, 42, 48))
        painter.drawImage(pad, pad + 10, shadow)
    for dx, dy in ((1.8, 0.0), (-1.8, 0.0), (0.0, 1.8), (0.0, -1.8)):
        painter.drawImage(QPointF(pad + dx, pad + dy), ink)
    painter.drawImage(pad, pad, base)
    painter.end()
    _cached_complete[key] = result
    return result


def get_game_mascot(size: int, *, is_happy: bool) -> QPixmap:
    return _get_complete_mascot(size, is_happy=is_happy, include_shadow=False)


class MascotWidget(QWidget):
    def __init__(
        self,
        size: int,
        parent: QWidget | None = None,
        *,
        is_happy: bool = True,
        reduce_motion: bool = False,
    ) -> None:
        super().__init__(parent)
        self._size = size
        self._is_happy = is_happy
        self._reduce_motion = reduce_motion
        self._pad = 16
        self._elapsed = QElapsedTimer()
        self._pixmap = _get_complete_mascot(
            size, is_happy=is_happy, include_shadow=True
        )
        self.setFixedSize(size + self._pad * 2, size + self._pad * 2 + 12)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self.update)
        if not reduce_motion:
            self._elapsed.start()
            self._timer.start()

    def set_reduce_motion(self, *, reduce_motion: bool) -> None:
        self._reduce_motion = reduce_motion
        if reduce_motion:
            self._timer.stop()
            self.update()
        elif not self._timer.isActive() and self.isVisible():
            self._elapsed.start()
            self._timer.start()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._reduce_motion:
            if not self._elapsed.isValid():
                self._elapsed.start()
            if not self._timer.isActive():
                self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _float_offset(self) -> float:
        if self._reduce_motion or not self._elapsed.isValid():
            return 0.0
        phase = (self._elapsed.elapsed() % FLOAT_PERIOD_MS) / FLOAT_PERIOD_MS
        return -FLOAT_AMPLITUDE_PX * (0.5 - 0.5 * math.cos(phase * math.tau))

    def paintEvent(self, _event: QPaintEvent) -> None:
        if self._pixmap.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        y_off = 10.0 + self._float_offset()
        painter.drawPixmap(QPointF(0.0, y_off), self._pixmap)
