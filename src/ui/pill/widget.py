from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

from ui.pill.audio_level import AudioLevelTracker
from ui.pill.clock import AnimationClock
from ui.pill.constants import PILL_H, PILL_W
from ui.pill.context import RenderContext
from ui.pill.controller import PillController
from ui.pill.draw.shapes import pill_clip_path
from ui.pill.states.base import StateId
from ui.pill.theme import PillTheme, get_pill_theme

FRAME_INTERVAL_MS = 16


class PillWidget(QWidget):
    def __init__(
        self,
        theme: PillTheme | None = None,
        show_label: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        if parent is None:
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
        self.setFixedSize(PILL_W, PILL_H)

        self._theme = theme or get_pill_theme()
        self._show_label = show_label
        self._levels = AudioLevelTracker()
        self._clock = AnimationClock()
        self.controller = PillController(now_fn=self._clock.now, parent=self)
        self.controller.frame_needed.connect(self._on_frame_needed)

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(FRAME_INTERVAL_MS)
        self._timer.timeout.connect(self._on_tick)

    def set_theme(self, theme: PillTheme) -> None:
        self._theme = theme
        self.update()

    def set_show_label(self, show_label: bool) -> None:
        self._show_label = show_label
        self.update()

    def show_state(
        self,
        state_id: StateId,
        progress: float | None = None,
        label: str | None = None,
    ) -> None:
        self.controller.show(state_id, progress=progress, label=label)

    def enter_hands_free(self, *, immediate: bool = False) -> None:
        self.controller.enter_hands_free(immediate=immediate)

    def exit_hands_free(self) -> None:
        self.controller.exit_hands_free()

    def arm_cancel(self) -> None:
        self.controller.arm_cancel()

    def disarm_cancel(self) -> None:
        self.controller.disarm_cancel()

    def cancel_transcript(self) -> None:
        self.controller.cancel_transcript()

    def push_rms(self, rms: float) -> None:
        self._levels.push_rms(rms)

    def reset_levels(self) -> None:
        self._levels.reset()

    def start_anim(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def stop_anim(self) -> None:
        if self._timer.isActive():
            self._timer.stop()

    def _on_frame_needed(self) -> None:
        self.start_anim()
        self.update()

    def _on_tick(self) -> None:
        keep_going = self.controller.advance(self._clock.now())
        self.update()
        if not keep_going:
            self.stop_anim()

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipPath(pill_clip_path())

        now = self._clock.now()
        ctx = RenderContext(
            theme=self._theme,
            show_label=self._show_label,
            with_background=True,
            level_at=self._levels.level_at,
            clock_seconds=now,
        )
        self.controller.paint(painter, now, ctx, dpr=self.devicePixelRatioF())
        painter.end()
