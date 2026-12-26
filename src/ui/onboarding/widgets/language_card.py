from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRectF,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from ui.onboarding.constants.tokens import (
    CARD_HOVER_LIFT_PX,
    CARD_HOVER_MS,
    COLOR_GREEN,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_PALE,
    COLOR_WHITE,
)
from ui.onboarding.types.models import LanguageOption
from ui.onboarding.utils.fonts import body_font, script_font

_CARD_WIDTH = 211
_CARD_HEIGHT = 72
_SHADOW_MAX = 6.0
_RADIUS = 22.0


class LanguageCard(QWidget):
    toggled = Signal(str)

    def __init__(
        self,
        option: LanguageOption,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.option = option
        self._selected = False
        self._hover_t = 0.0
        self.setFixedSize(_CARD_WIDTH, _CARD_HEIGHT + int(_SHADOW_MAX) + 4)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._native_font = script_font(option.font_key, 20, QFont.Weight.Bold)
        self._english_font = body_font(13, QFont.Weight.DemiBold)
        self._hover_anim = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_anim.setDuration(CARD_HOVER_MS)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def get_hover_progress(self) -> float:
        return self._hover_t

    def set_hover_progress(self, value: float) -> None:
        self._hover_t = max(0.0, min(1.0, value))
        self.update()

    hoverProgress = Property(float, get_hover_progress, set_hover_progress)

    def is_selected(self) -> bool:
        return self._selected

    def set_selected(self, *, is_selected: bool) -> None:
        if self._selected == is_selected:
            return
        self._selected = is_selected
        self.update()

    def enterEvent(self, event) -> None:
        if self.isEnabled():
            self._animate_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._animate_hover(0.0)
        super().leaveEvent(event)

    def _animate_hover(self, target: float) -> None:
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def mousePressEvent(self, event) -> None:
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if (
            self.isEnabled()
            and event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.toggled.emit(self.option.code)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            painter.setOpacity(0.55)
        lift = -CARD_HOVER_LIFT_PX * self._hover_t
        top = 4.0 + lift
        rect = QRectF(1.0, top, _CARD_WIDTH - 2.0, _CARD_HEIGHT - 2.0)

        ink = QColor(COLOR_INK)
        if self._selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(ink)
            painter.drawRoundedRect(rect.translated(0.0, _SHADOW_MAX), _RADIUS, _RADIUS)
            painter.setBrush(QColor(COLOR_PALE))
            painter.setPen(QPen(ink, 2.0))
        else:
            painter.setBrush(QColor(COLOR_WHITE))
            painter.setPen(QPen(QColor(6, 22, 42, 31), 2.0))
        painter.drawRoundedRect(rect, _RADIUS, _RADIUS)

        painter.setFont(self._native_font)
        painter.setPen(ink)
        painter.drawText(
            QRectF(rect.left() + 16.0, rect.top() + 11.0, 140.0, 29.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self.option.label,
        )

        painter.setFont(self._english_font)
        painter.setPen(QColor(COLOR_MUTED))
        painter.drawText(
            QRectF(rect.left() + 16.0, rect.top() + 40.0, 140.0, 20.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            self.option.english_name,
        )

        check_rect = QRectF(rect.right() - 44.0, rect.center().y() - 14.0, 28.0, 28.0)
        painter.setBrush(QColor(COLOR_GREEN if self._selected else COLOR_WHITE))
        painter.setPen(QPen(ink, 2.5))
        painter.drawEllipse(check_rect)
        if self._selected:
            pen = QPen(ink, 3.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            cx = check_rect.center().x()
            cy = check_rect.center().y()
            painter.drawPolyline(
                [
                    QPointF(cx - 5.5, cy + 0.5),
                    QPointF(cx - 1.5, cy + 4.5),
                    QPointF(cx + 6.0, cy - 4.0),
                ]
            )
