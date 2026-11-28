import os
import signal
import sys

if os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QObject, QThread, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from audio.recorder import Recorder
from constants.config import AUTO_PASTE, HOTKEY
from core.pipeline import Pipeline, build_pipeline
from system import output
from system.hotkey import HotkeyListener
from ui.overlay import Bubble


class PipelineWorker(QThread):
    """Runs the transcription pipeline off the UI thread."""

    stage = Signal(str)
    finished_result = Signal(str, str, bool)
    failed = Signal(str)

    def __init__(self, pipeline: Pipeline, audio_path: str) -> None:
        super().__init__()
        self._pipeline = pipeline
        self._audio_path = audio_path

    def run(self) -> None:
        try:
            result = self._pipeline.run(self._audio_path, on_stage=self.stage.emit)
            copied = output.deliver(result.text) if result.text else False
        except (OSError, RuntimeError, ValueError) as error:
            self.failed.emit(str(error))
        else:
            self.finished_result.emit(result.language, result.text, copied)
        finally:
            try:
                os.remove(self._audio_path)
            except OSError:
                pass


class LiveApp(QObject):
    """Coordinates push-to-talk recording, overlay feedback, and transcription."""

    level_received = Signal(float)

    def __init__(self, pipeline: Pipeline) -> None:
        super().__init__()
        self._pipeline = pipeline
        self._bubble = Bubble()
        self._recorder = Recorder()
        self._listener = HotkeyListener()
        self._worker: PipelineWorker | None = None

        self.level_received.connect(self._bubble.push_level)
        self._listener.pressed.connect(self._on_press)
        self._listener.released.connect(self._on_release)
        self._listener.failed.connect(self._on_listener_failed)

    def start(self) -> None:
        self._listener.start()

    def stop(self) -> None:
        self._recorder.stop()
        self._listener.stop()
        if self._worker is not None:
            self._worker.wait(2000)

    def _on_press(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        try:
            self._recorder.start(on_level=self.level_received.emit)
        except OSError as error:
            self._bubble.show_error("Mic error")
            print(f"Microphone error: {error}", file=sys.stderr)
            return
        self._bubble.show_recording()

    def _on_release(self) -> None:
        wav_path = self._recorder.stop()
        if wav_path is None:
            self._bubble.hide_now()
            return

        worker = PipelineWorker(self._pipeline, wav_path)
        worker.stage.connect(self._on_stage)
        worker.finished_result.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._clear_worker)
        self._worker = worker
        worker.start()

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

    def _clear_worker(self) -> None:
        self._worker = None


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
