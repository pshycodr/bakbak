import logging
import os
import signal
import sys
import time
from collections.abc import Callable

if os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from audio.recorder import Recorder
from constants.config import AUTO_PASTE, HOTKEY
from core.pipeline import Pipeline, build_pipeline
from core.workers import WorkerSupervisor
from system.hotkey import HotkeyListener
from ui.overlay import Bubble

logger = logging.getLogger(__name__)


class LiveApp(QObject):
    """Coordinates UI pill state, audio capture, and the worker process."""

    level_received = Signal(float)
    worker_event = Signal(str, int, object)

    def __init__(
        self, pipeline_factory: Callable[[], Pipeline] = build_pipeline
    ) -> None:
        super().__init__()
        self._bubble = Bubble()
        self._recorder = Recorder()
        self._listener = HotkeyListener()
        self._workers = WorkerSupervisor(self.worker_event.emit, pipeline_factory)

        self._session_id = 0
        self._recording = False
        self._last_language = "en"

        self._last_tick = time.perf_counter()
        self._stall_timer = QTimer(self)
        self._stall_timer.setInterval(20)
        self._stall_timer.timeout.connect(self._check_ui_stall)

        self.level_received.connect(self._bubble.push_level)
        self.worker_event.connect(self._on_worker_event)
        self._listener.pressed.connect(self._on_press)
        self._listener.released.connect(self._on_release)
        self._listener.failed.connect(self._on_listener_failed)

    def start(self) -> None:
        self._workers.start()
        self._listener.start()
        self._last_tick = time.perf_counter()
        self._stall_timer.start()

    def stop(self) -> None:
        self._stall_timer.stop()
        self._recorder.stop(self._workers.audio_q)
        self._listener.stop()
        self._workers.stop()

    def _check_ui_stall(self) -> None:
        now = time.perf_counter()
        elapsed_ms = (now - self._last_tick) * 1000.0
        self._last_tick = now
        if elapsed_ms > 50.0:
            logger.warning("UI thread stall: %.1f ms", elapsed_ms)

    def _on_press(self) -> None:
        if self._recording:
            return
        self._session_id += 1
        sid = self._session_id
        self._workers.audio_q.put((sid, ("begin", self._last_language)))
        try:
            self._recorder.start(
                sid, self._workers.audio_q, on_level=self.level_received.emit
            )
        except OSError as error:
            self._bubble.show_error("Mic error")
            print(f"Microphone error: {error}", file=sys.stderr)
            return
        self._recording = True
        self._bubble.show_recording()

    def _on_release(self) -> None:
        if not self._recording:
            return
        self._recording = False
        self._recorder.stop(self._workers.audio_q)
        self._bubble.show_processing("Transcribing")

    def _on_worker_event(self, kind: str, session_id: int, payload: object) -> None:
        if session_id != self._session_id:
            return
        if kind == "language":
            self._last_language = str(payload)
        elif kind == "partial":
            if self._recording:
                self._bubble.set_transcript(str(payload))
        elif kind == "stage":
            if payload == "formatting":
                self._bubble.show_formatting()
            elif payload == "cleaning":
                self._bubble.show_processing("Cleaning")
            else:
                self._bubble.show_processing("Transcribing")
        elif kind == "too_short":
            self._bubble.hide_now()
        elif kind == "final":
            assert isinstance(payload, tuple)
            language, text, copied = payload
            if not text:
                self._bubble.show_error("No speech heard")
                return
            if not copied:
                QGuiApplication.clipboard().setText(text)
            print(language, text, sep="\n", flush=True)
            self._bubble.show_done("Done" if AUTO_PASTE and copied else "Copied")
        elif kind == "error":
            self._bubble.show_error(str(payload))

    def _on_listener_failed(self, message: str) -> None:
        print(f"Hotkey listener error: {message}", file=sys.stderr)
        self._bubble.show_error("Hotkey error")


def run_live() -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    live = LiveApp()
    app.aboutToQuit.connect(live.stop)

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    keepalive = QTimer()
    keepalive.start(250)
    keepalive.timeout.connect(lambda: None)

    live.start()
    print(f"Ready. Hold {HOTKEY} to speak.", flush=True)
    return app.exec()
