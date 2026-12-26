from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import (
    QGraphicsBlurEffect,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QWidget,
)

from ui.onboarding.constants.tokens import (
    COLOR_INK,
    WORD_BLUR_PX,
    WORD_ENTER_MS,
    WORD_EXIT_MS,
    WORD_SLIDE_PX,
)
from ui.onboarding.utils.fonts import script_font

_word_cache: dict[tuple[str, str, int, int], tuple[QPixmap, QPixmap]] = {}


def _render_word_pixmap(text: str, font_key: str, width: int, height: int) -> QPixmap:
    pix = QPixmap(width, height)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    font = script_font(font_key, 56, QFont.Weight.ExtraBold, letter_spacing_em=-0.03)
    painter.setFont(font)
    painter.setPen(QColor(COLOR_INK))
    painter.drawText(
        QRectF(0.0, 0.0, float(width), float(height)),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        text,
    )
    painter.end()
    return pix


def _blur_pixmap(source: QPixmap, radius: float) -> QPixmap:
    if radius <= 0.1 or source.isNull():
        return source
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(source)
    blur = QGraphicsBlurEffect()
    blur.setBlurRadius(radius)
    item.setGraphicsEffect(blur)
    scene.addItem(item)
    output = QPixmap(source.size())
    output.fill(Qt.GlobalColor.transparent)
    painter = QPainter(output)
    scene.render(painter, QRectF(output.rect()), QRectF(source.rect()))
    painter.end()
    return output


def _get_word_pair(
    text: str, font_key: str, width: int, height: int
) -> tuple[QPixmap, QPixmap]:
    key = (text, font_key, width, height)
    cached = _word_cache.get(key)
    if cached is not None:
        return cached
    sharp = _render_word_pixmap(text, font_key, width, height)
    blurred = _blur_pixmap(sharp, WORD_BLUR_PX)
    _word_cache[key] = (sharp, blurred)
    return sharp, blurred


class RotatingWord(QWidget):
    def __init__(
        self,
        initial_text: str,
        initial_font_key: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._width = 270
        self._height = 84
        self.setFixedSize(self._width, self._height)
        self._text = initial_text
        self._font_key = initial_font_key
        self._pending_text: str | None = None
        self._pending_font_key: str | None = None
        self._phase = "idle"
        self._opacity = 1.0
        self._offset_x = 0.0
        self._blur_t = 0.0
        self._sharp_pix, self._blur_pix = _get_word_pair(
            initial_text, initial_font_key, self._width, self._height
        )

        self._anim = QVariantAnimation(self)
        self._anim.valueChanged.connect(self._on_anim_value)
        self._anim.finished.connect(self._on_anim_finished)

    def current_text(self) -> str:
        return self._text

    def prewarm(self, words: list[tuple[str, str]]) -> None:
        for text, font_key in words:
            _get_word_pair(text, font_key, self._width, self._height)

    def transition_to(
        self, text: str, font_key: str, *, reduce_motion: bool = False
    ) -> None:
        self._anim.stop()
        if reduce_motion:
            self._apply_word(text, font_key)
            self._phase = "idle"
            self._opacity = 1.0
            self._offset_x = 0.0
            self._blur_t = 0.0
            self.update()
            return
        self._pending_text = text
        self._pending_font_key = font_key
        _get_word_pair(text, font_key, self._width, self._height)
        self._phase = "exit"
        self._anim.setDuration(WORD_EXIT_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _apply_word(self, text: str, font_key: str) -> None:
        self._text = text
        self._font_key = font_key
        self._sharp_pix, self._blur_pix = _get_word_pair(
            text, font_key, self._width, self._height
        )

    def _on_anim_value(self, value: object) -> None:
        t = float(value) if isinstance(value, (int, float)) else 0.0
        if self._phase == "exit":
            self._opacity = 1.0 - t
            self._offset_x = -WORD_SLIDE_PX * t
            self._blur_t = t
        elif self._phase == "enter":
            self._opacity = t
            self._offset_x = WORD_SLIDE_PX * (1.0 - t)
            self._blur_t = 1.0 - t
        self.update()

    def _on_anim_finished(self) -> None:
        if self._phase == "exit":
            if self._pending_text is not None and self._pending_font_key is not None:
                self._apply_word(self._pending_text, self._pending_font_key)
            self._pending_text = None
            self._pending_font_key = None
            self._phase = "enter"
            curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
            curve.addCubicBezierSegment(
                QPointF(0.16, 1.0), QPointF(0.3, 1.0), QPointF(1.0, 1.0)
            )
            self._anim.setDuration(WORD_ENTER_MS)
            self._anim.setEasingCurve(curve)
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.start()
        else:
            self._phase = "idle"
            self._opacity = 1.0
            self._offset_x = 0.0
            self._blur_t = 0.0
            self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipRect(self.rect())
        if self._opacity <= 0.001:
            return
        if self._blur_t < 0.99:
            painter.setOpacity(self._opacity * (1.0 - self._blur_t))
            painter.drawPixmap(QPointF(self._offset_x, 0.0), self._sharp_pix)
        if self._blur_t > 0.01:
            painter.setOpacity(self._opacity * self._blur_t)
            painter.drawPixmap(QPointF(self._offset_x, 0.0), self._blur_pix)
