from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton, QWidget

from ui.onboarding.constants.tokens import (
    BUTTON_PRESS_MS,
    COLOR_ERROR,
    COLOR_GREEN,
    COLOR_INK,
    COLOR_WHITE,
)
from ui.onboarding.utils.fonts import body_font


class ChunkyButton(QPushButton):
    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        is_green: bool = False,
        is_danger: bool = False,
        is_small: bool = False,
        has_gamepad_icon: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._is_green = is_green
        self._is_danger = is_danger
        self._is_small = is_small
        self._has_gamepad_icon = has_gamepad_icon
        self._press_t = 0.0
        self._shadow_max = 3.0 if is_small else 5.0
        self._radius = 12.0 if is_small else 16.0
        self._pad_x = 14 if is_small else 26
        self._pad_y = 6 if is_small else 11
        self._font_px = 13 if is_small else 16
        self.setFont(body_font(self._font_px, self._weight()))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

        self._anim = QPropertyAnimation(self, b"pressProgress", self)
        self._anim.setDuration(BUTTON_PRESS_MS)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.pressed.connect(lambda: self._animate_to(1.0))
        self.released.connect(lambda: self._animate_to(0.0))

    @staticmethod
    def _weight():
        from PySide6.QtGui import QFont

        return QFont.Weight.ExtraBold

    def set_green(self, *, is_green: bool) -> None:
        self._is_green = is_green
        self.update()

    def get_press_progress(self) -> float:
        return self._press_t

    def set_press_progress(self, value: float) -> None:
        self._press_t = max(0.0, min(1.0, value))
        self.update()

    pressProgress = Property(float, get_press_progress, set_press_progress)

    def _animate_to(self, target: float) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._press_t)
        self._anim.setEndValue(target)
        self._anim.start()

    def sizeHint(self):
        fm = self.fontMetrics()
        icon_w = 20 if self._has_gamepad_icon else 0
        width = fm.horizontalAdvance(self.text()) + icon_w + self._pad_x * 2 + 6
        height = fm.height() + self._pad_y * 2 + int(self._shadow_max) + 5
        from PySide6.QtCore import QSize

        return QSize(width, height)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            painter.setOpacity(0.4)
        shift = self._press_t * (self._shadow_max - 1.0)
        shadow = self._shadow_max - shift
        border = 2.5
        half = border / 2.0
        face_w = self.width() - border
        face_h = self.height() - border - self._shadow_max
        face_rect = QRectF(half, half + shift, face_w, face_h)
        shadow_rect = QRectF(half, half + shift + shadow, face_w, face_h)

        ink = QColor(COLOR_INK)
        if self._is_danger:
            fill = QColor(COLOR_ERROR)
            text_color = QColor(COLOR_WHITE)
        elif self._is_green:
            fill = QColor(COLOR_GREEN)
            text_color = ink
        else:
            fill = QColor(COLOR_WHITE)
            text_color = ink

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ink)
        painter.drawRoundedRect(shadow_rect, self._radius, self._radius)

        painter.setBrush(fill)
        painter.setPen(QPen(ink, border))
        painter.drawRoundedRect(face_rect, self._radius, self._radius)

        painter.setPen(text_color)
        painter.setFont(self.font())
        if self._has_gamepad_icon:
            fm = painter.fontMetrics()
            icon_w = 16
            gap = 6
            text_w = fm.horizontalAdvance(self.text())
            total_w = icon_w + gap + text_w
            start_x = face_rect.center().x() - total_w / 2.0
            self._draw_gamepad(painter, start_x, face_rect.center().y())
            text_rect = QRectF(
                start_x + icon_w + gap, face_rect.top(), text_w + 2, face_rect.height()
            )
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter, self.text())
        else:
            painter.drawText(face_rect, Qt.AlignmentFlag.AlignCenter, self.text())

    @staticmethod
    def _draw_gamepad(painter: QPainter, left_x: float, center_y: float) -> None:
        painter.save()
        body = QPainterPath()
        body.addRoundedRect(QRectF(left_x, center_y - 5.0, 16.0, 10.0), 4.0, 4.0)
        painter.setPen(QPen(QColor(COLOR_INK), 1.6))
        painter.setBrush(QColor(COLOR_WHITE))
        painter.drawPath(body)
        painter.drawLine(int(left_x + 3), int(center_y), int(left_x + 7), int(center_y))
        painter.drawLine(
            int(left_x + 5), int(center_y - 2), int(left_x + 5), int(center_y + 2)
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(COLOR_INK))
        painter.drawEllipse(QRectF(left_x + 10.0, center_y - 2.2, 2.2, 2.2))
        painter.drawEllipse(QRectF(left_x + 12.2, center_y + 0.0, 2.2, 2.2))
        painter.restore()
