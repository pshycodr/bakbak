import os
import signal
import sys
import time

if os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from audio.recorder import Recorder
from constants.settings import settings
from core.live_session import LiveSession
from core.pipeline import Pipeline, build_pipeline
from system import autostart
from system.hotkey import HotkeyListener
from system.hotkey_win32 import WindowsHotkeyListener
from system.portaudio import sd
from system.single_instance import SingleInstanceServer, notify_running
from ui.overlay import Bubble
from ui.pill.handsfree.constants import ARMED_WINDOW_SECONDS
from ui.settings_window import SettingsWindow
from ui.theme import app_icon

STOP_GUARD_SECONDS = 0.5
MS_PER_MINUTE = 60_000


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
        self._hands_free = False
        self._stopping_session = False
        self._retired_threads: list[HotkeyListener | WindowsHotkeyListener] = []
        self._hands_free_started_at: float | None = None
        self._session_started_at: float | None = None
        self._confirming_cancel = False
        self._pressed_at: float | None = None
        self._last_esc_at: float | None = None
        self._stop_timer = QTimer(self)
        self._stop_timer.setSingleShot(True)
        self._stop_timer.timeout.connect(self._flush_pending_stop)
        self._max_timer = QTimer(self)
        self._max_timer.setSingleShot(True)
        self._max_timer.timeout.connect(self._stop_hands_free)

        self.level_received.connect(self._bubble.push_level)
        settings.subscribe(self._on_settings_changed)

    def _make_listener(self) -> HotkeyListener | WindowsHotkeyListener:
        listener: HotkeyListener | WindowsHotkeyListener = (
            WindowsHotkeyListener() if sys.platform == "win32" else HotkeyListener()
        )
        listener.pressed.connect(self._on_press)
        listener.released_with_mods.connect(self._on_release)
        listener.hands_free_toggled.connect(self._on_hands_free_hotkey)
        listener.hands_free_last_key_double.connect(self._on_hands_free_last_key_double)
        listener.escape_pressed.connect(self._on_escape_pressed)
        listener.settings_triggered.connect(self.open_settings)
        listener.failed.connect(self._on_listener_failed)
        return listener

    def start(self) -> None:
        autostart.sync_autostart(settings.start_at_login)
        self._listener.start()

    def _retire_thread(self, thread: HotkeyListener | WindowsHotkeyListener) -> None:
        if not thread.isRunning():
            return
        self._retired_threads.append(thread)
        thread.finished.connect(
            lambda t=thread: (
                self._retired_threads.remove(t) if t in self._retired_threads else None
            )
        )

    def stop(self) -> None:
        self._stop_timer.stop()
        self._max_timer.stop()
        if self._session is not None:
            self._stopping_session = True
            self._session.cancel()
            self._session.wait(5000)
        self._recorder.stop_array()
        self._listener.stop()
        if self._listener.isRunning():
            self._retire_thread(self._listener)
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
        old = self._listener
        old.stop()
        if old.isRunning():
            self._retire_thread(old)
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
        if "models.dir" in changed or (
            "setup.completed" in changed and settings.setup_completed
        ):
            self._pipeline.mark_all_stale()
        if any(
            key.startswith(
                (
                    "labs.keep_models_",
                    "roles.",
                    "engines.",
                    "pipeline.",
                )
            )
            or key in ("whisper_model", "enable_formatter")
            for key in changed
        ):
            self._pipeline.sync_keep_models()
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
        if (
            "hotkey" in changed
            or "settings_hotkey" in changed
            or "hands_free.mode" in changed
            or "hands_free.hotkey" in changed
            or "hands_free.double_tap_ms" in changed
        ):
            if self._session is not None and self._session.isRunning():
                self._pending_hotkey_reload = True
            else:
                self._reload_hotkey_listener()

    def _start_session(self, hands_free: bool = False) -> bool:
        if self._session is not None and self._session.isRunning():
            return False
        try:
            self._recorder.start(on_level=self.level_received.emit)
        except (OSError, sd.PortAudioError) as error:
            self._bubble.show_error("Mic error")
            print(f"Microphone error: {error}", file=sys.stderr)
            return False

        self._hands_free = hands_free
        self._stopping_session = False
        self._session_started_at = time.monotonic()
        self._hands_free_started_at = self._session_started_at if hands_free else None
        self._last_esc_at = None
        if hands_free:
            self._bubble.show_hands_free(immediate=True)
            self._max_timer.start(settings.hands_free_max_minutes * MS_PER_MINUTE)
        else:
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
        return True

    def _enable_hands_free(self) -> None:
        self._stop_timer.stop()
        self._hands_free = True
        self._hands_free_started_at = time.monotonic()
        self._pressed_at = None
        self._last_esc_at = None
        self._bubble.show_hands_free()
        self._max_timer.start(settings.hands_free_max_minutes * MS_PER_MINUTE)

    def _stop_hands_free(self) -> None:
        if (
            self._hands_free_started_at is not None
            and time.monotonic() - self._hands_free_started_at < STOP_GUARD_SECONDS
        ):
            return
        self._stop_timer.stop()
        self._max_timer.stop()
        self._hands_free = False
        self._stopping_session = True
        self._hands_free_started_at = None
        self._pressed_at = None
        self._last_esc_at = None
        self._bubble.exit_hands_free()
        if self._session is not None:
            self._session.request_stop()

    def _cancel_hands_free(self) -> None:
        self._stop_timer.stop()
        self._max_timer.stop()
        self._hands_free = False
        self._stopping_session = True
        self._hands_free_started_at = None
        self._pressed_at = None
        self._last_esc_at = None
        if self._session is not None:
            self._session.cancel()
        self._bubble.cancel_transcript()

    def _flush_pending_stop(self) -> None:
        self._pressed_at = None
        if (
            not self._hands_free
            and not self._stopping_session
            and self._session is not None
        ):
            self._stopping_session = True
            self._session.request_stop()

    def _on_press(self) -> None:
        if self._stopping_session:
            return
        if self._hands_free:
            self._stop_hands_free()
            return
        if (
            self._stop_timer.isActive()
            and settings.hands_free_mode in ("double_full", "double_last_key")
            and self._session is not None
            and self._session.isRunning()
        ):
            self._enable_hands_free()
            return
        if self._session is not None and self._session.isRunning():
            return
        if self._start_session(hands_free=False):
            self._pressed_at = time.monotonic()

    def _on_release(self, only_last_key: bool = False) -> None:
        if self._hands_free or self._stopping_session or self._pressed_at is None:
            return
        if self._session is None:
            self._pressed_at = None
            return
        hold_ms = (time.monotonic() - self._pressed_at) * 1000.0
        tap_ms = settings.hands_free_double_tap_ms
        is_double_mode = settings.hands_free_mode in (
            "double_full",
            "double_last_key",
        )
        if is_double_mode and (hold_ms < tap_ms or only_last_key):
            self._stop_timer.start(tap_ms)
            return
        self._pressed_at = None
        self._stopping_session = True
        self._session.request_stop()

    def _on_hands_free_last_key_double(self) -> None:
        if (
            settings.hands_free_mode != "double_last_key"
            or self._stopping_session
            or self._hands_free
        ):
            return
        if self._session is not None and self._session.isRunning():
            self._enable_hands_free()
        else:
            self._start_session(hands_free=True)

    def _on_hands_free_hotkey(self) -> None:
        if settings.hands_free_mode != "dedicated_hotkey" or self._stopping_session:
            return
        if self._hands_free:
            self._stop_hands_free()
        elif self._session is not None and self._session.isRunning():
            self._enable_hands_free()
        else:
            self._start_session(hands_free=True)

    def _needs_cancel_confirm(self, now: float) -> bool:
        if not settings.confirm_cancel_enabled or self._session_started_at is None:
            return False
        elapsed = now - self._session_started_at
        return elapsed >= settings.confirm_cancel_seconds

    def _confirm_discard_dialog(self, elapsed_seconds: float) -> bool:
        # Guard against re-entrant Esc presses while the confirmation dialog is open.
        self._confirming_cancel = True
        try:
            rounded = max(1, round(elapsed_seconds))
            dialog = QMessageBox()
            dialog.setIcon(QMessageBox.Icon.Warning)
            dialog.setWindowTitle("Discard recording")
            dialog.setText(f"Discard {rounded}-second recording?")
            dialog.setInformativeText(
                "This recording will be lost and cannot be recovered."
            )
            discard_btn = dialog.addButton(
                "Discard recording", QMessageBox.ButtonRole.DestructiveRole
            )
            keep_btn = dialog.addButton(
                "Keep recording", QMessageBox.ButtonRole.RejectRole
            )
            dialog.setDefaultButton(keep_btn)
            dialog.setEscapeButton(keep_btn)
            dialog.exec()
            return dialog.clickedButton() is discard_btn
        finally:
            self._confirming_cancel = False

    def _on_escape_pressed(self) -> None:
        if self._session is None or not self._session.isRunning():
            return
        if self._confirming_cancel:
            return
        now = time.monotonic()
        needs_confirm = self._needs_cancel_confirm(now)
        if needs_confirm and settings.confirm_cancel_ask == "dialog":
            elapsed = now - (self._session_started_at or now)
            if self._confirm_discard_dialog(elapsed):
                self._cancel_hands_free()
            return
        # When confirming in the pill, require a double-Esc even in single_esc mode.
        if not needs_confirm and settings.hands_free_cancel_mode == "single_esc":
            self._cancel_hands_free()
            return
        if (
            self._last_esc_at is not None
            and now - self._last_esc_at < ARMED_WINDOW_SECONDS
        ):
            self._cancel_hands_free()
        else:
            self._last_esc_at = now
            self._bubble.arm_cancel()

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
        self._stop_timer.stop()
        self._max_timer.stop()
        self._hands_free = False
        self._stopping_session = False
        self._hands_free_started_at = None
        self._session_started_at = None
        self._confirming_cancel = False
        self._pressed_at = None
        self._last_esc_at = None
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
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("bakbak")
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)

    command = "settings" if open_settings else "ping"
    if notify_running(command):
        if not open_settings:
            print("BakBak is already running.", flush=True)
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
