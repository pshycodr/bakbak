import os
import signal
import sys

if os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from audio.recorder import Recorder
from constants.config import AUTO_PASTE, HOTKEY
from core.live_session import LiveSession
from core.pipeline import Pipeline, build_pipeline
from system.hotkey import HotkeyListener
from ui.overlay import Bubble


class LiveApp(QObject):
    """Coordinates push-to-talk recording, live transcription, and pill feedback."""

    level_received = Signal(float)

    def __init__(self, pipeline: Pipeline) -> None:
        super().__init__()
        self._pipeline = pipeline
        self._bubble = Bubble()
        self._recorder = Recorder()
        self._listener = HotkeyListener()
        self._session: LiveSession | None = None
        self._last_language = "en"

        self.level_received.connect(self._bubble.push_level)
        self._listener.pressed.connect(self._on_press)
        self._listener.released.connect(self._on_release)
        self._listener.failed.connect(self._on_listener_failed)

    def start(self) -> None:
        self._listener.start()

    def stop(self) -> None:
        if self._session is not None:
            self._session.cancel()
            self._session.wait(2000)
        self._recorder.stop_array()
        self._listener.stop()

    def _on_press(self) -> None:
        if self._session is not None and self._session.isRunning():
            return
        try:
            self._recorder.start(on_level=self.level_received.emit)
        except OSError as error:
            self._bubble.show_error("Mic error")
            print(f"Microphone error: {error}", file=sys.stderr)
            return

        self._bubble.show_recording()
        session = LiveSession(
            self._pipeline, self._recorder, fallback=self._last_language
        )
        session.language_locked.connect(self._on_language_locked)
        session.partial_transcript.connect(self._bubble.set_transcript)
        session.stage.connect(self._on_stage)
        session.finished_result.connect(self._on_finished)
        session.too_short.connect(self._bubble.hide_now)
        session.failed.connect(self._on_failed)
        session.finished.connect(self._clear_session)
        self._session = session
        session.start()

    def _on_release(self) -> None:
        if self._session is not None:
            self._session.request_stop()

    def _on_language_locked(self, language: str) -> None:
        self._last_language = language

    def _on_stage(self, stage: str) -> None:
        if stage == "cleaning":
            self._bubble.show_processing("Cleaning")
        elif stage == "transcribing":
            self._bubble.show_processing("Transcribing")
        elif stage == "formatting":
            self._bubble.show_formatting()

    def _on_finished(self, language: str, text: str, copied: bool) -> None:
        if not text:
            self._bubble.show_error("No speech heard")
            return
        if not copied:
            QGuiApplication.clipboard().setText(text)
        print(language, text, sep="\n", flush=True)
        self._bubble.show_done("Done" if AUTO_PASTE and copied else "Copied")

    def _on_failed(self, message: str) -> None:
        print(f"Pipeline error: {message}", file=sys.stderr)
        self._bubble.show_error("Failed")

    def _on_listener_failed(self, message: str) -> None:
        print(f"Hotkey listener error: {message}", file=sys.stderr)
        self._bubble.show_error("Hotkey error")

    def _clear_session(self) -> None:
        self._session = None


def run_live() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    live = LiveApp(build_pipeline())
    app.aboutToQuit.connect(live.stop)

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    keepalive = QTimer()
    keepalive.start(250)
    keepalive.timeout.connect(lambda: None)

    live.start()
    print(f"Ready. Hold {HOTKEY} to speak.", flush=True)
    return app.exec()
