import math

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QImage,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from system.paths import assets_dir
from ui.onboarding.constants.tokens import (
    COLOR_INK,
    FLOAT_AMPLITUDE_PX,
    FLOAT_PERIOD_MS,
)

_MASCOT_COORD_W = 600.0
_MASCOT_COORD_H = 603.0
_EYE_CENTERS: tuple[tuple[float, float], ...] = ((238.0, 253.0), (332.0, 229.0))
_cached_body: QImage | None = None
_cached_outlined: dict[int, QPixmap] = {}
_cached_complete: dict[tuple[int, bool, bool], QPixmap] = {}


def load_mascot_body() -> QImage:
    global _cached_body
    if _cached_body is None:
        path = assets_dir() / "mascot-body.png"
        _cached_body = QImage(str(path)) if path.is_file() else QImage()
    return _cached_body


def _tint_alpha(image: QImage, color: QColor) -> QImage:
    tinted = QImage(image.size(), QImage.Format.Format_ARGB32_Premultiplied)
    tinted.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tinted)
    painter.drawImage(0, 0, image)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(tinted.rect(), color)
    painter.end()
    return tinted


def get_outlined_mascot(size: int, *, include_shadow: bool = True) -> QPixmap:
    key = size * 2 + (1 if include_shadow else 0)
    if key in _cached_outlined:
        return _cached_outlined[key]
    body = load_mascot_body()
    if body.isNull():
        return QPixmap()
    pad = 16 if include_shadow else 4
    canvas = size + pad * 2
    result = QPixmap(canvas, canvas)
    result.fill(Qt.GlobalColor.transparent)
    scaled = body.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    ink = _tint_alpha(scaled, QColor(COLOR_INK))
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if include_shadow:
        shadow = _tint_alpha(scaled, QColor(6, 22, 42, 48))
        painter.drawImage(pad, pad + 10, shadow)
    for dx, dy in ((1.5, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.0, -1.5)):
        painter.drawImage(QPointF(pad + dx, pad + dy), ink)
    painter.drawImage(pad, pad, scaled)
    painter.end()
    _cached_outlined[key] = result
    return result


def draw_mascot_eyes(
    painter: QPainter,
    top_left: QPointF,
    size: float,
    *,
    is_happy: bool,
) -> None:
    painter.save()
    painter.translate(top_left)
    painter.scale(size / _MASCOT_COORD_W, size / _MASCOT_COORD_H)
    ink = QColor(COLOR_INK)
    if is_happy:
        pen = QPen(ink, 19.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for ex, ey in _EYE_CENTERS:
            path = QPainterPath()
            path.moveTo(ex - 30.0, ey + 14.0)
            path.quadTo(ex, ey - 38.0, ex + 30.0, ey + 8.0)
            painter.drawPath(path)
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ink)
        for ex, ey in _EYE_CENTERS:
            painter.save()
            painter.translate(ex, ey)
            painter.rotate(math.degrees(-0.17))
            painter.drawEllipse(QRectF(-21.0, -44.0, 42.0, 88.0))
            painter.restore()
    painter.restore()


def _get_complete_mascot(size: int, *, is_happy: bool, include_shadow: bool) -> QPixmap:
    key = (size, is_happy, include_shadow)
    cached = _cached_complete.get(key)
    if cached is not None:
        return cached
    base = get_outlined_mascot(size, include_shadow=include_shadow)
    if base.isNull():
        return base
    pad = 16 if include_shadow else 4
    result = QPixmap(base)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    draw_mascot_eyes(
        painter,
        QPointF(float(pad), float(pad)),
        float(size),
        is_happy=is_happy,
    )
    painter.end()
    _cached_complete[key] = result
    return result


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
