from PySide6.QtCore import QRect, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QWidget

from constants.config import (
    BUBBLE_HEIGHT,
    BUBBLE_TRANSCRIPT_MAX_HEIGHT,
    BUBBLE_TRANSCRIPT_WIDTH,
    BUBBLE_WIDTH,
)
from constants.settings import settings
from ui.pill.states.base import StateId
from ui.pill.theme import get_pill_theme
from ui.pill.widget import PillWidget

_TRANSCRIPT_GAP = 8
_TRANSCRIPT_PAD_X = 14
_TRANSCRIPT_PAD_Y = 10
_INVOCATION_TO_LISTENING_MS = 1100
_HOLD_DONE_MS = 900
_HOLD_ERROR_MS = 1800
_HOLD_NO_SPEECH_MS = 800


class Bubble(QWidget):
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

        self.pill = PillWidget(
            theme=get_pill_theme(settings.theme),
            show_label=settings.pill_show_label,
            parent=self,
        )
        app = QGuiApplication.instance()
        if isinstance(app, QGuiApplication):
            app.styleHints().colorSchemeChanged.connect(self.refresh_theme)
        self._recording = False
        self._transcript = ""
        self._card_height = 0

        self._font = QFont()
        self._font.setPixelSize(15)
        self._font.setWeight(QFont.Weight.Medium)

        self._listen_timer = QTimer(self)
        self._listen_timer.setSingleShot(True)
        self._listen_timer.setInterval(_INVOCATION_TO_LISTENING_MS)
        self._listen_timer.timeout.connect(self._enter_listening)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide_now)

    def show_invocation(self) -> None:
        self._hide_timer.stop()
        self._recording = True
        self._transcript = ""
        self.pill.reset_levels()
        self._begin(StateId.INVOCATION)
        self._listen_timer.start()

    def _enter_listening(self) -> None:
        if (
            self._recording
            and self.pill.controller.current_state_id == StateId.INVOCATION
        ):
            self.pill.show_state(StateId.LISTENING)

    def show_recording(self, transcript: str = "") -> None:
        self._hide_timer.stop()
        self._listen_timer.stop()
        self._recording = True
        self._transcript = transcript.strip()
        self._begin(StateId.LISTENING)

    def set_transcript(self, text: str) -> None:
        if not self._recording:
            return
        self._transcript = text.strip()
        self._sync_geometry()
        self.update()

    def show_loading(self, progress: float | None = None) -> None:
        self._recording = False
        self._listen_timer.stop()
        self._transcript = ""
        self._begin(StateId.LOADING, progress=progress)

    def show_processing(self, label: str = "Transcribing") -> None:
        self._recording = False
        self._listen_timer.stop()
        self._transcript = ""
        state = StateId.CLEANING if label == "Cleaning" else StateId.TRANSCRIBING
        self._begin(state)

    def show_formatting(self) -> None:
        self._recording = False
        self._listen_timer.stop()
        self._transcript = ""
        self._begin(StateId.FORMATTING)

    def show_done(self, text: str = "Done") -> None:
        del text
        self._recording = False
        self._listen_timer.stop()
        self._transcript = ""
        self._begin(StateId.DONE, hold_ms=_HOLD_DONE_MS)

    def show_error(self, text: str) -> None:
        self._recording = False
        self._listen_timer.stop()
        self._transcript = ""
        self._begin(StateId.ERROR, label=text, hold_ms=_HOLD_ERROR_MS)

    def show_no_speech(self) -> None:
        self._recording = False
        self._listen_timer.stop()
        self._transcript = ""
        self._begin(StateId.NO_SPEECH, hold_ms=_HOLD_NO_SPEECH_MS)

    def hide_now(self) -> None:
        self._recording = False
        self._listen_timer.stop()
        self._hide_timer.stop()
        self.pill.stop_anim()
        self.pill.controller.hide_now()
        self.hide()

    def push_level(self, rms: float) -> None:
        self.pill.push_rms(rms)

    def _begin(
        self,
        state_id: StateId,
        progress: float | None = None,
        label: str | None = None,
        hold_ms: int | None = None,
    ) -> None:
        self._hide_timer.stop()
        self._sync_geometry()
        self.pill.show_state(state_id, progress=progress, label=label)
        if not self.isVisible():
            self.show()
        if hold_ms is not None:
            self._hide_timer.start(hold_ms)

    def _measure_card_height(self) -> int:
        if not self._recording or not self._transcript:
            return 0
        metrics = QFontMetrics(self._font)
        max_w = BUBBLE_TRANSCRIPT_WIDTH - 2 * _TRANSCRIPT_PAD_X
        bounds = metrics.boundingRect(
            QRect(0, 0, max_w, 10_000),
            int(Qt.TextFlag.TextWordWrap),
            self._transcript,
        )
        return min(
            BUBBLE_TRANSCRIPT_MAX_HEIGHT,
            bounds.height() + 2 * _TRANSCRIPT_PAD_Y,
        )

    def _sync_geometry(self) -> None:
        self._card_height = self._measure_card_height()
        if self._card_height > 0:
            target_w = BUBBLE_TRANSCRIPT_WIDTH
            target_h = self._card_height + _TRANSCRIPT_GAP + BUBBLE_HEIGHT
        else:
            target_w = BUBBLE_WIDTH
            target_h = BUBBLE_HEIGHT

        screen = (
            QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        )
        geo = screen.availableGeometry()
        x = geo.center().x() - target_w // 2
        y = geo.bottom() - target_h - settings.bubble_bottom_margin
        self.setFixedSize(target_w, target_h)
        self.setGeometry(x, y, target_w, target_h)
        self.pill.move((target_w - BUBBLE_WIDTH) // 2, target_h - BUBBLE_HEIGHT)

    def refresh_theme(self, *_args) -> None:
        self.pill.set_theme(get_pill_theme(settings.theme))
        self.update()

    def reposition(self) -> None:
        self._sync_geometry()

    def _paint_transcript_card(self, p: QPainter, w: float) -> None:
        card = QRectF(1, 1, w - 2, self._card_height - 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(16, 16, 20, 235))
        p.drawRoundedRect(card, 14.0, 14.0)
        p.setPen(QPen(QColor(255, 255, 255, 28), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(card, 14.0, 14.0)

        p.setPen(QColor(245, 245, 250))
        p.setFont(self._font)
        text_rect = QRectF(
            _TRANSCRIPT_PAD_X,
            _TRANSCRIPT_PAD_Y,
            w - 2 * _TRANSCRIPT_PAD_X,
            self._card_height - 2 * _TRANSCRIPT_PAD_Y,
        )
        p.drawText(
            text_rect,
            int(
                Qt.TextFlag.TextWordWrap
                | Qt.AlignmentFlag.AlignLeft
                | Qt.AlignmentFlag.AlignBottom
            ),
            self._transcript,
        )

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        if self._card_height <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_transcript_card(p, float(self.width()))
        p.end()
