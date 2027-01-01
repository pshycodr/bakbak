import sys

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QCursor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QPainter,
    QPaintEvent,
    QPen,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
)
from PySide6.QtWidgets import QWidget

from constants.config import BUBBLE_HEIGHT, BUBBLE_WIDTH
from constants.settings import settings
from ui.pill.states.base import StateId
from ui.pill.theme import DARK_PILL, get_pill_theme, with_alpha
from ui.pill.typewriter import TypewriterBuffer
from ui.pill.widget import PillWidget

_TRANSCRIPT_GAP = 8
_TRANSCRIPT_MAX_W = 560
_TRANSCRIPT_PAD_X = 14
_TRANSCRIPT_PAD_Y = 10
_TRANSCRIPT_RADIUS = 16.0
_TRANSCRIPT_FONT_PX = 15
_LINE_HEIGHT_PCT = 145.0
_MAX_VISIBLE_LINES = 4
_CARD_SLIDE_PX = 6.0
_CARD_FADE_MS = 250
_TYPEWRITER_INTERVAL_MS = 18
_INVOCATION_TO_LISTENING_MS = 1100
_HOLD_DONE_MS = 900
_HOLD_ERROR_MS = 1800
_HOLD_NO_SPEECH_MS = 800


class Bubble(QWidget):
    def __init__(self) -> None:
        super().__init__()
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.WindowTransparentForInput
        )
        if sys.platform.startswith("linux"):
            flags |= Qt.WindowType.X11BypassWindowManagerHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if sys.platform.startswith("linux"):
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
        self._typewriter = TypewriterBuffer()
        self._card_height = 0
        self._card_opacity = 0.0

        self._font = QFont()
        self._font.setPixelSize(_TRANSCRIPT_FONT_PX)
        self._font.setWeight(QFont.Weight.Medium)

        self._card_anim = QPropertyAnimation(self, b"card_opacity", self)
        self._card_anim.setDuration(_CARD_FADE_MS)
        self._card_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._type_timer = QTimer(self)
        self._type_timer.setInterval(_TYPEWRITER_INTERVAL_MS)
        self._type_timer.timeout.connect(self._tick_typewriter)

        self._listen_timer = QTimer(self)
        self._listen_timer.setSingleShot(True)
        self._listen_timer.setInterval(_INVOCATION_TO_LISTENING_MS)
        self._listen_timer.timeout.connect(self._enter_listening)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide_now)

    def _get_card_opacity(self) -> float:
        return self._card_opacity

    def _set_card_opacity(self, value: float) -> None:
        self._card_opacity = value
        self.update()

    card_opacity = Property(float, _get_card_opacity, _set_card_opacity)

    def show_invocation(self) -> None:
        self._hide_timer.stop()
        self._type_timer.stop()
        self._typewriter.reset()
        self._recording = True
        self._transcript = ""
        self._card_opacity = 0.0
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
        self.set_transcript(transcript)
        self._begin(StateId.LISTENING)

    def show_hands_free(self, *, immediate: bool = True) -> None:
        self._hide_timer.stop()
        self._listen_timer.stop()
        self._recording = True
        self._sync_geometry()
        self.pill.enter_hands_free(immediate=immediate)
        if not self.isVisible():
            self.show()

    def exit_hands_free(self) -> None:
        self.pill.exit_hands_free()

    def arm_cancel(self) -> None:
        self.pill.arm_cancel()

    def disarm_cancel(self) -> None:
        self.pill.disarm_cancel()

    def cancel_transcript(self) -> None:
        self._stop_recording_text()
        self._hide_timer.stop()
        self.pill.cancel_transcript()
        if not self.isVisible():
            self.show()
        self._hide_timer.start(2600)

    def set_transcript(self, text: str) -> None:
        if not self._recording:
            return
        had_text = bool(self._transcript)
        needs_more = self._typewriter.set_target(text)
        self._transcript = self._typewriter.visible
        if needs_more:
            if not self._type_timer.isActive():
                self._type_timer.start()
        else:
            self._type_timer.stop()
        self._sync_geometry()
        if self._transcript and not had_text:
            self._animate_card(1.0)
        elif not self._transcript and had_text and not needs_more:
            self._animate_card(0.0)
        self.update()

    def _tick_typewriter(self) -> None:
        if not self._recording:
            self._type_timer.stop()
            return
        had_text = bool(self._transcript)
        needs_more = self._typewriter.step()
        self._transcript = self._typewriter.visible
        self._sync_geometry()
        if self._transcript and not had_text:
            self._animate_card(1.0)
        self.update()
        if not needs_more:
            self._type_timer.stop()

    def show_loading(self, progress: float | None = None) -> None:
        self._stop_recording_text()
        self._begin(StateId.LOADING, progress=progress)

    def show_processing(self, label: str = "Transcribing") -> None:
        self._stop_recording_text()
        state = StateId.CLEANING if label == "Cleaning" else StateId.TRANSCRIBING
        self._begin(state)

    def show_formatting(self) -> None:
        self._stop_recording_text()
        self._begin(StateId.FORMATTING)

    def show_done(self, text: str = "Done") -> None:
        self._stop_recording_text()
        self._begin(StateId.DONE, label=text, hold_ms=_HOLD_DONE_MS)

    def show_error(self, text: str) -> None:
        self._stop_recording_text()
        self._begin(StateId.ERROR, label=text, hold_ms=_HOLD_ERROR_MS)

    def show_no_speech(self) -> None:
        self._stop_recording_text()
        self._begin(StateId.NO_SPEECH, hold_ms=_HOLD_NO_SPEECH_MS)

    def _stop_recording_text(self) -> None:
        self._recording = False
        self._listen_timer.stop()
        self._type_timer.stop()
        self._typewriter.reset()
        self._transcript = ""
        self._card_opacity = 0.0

    def hide_now(self) -> None:
        self._stop_recording_text()
        self._hide_timer.stop()
        self.pill.stop_anim()
        self.pill.controller.hide_now()
        self.hide()

    def push_level(self, rms: float) -> None:
        self.pill.push_rms(rms)

    def refresh_theme(self, *_args) -> None:
        self.pill.set_theme(get_pill_theme(settings.theme))
        self.update()

    def reposition(self) -> None:
        self._sync_geometry()

    def _animate_card(self, target: float) -> None:
        self._card_anim.stop()
        self._card_anim.setStartValue(self._card_opacity)
        self._card_anim.setEndValue(target)
        self._card_anim.start()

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

    def _build_doc(self, text_width: float, color=None) -> QTextDocument:
        doc = QTextDocument()
        doc.setDefaultFont(self._font)
        doc.setDocumentMargin(0.0)
        doc.setTextWidth(text_width)
        cursor = QTextCursor(doc)
        fmt = QTextBlockFormat()
        fmt.setLineHeight(
            _LINE_HEIGHT_PCT, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value
        )
        cursor.setBlockFormat(fmt)
        char_fmt = QTextCharFormat()
        if color is not None:
            char_fmt.setForeground(color)
        cursor.insertText(self._transcript, char_fmt)
        return doc

    def _measure_card_height(self) -> int:
        if not self._recording or not self._transcript:
            return 0
        max_text_w = float(_TRANSCRIPT_MAX_W - 2 * _TRANSCRIPT_PAD_X)
        doc = self._build_doc(max_text_w)
        line_h = QFontMetricsF(self._font).height() * (_LINE_HEIGHT_PCT / 100.0)
        max_text_h = line_h * _MAX_VISIBLE_LINES
        return round(min(max_text_h, doc.size().height())) + 2 * _TRANSCRIPT_PAD_Y

    def _sync_geometry(self) -> None:
        self._card_height = self._measure_card_height()
        if self._card_height > 0:
            target_w = _TRANSCRIPT_MAX_W
            target_h = (
                self._card_height
                + round(_CARD_SLIDE_PX)
                + _TRANSCRIPT_GAP
                + BUBBLE_HEIGHT
            )
        else:
            target_w = BUBBLE_WIDTH
            target_h = BUBBLE_HEIGHT

        screen = (
            QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        )
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.center().x() - target_w // 2
        y = geo.bottom() - target_h - settings.bubble_bottom_margin
        if self.width() != target_w or self.height() != target_h:
            self.setFixedSize(target_w, target_h)
        if (
            self.x() != x
            or self.y() != y
            or self.width() != target_w
            or self.height() != target_h
        ):
            self.setGeometry(x, y, target_w, target_h)
        self.pill.move((target_w - BUBBLE_WIDTH) // 2, target_h - BUBBLE_HEIGHT)

    def _paint_transcript_card(self, p: QPainter, w: float) -> None:
        theme = get_pill_theme(settings.theme)
        border = with_alpha(theme.a1, 0.28) if theme is DARK_PILL else theme.border
        slide_y = (1.0 - self._card_opacity) * _CARD_SLIDE_PX
        card = QRectF(0.5, 0.5 + slide_y, w - 1.0, self._card_height - 1.0)

        p.save()
        p.setOpacity(self._card_opacity)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(theme.bg)
        p.drawRoundedRect(card, _TRANSCRIPT_RADIUS, _TRANSCRIPT_RADIUS)
        p.setPen(QPen(border, 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(card, _TRANSCRIPT_RADIUS, _TRANSCRIPT_RADIUS)

        inner = QRectF(
            _TRANSCRIPT_PAD_X,
            _TRANSCRIPT_PAD_Y + slide_y,
            w - 2.0 * _TRANSCRIPT_PAD_X,
            self._card_height - 2.0 * _TRANSCRIPT_PAD_Y,
        )
        doc = self._build_doc(inner.width(), theme.fg)
        p.setClipRect(inner)
        scroll_y = max(0.0, doc.size().height() - inner.height())
        p.translate(inner.left(), inner.top() - scroll_y)
        doc.drawContents(p)
        p.restore()

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        if self._card_height <= 0 or self._card_opacity <= 0.0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self._paint_transcript_card(p, float(self.width()))
        p.end()
