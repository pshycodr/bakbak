import math

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from ui.onboarding.constants.languages import LANGUAGE_OPTIONS
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_INK,
    COLOR_LIME,
    COLOR_PALE,
    COLOR_WHITE,
    PILL_CENTER_X,
    PILL_CENTER_Y,
    PILL_GLOW_MS,
    PILL_RADIUS_X,
    PILL_RADIUS_Y,
)
from ui.onboarding.types.models import LanguageOption
from ui.onboarding.utils.fonts import script_font

_PILL_PAD_X = 16
_PILL_PAD_Y = 8
_PILL_RADIUS = 16.0
_PILL_SHADOW = 4.0
_PILL_BORDER = 2.5
_GLOW_MARGIN = 36


def _lerp_color(start: QColor, end: QColor, t: float) -> QColor:
    inv = 1.0 - t
    return QColor(
        round(start.red() * inv + end.red() * t),
        round(start.green() * inv + end.green() * t),
        round(start.blue() * inv + end.blue() * t),
        round(start.alpha() * inv + end.alpha() * t),
    )


class LanguagePill(QWidget):
    clicked = Signal(int)

    def __init__(
        self,
        index: int,
        option: LanguageOption,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.index = index
        self.option = option
        self._base_fill = QColor(COLOR_WHITE if index % 2 == 0 else COLOR_PALE)
        self._active_fill = QColor(COLOR_LIME)
        self._glow_t = 0.0
        self._font = script_font(option.font_key, 18, QFont.Weight.ExtraBold)
        metrics = QFontMetrics(self._font)
        self.pill_width = metrics.horizontalAdvance(option.label) + _PILL_PAD_X * 2 + 6
        self.pill_height = max(42, metrics.height() + _PILL_PAD_Y * 2)
        self.setFixedSize(
            self.pill_width + _GLOW_MARGIN * 2,
            self.pill_height + _GLOW_MARGIN * 2 + int(_PILL_SHADOW),
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"glowProgress", self)
        self._anim.setDuration(PILL_GLOW_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def get_glow_progress(self) -> float:
        return self._glow_t

    def set_glow_progress(self, value: float) -> None:
        self._glow_t = max(0.0, min(1.0, value))
        self.update()

    glowProgress = Property(float, get_glow_progress, set_glow_progress)

    def set_active(self, *, is_active: bool, instant: bool = False) -> None:
        target = 1.0 if is_active else 0.0
        self._anim.stop()
        if instant:
            self._glow_t = target
            self.update()
            return
        self._anim.setStartValue(self._glow_t)
        self._anim.setEndValue(target)
        self._anim.start()

    def pill_body_rect(self) -> QRectF:
        return QRectF(
            float(_GLOW_MARGIN),
            float(_GLOW_MARGIN),
            float(self.pill_width),
            float(self.pill_height),
        )

    def mousePressEvent(self, event) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.pill_body_rect().contains(event.position())
        ):
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.pill_body_rect().contains(event.position())
        ):
            self.clicked.emit(self.index)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.pill_body_rect()

        if self._glow_t > 0.01:
            self._paint_glow(painter, rect, self._glow_t)

        ink = QColor(COLOR_INK)
        shadow_rect = rect.translated(0.0, _PILL_SHADOW)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ink)
        painter.drawRoundedRect(shadow_rect, _PILL_RADIUS, _PILL_RADIUS)

        fill = _lerp_color(self._base_fill, self._active_fill, self._glow_t)
        painter.setBrush(fill)
        painter.setPen(QPen(ink, _PILL_BORDER))
        painter.drawRoundedRect(rect, _PILL_RADIUS, _PILL_RADIUS)

        painter.setFont(self._font)
        painter.setPen(ink)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.option.label)

    @staticmethod
    def _paint_glow(painter: QPainter, rect: QRectF, strength: float) -> None:
        painter.save()
        for spread, alpha in ((22.0, 26), (14.0, 48), (9.0, 82), (5.0, 128)):
            glow_rect = rect.adjusted(
                -spread, -spread, spread, spread + _PILL_SHADOW * 0.5
            )
            color = QColor(80, 239, 167, round(alpha * strength))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(
                glow_rect, _PILL_RADIUS + spread * 0.65, _PILL_RADIUS + spread * 0.65
            )
        painter.restore()


class PillRing(QWidget):
    pill_clicked = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self.pills: list[LanguagePill] = []
        count = len(LANGUAGE_OPTIONS)
        for index, option in enumerate(LANGUAGE_OPTIONS):
            pill = LanguagePill(index, option, self)
            angle = (index / count) * math.tau - math.pi / 2.0
            cx = PILL_CENTER_X + math.cos(angle) * PILL_RADIUS_X
            cy = PILL_CENTER_Y + math.sin(angle) * PILL_RADIUS_Y
            top_left = QPointF(
                cx - pill.pill_width / 2.0 - _GLOW_MARGIN,
                cy - pill.pill_height / 2.0 - _GLOW_MARGIN,
            )
            pill.move(round(top_left.x()), round(top_left.y()))
            pill.clicked.connect(self.pill_clicked.emit)
            self.pills.append(pill)

    def set_active_index(self, active: int, *, instant: bool = False) -> None:
        for index, pill in enumerate(self.pills):
            pill.set_active(is_active=(index == active), instant=instant)
