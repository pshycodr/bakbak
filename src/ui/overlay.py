import math
import random
import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QGuiApplication,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QWidget

from constants.config import (
    BUBBLE_BOTTOM_MARGIN,
    BUBBLE_HEIGHT,
    BUBBLE_LIVE_WIDTH,
    BUBBLE_WIDTH,
)

_COLORS = {
    "recording": QColor(255, 255, 255),
    "processing": QColor(120, 170, 255),
    "formatting": QColor(190, 150, 255),
    "done": QColor(110, 220, 150),
    "error": QColor(255, 120, 120),
}

_RAGGED = (0.50, 0.88, 0.34, 0.72)


class Bubble(QWidget):
    """Floating status pill displaying live recording levels, transcript, and pipeline stages."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.X11BypassWindowManagerHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_X11DoNotAcceptFocus)
        self.setFixedSize(BUBBLE_WIDTH, BUBBLE_HEIGHT)

        self._state = "recording"
        self._text = ""
        self._level = 0.0
        self._target = 0.0
        self._alpha = 0.0
        self._alpha_target = 0.0
        self._hide_at: float | None = None
        self._t0 = time.perf_counter()
        self._phases = [random.uniform(0, math.tau) for _ in range(64)]

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def show_recording(self, transcript: str = "") -> None:
        self._begin("recording", transcript)

    def set_transcript(self, text: str) -> None:
        if self._state != "recording":
            return
        self._text = text.strip()
        target_w = BUBBLE_LIVE_WIDTH if self._text else BUBBLE_WIDTH
        if self.width() != target_w:
            self.setFixedSize(target_w, BUBBLE_HEIGHT)
            self._reposition()
        self.update()

    def show_processing(self, label: str = "Transcribing") -> None:
        self._begin("processing", label)

    def show_formatting(self) -> None:
        self._begin("formatting", "Formatting")

    def show_done(self, text: str = "Done") -> None:
        self._begin("done", text, hold=0.9)

    def show_error(self, text: str) -> None:
        self._begin("error", text, hold=1.8)

    def hide_now(self) -> None:
        self._alpha_target = 0.0
        self._alpha = min(self._alpha, 0.3)

    def push_level(self, rms: float) -> None:
        self._target = min(1.0, (rms * 12.0) ** 0.7)

    def _begin(self, state: str, text: str = "", hold: float | None = None) -> None:
        self._state = state
        self._text = text.strip()
        target_w = (
            BUBBLE_LIVE_WIDTH if (state == "recording" and self._text) else BUBBLE_WIDTH
        )
        if self.width() != target_w:
            self.setFixedSize(target_w, BUBBLE_HEIGHT)
        self._hide_at = time.perf_counter() + hold if hold else None
        self._alpha_target = 1.0
        self._reposition()
        if not self.isVisible():
            self.show()
        self._timer.start()

    def _reposition(self) -> None:
        screen = (
            QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        )
        geo = screen.availableGeometry()
        self.move(
            geo.center().x() - self.width() // 2,
            geo.bottom() - self.height() - BUBBLE_BOTTOM_MARGIN,
        )

    def _tick(self) -> None:
        if self._hide_at and time.perf_counter() >= self._hide_at:
            self._alpha_target = 0.0
            self._hide_at = None

        rate = 0.5 if self._target > self._level else 0.15
        self._level += (self._target - self._level) * rate
        self._target *= 0.85
        self._alpha += (self._alpha_target - self._alpha) * 0.25

        if self._alpha_target == 0.0 and self._alpha < 0.02:
            self._alpha = 0.0
            self._timer.stop()
            self.hide()
            return
        self.update()

    def _heights(self, now: float, n: int) -> list[float]:
        heights = []
        for i in range(n):
            x = i / max(1, n - 1)
            envelope = 0.35 + 0.65 * math.sin(math.pi * x)
            if self._state == "recording":
                wobble = 0.55 + 0.45 * math.sin(now * 9 + self._phases[i % 64])
                h = 0.08 + self._level * envelope * wobble
            elif self._state == "processing":
                h = 0.12 + 0.28 * (0.5 + 0.5 * math.sin(now * 6 - i * 0.55))
            else:
                h = 0.10
            heights.append(min(1.0, h))
        return heights

    def _paint_formatting(
        self, p: QPainter, color: QColor, rect: QRectF, now: float
    ) -> None:
        lines = len(_RAGGED)
        line_h, gap = 3.5, 5.5
        total = lines * line_h + (lines - 1) * gap
        top = rect.center().y() - total / 2

        tidy = 0.5 - 0.5 * math.cos(now * 2.4)
        tidy = tidy * tidy * (3 - 2 * tidy)

        for i, messy in enumerate(_RAGGED):
            target = 1.0 if i < lines - 1 else 0.6
            frac = messy + (target - messy) * tidy
            glow = 0.5 + 0.5 * math.sin(now * 5.0 - i * 0.9)
            c = QColor(color)
            c.setAlphaF(0.30 + 0.70 * glow)
            p.setBrush(c)
            y = top + i * (line_h + gap)
            p.drawRoundedRect(
                QRectF(rect.left(), y, rect.width() * frac, line_h),
                line_h / 2,
                line_h / 2,
            )

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(self._alpha)

        w, h = float(self.width()), float(self.height())
        pill = QRectF(1, 1, w - 2, h - 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(16, 16, 20, 235))
        p.drawRoundedRect(pill, h / 2, h / 2)
        p.setPen(QPen(QColor(255, 255, 255, 28), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(pill, h / 2, h / 2)

        color = _COLORS.get(self._state, _COLORS["recording"])
        if self._state == "recording" and not self._text:
            bars = QRectF(h * 0.55, 0, w - h * 1.1, h)
        elif self._state == "recording":
            bars = QRectF(h * 0.45, 0, h * 1.25, h)
        else:
            bars = QRectF(h * 0.5, 0, w * 0.42, h)

        now = time.perf_counter() - self._t0
        p.setPen(Qt.PenStyle.NoPen)

        if self._state == "formatting":
            self._paint_formatting(p, color, bars, now)
        else:
            bar_w, gap = 4.0, 3.5
            n = max(1, int((bars.width() + gap) / (bar_w + gap)))
            p.setBrush(color)
            for i, level in enumerate(self._heights(now, n)):
                bh = max(4.0, level * h * 0.62)
                x = bars.left() + i * (bar_w + gap)
                p.drawRoundedRect(
                    QRectF(x, (h - bh) / 2, bar_w, bh), bar_w / 2, bar_w / 2
                )

        if self._text:
            p.setPen(color)
            font = QFont()
            font.setPointSize(10)
            font.setWeight(QFont.Weight.Medium)
            p.setFont(font)
            text_rect = QRectF(bars.right() + 12, 0, w - bars.right() - h * 0.5, h)
            display_text = p.fontMetrics().elidedText(
                self._text, Qt.TextElideMode.ElideLeft, int(text_rect.width())
            )
            p.drawText(
                text_rect,
                int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                display_text,
            )
        p.end()
