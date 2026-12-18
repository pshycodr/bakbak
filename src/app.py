import os
import signal
import sys

if os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from audio.recorder import Recorder
from constants.settings import settings
from core.live_session import LiveSession
from core.pipeline import Pipeline, build_pipeline
from system import autostart
from system.hotkey import HotkeyListener
from system.single_instance import SingleInstanceServer, notify_running
from ui.overlay import Bubble
from ui.settings_window import SettingsWindow
from ui.theme import app_icon


class LiveApp(QObject):
    """Coordinates push-to-talk recording, live transcription, tray, and settings."""

    level_received = Signal(float)

    def __init__(self, pipeline: Pipeline) -> None:
        super().__init__()
        self._pipeline = pipeline
        self._bubble = Bubble()
        self._recorder = Recorder()
        self._listener = self._make_listener()
        self._session: LiveSession | None = None
        self._last_language = settings.fallback_language
        self._pending_hotkey_reload = False
        self._settings_window: SettingsWindow | None = None

        self.level_received.connect(self._bubble.push_level)
        settings.subscribe(self._on_settings_changed)

    def _make_listener(self) -> HotkeyListener:
        listener = HotkeyListener()
        listener.pressed.connect(self._on_press)
        listener.released.connect(self._on_release)
        listener.settings_triggered.connect(self.open_settings)
        listener.failed.connect(self._on_listener_failed)
        return listener

    def start(self) -> None:
        autostart.sync_autostart(settings.start_at_login)
        self._listener.start()

    def stop(self) -> None:
        if self._session is not None:
            self._session.cancel()
            self._session.wait(2000)
        self._recorder.stop_array()
        self._listener.stop()
        if self._settings_window is not None:
            self._settings_window.allow_close()
            self._settings_window.close()

    def open_settings(self) -> None:
        if self._settings_window is None:
            self._settings_window = SettingsWindow()
        self._settings_window.sync_from_settings()
        self._settings_window.show()
        self._settings_window.raise_()
        self._settings_window.activateWindow()

    def open_models(self) -> None:
        self.open_settings()
        if self._settings_window is not None:
            self._settings_window.open_models_page()

    def _reload_hotkey_listener(self) -> None:
        self._listener.stop()
        self._listener = self._make_listener()
        self._listener.start()
        self._pending_hotkey_reload = False

    def _on_settings_changed(self, changed: set[str]) -> None:
        if "fallback_language" in changed:
            self._last_language = settings.fallback_language
        if "clear_file" in changed:
            self._pipeline.mark_cleaner_stale()
        if "whisper_model" in changed:
            self._pipeline.mark_whisper_stale()
        if "models.dir" in changed:
            self._pipeline.mark_all_stale()
        if "ui.theme" in changed:
            self._bubble.refresh_theme()
            if self._settings_window is not None:
                self._settings_window.apply_theme(settings.theme)
        if "pill.show_label" in changed:
            self._bubble.pill.set_show_label(settings.pill_show_label)
        if "start_at_login" in changed:
            autostart.sync_autostart(settings.start_at_login)
        if "bubble_bottom_margin" in changed and self._bubble.isVisible():
            self._bubble.reposition()
        if "hotkey" in changed or "settings_hotkey" in changed:
            if self._session is not None and self._session.isRunning():
                self._pending_hotkey_reload = True
            else:
                self._reload_hotkey_listener()

    def _on_press(self) -> None:
        if self._session is not None and self._session.isRunning():
            return
        try:
            self._recorder.start(on_level=self.level_received.emit)
        except OSError as error:
            self._bubble.show_error("Mic error")
            print(f"Microphone error: {error}", file=sys.stderr)
            return

        self._bubble.show_invocation()
        session = LiveSession(
            self._pipeline, self._recorder, fallback=self._last_language
        )
        session.language_locked.connect(self._on_language_locked)
        session.partial_transcript.connect(self._bubble.set_transcript)
        session.stage.connect(self._on_stage)
        session.finished_result.connect(self._on_finished)
        session.too_short.connect(self._bubble.show_no_speech)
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
        if stage == "loading":
            self._bubble.show_loading()
        elif stage == "cleaning":
            self._bubble.show_processing("Cleaning")
        elif stage == "transcribing":
            self._bubble.show_processing("Transcribing")
        elif stage == "formatting":
            self._bubble.show_formatting()

    def _on_finished(self, language: str, text: str, copied: bool) -> None:
        if not text:
            self._bubble.show_no_speech()
            return
        if not copied:
            QGuiApplication.clipboard().setText(text)
        print(language, text, sep="\n", flush=True)
        self._bubble.show_done("Done" if settings.auto_paste and copied else "Copied")

    def _on_failed(self, message: str) -> None:
        print(f"Pipeline error: {message}", file=sys.stderr)
        if "Model not installed" in message or "No model installed" in message:
            self._bubble.show_error("No model")
            self.open_models()
        else:
            self._bubble.show_error("Failed")

    def _on_listener_failed(self, message: str) -> None:
        print(f"Hotkey listener error: {message}", file=sys.stderr)
        self._bubble.show_error("Hotkey error")

    def _clear_session(self) -> None:
        self._session = None
        if self._pending_hotkey_reload:
            self._reload_hotkey_listener()


def _build_tray(app: QApplication, live: LiveApp) -> QSystemTrayIcon | None:
    if not QSystemTrayIcon.isSystemTrayAvailable():
        return None
    tray = QSystemTrayIcon(app_icon(), app)
    menu = QMenu()
    menu.addAction("Settings").triggered.connect(live.open_settings)
    menu.addAction("Models...").triggered.connect(live.open_models)
    menu.addSeparator()
    menu.addAction("Quit").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.setToolTip("BakBak")
    tray.activated.connect(
        lambda reason: (
            live.open_settings()
            if reason == QSystemTrayIcon.ActivationReason.Trigger
            else None
        )
    )
    tray.show()
    return tray


def run_live(open_settings: bool = False) -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("bakbak")
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)

    if open_settings and notify_running("settings"):
        return 0

    live = LiveApp(build_pipeline())
    ipc = SingleInstanceServer(app)
    ipc.open_settings_requested.connect(live.open_settings)
    ipc.start()

    _tray = _build_tray(app, live)
    app.aboutToQuit.connect(ipc.stop)
    app.aboutToQuit.connect(live.stop)

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    keepalive = QTimer()
    keepalive.start(250)
    keepalive.timeout.connect(lambda: None)

    live.start()
    if open_settings or not settings.setup_completed:
        live.open_settings()
    print(f"Ready. Hold {settings.hotkey} to speak.", flush=True)
    return app.exec()
