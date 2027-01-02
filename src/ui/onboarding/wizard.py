from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QResizeEvent
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsScene,
    QGraphicsView,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from constants.settings import settings
from constants.validation import ConfigValidation
from models.download.manager import AsyncDownloadManager
from models.registry import load_registry
from schemas.models import RegistryEntry
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_CREAM,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    RETRY_BACKOFF_S,
)
from ui.onboarding.download import DownloadPage
from ui.onboarding.languages import LanguagesPage
from ui.onboarding.models_page import ModelsPage
from ui.onboarding.utils.fonts import load_onboarding_fonts
from ui.onboarding.utils.formatting import (
    is_model_in_dir,
    load_onboarding_registry,
)
from ui.onboarding.utils.model_helpers import compute_role_picks
from ui.onboarding.welcome import WelcomePage


class SetupWizard(QWidget):
    completed = Signal()

    def __init__(
        self,
        downloader: AsyncDownloadManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        load_onboarding_fonts()
        self.setObjectName("WizardRoot")
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self._downloader = downloader
        self._draft: dict[str, Any] = settings.snapshot()
        self._registry_map: dict[str, RegistryEntry] = load_onboarding_registry()
        self._all_entries: list[RegistryEntry] = load_registry()
        self._required_entries: list[RegistryEntry] = []
        self._retry_attempt = 0
        self._session_active = False
        self._has_hard_failure = False
        self._is_rerun = False

        self.scene = QGraphicsScene(
            0.0, 0.0, float(CANVAS_WIDTH), float(CANVAS_HEIGHT), self
        )
        self.scene.setBackgroundBrush(QColor(COLOR_CREAM))
        self.view = QGraphicsView(self.scene, self)
        self.view.setFrameShape(QFrame.Shape.NoFrame)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.FullViewportUpdate
        )
        self.view.setBackgroundBrush(QColor(COLOR_CREAM))

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self.view)

        self.stack = QStackedWidget()
        self.stack.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self.stack.setStyleSheet(f"QStackedWidget {{ background: {COLOR_CREAM}; }}")
        self.scene.addWidget(self.stack)

        reduce_motion = settings.reduce_motion
        self.welcome_page = WelcomePage(reduce_motion=reduce_motion, parent=self.stack)
        self.languages_page = LanguagesPage(self._registry_map, parent=self.stack)
        self.models_page = ModelsPage(
            self._all_entries, reduce_motion=reduce_motion, parent=self.stack
        )
        self.download_page = DownloadPage(
            reduce_motion=reduce_motion, parent=self.stack
        )

        self.stack.addWidget(self.welcome_page)
        self.stack.addWidget(self.languages_page)
        self.stack.addWidget(self.models_page)
        self.stack.addWidget(self.download_page)

        self.welcome_page.next_requested.connect(self._go_to_languages)
        self.welcome_page.exit_requested.connect(self._exit_rerun)
        self.languages_page.back_requested.connect(
            lambda: self.stack.setCurrentIndex(0)
        )
        self.languages_page.download_requested.connect(self._go_to_models)
        self.languages_page.folder_picker_closed.connect(self._schedule_canvas_restore)
        self.models_page.back_requested.connect(self._go_to_languages)
        self.models_page.skip_requested.connect(self._skip_to_settings)
        self.models_page.proceed_requested.connect(self._start_download)

        self.download_page.cancel_requested.connect(self._cancel_and_back)
        self.download_page.skip_requested.connect(self._skip_to_settings)
        self.download_page.back_requested.connect(self._back_to_models)
        self.download_page.retry_requested.connect(self._retry_missing)
        self.download_page.finish_requested.connect(self._on_finish_clicked)
        self.download_page.hard_failure_occurred.connect(self._on_hard_failure)

        self._retry_timer = QTimer(self)
        self._retry_timer.setSingleShot(True)
        self._retry_timer.timeout.connect(self._retry_missing)

        self._downloader.progress.connect(self._on_progress)
        self._downloader.state_changed.connect(self._on_state_changed)
        self._downloader.queue_finished.connect(self._on_queue_finished)

        self._fit_canvas()

    def set_theme(self, _theme: dict[str, str]) -> None:
        return

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._fit_canvas()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit_canvas()

    def _schedule_canvas_restore(self) -> None:
        QTimer.singleShot(0, self._restore_canvas)

    def _restore_canvas(self) -> None:
        self.stack.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self._fit_canvas()

    def _fit_canvas(self) -> None:
        view_w = max(1, self.view.viewport().width())
        view_h = max(1, self.view.viewport().height())
        if view_w < 100 or view_h < 100:
            view_w = max(1, self.width())
            view_h = max(1, self.height())
        scale = min(1.0, view_w / CANVAS_WIDTH, view_h / CANVAS_HEIGHT)
        self.view.resetTransform()
        if scale < 0.995:
            self.view.scale(scale, scale)
        self.view.centerOn(CANVAS_WIDTH / 2.0, CANVAS_HEIGHT / 2.0)

    def _go_to_languages(self) -> None:
        self._session_active = False
        self._retry_timer.stop()
        self.languages_page.refresh_from_settings()
        self.stack.setCurrentIndex(1)

    def _go_to_models(
        self,
        langs: list[str],
        models_dir_str: str,
        _val: ConfigValidation,
    ) -> None:
        self._session_active = False
        self._retry_timer.stop()
        self.models_page.configure(langs, models_dir_str)
        self.stack.setCurrentIndex(2)

    def _back_to_models(self) -> None:
        self._cancel_and_back()

    def _start_download(
        self,
        selected_entries: list[RegistryEntry],
        langs: list[str],
        models_dir_str: str,
        is_formatter_enabled: bool,
    ) -> None:
        self._draft = settings.snapshot()
        self._draft["enabled_languages"] = langs
        self._draft["fallback_language"] = "en" if "en" in langs else langs[0]
        has_en = "en" in langs
        has_in = any(code != "en" for code in langs)
        self._draft["engines"]["whisper_enabled"] = has_en
        self._draft["engines"]["hima_enabled"] = has_in
        self._draft["engines"]["english_engine"] = "whisper" if has_en else "hima"
        self._draft["pipeline"]["formatter_enabled"] = is_formatter_enabled
        self._draft["models"]["dir"] = models_dir_str
        en_pick, in_pick, extra_pick = compute_role_picks(
            [e for e in selected_entries if e.category == "transcription"]
        )
        self._draft["roles"]["english"] = en_pick.id if en_pick is not None else ""
        self._draft["roles"]["indian"] = in_pick.id if in_pick is not None else ""
        self._draft["roles"]["other"] = extra_pick.id if extra_pick is not None else ""
        self._draft["setup"]["completed"] = self._is_rerun
        settings.apply_snapshot(self._draft)

        models_dir = Path(models_dir_str).expanduser()
        self._required_entries = list(selected_entries)
        missing = [
            entry
            for entry in self._required_entries
            if not is_model_in_dir(models_dir, entry)
        ]
        self._retry_attempt = 0
        self._has_hard_failure = False
        self._session_active = True
        self.stack.setCurrentIndex(3)
        if not missing:
            self.download_page.start_session(
                self._required_entries, models_dir, already_done=True
            )
            self._mark_setup_done()
            return
        self.download_page.start_session(
            self._required_entries, models_dir, already_done=False
        )
        self._downloader.set_models_dir(models_dir)
        for entry in missing:
            self._downloader.enqueue(entry)

    def _retry_missing(self) -> None:
        if not self._session_active:
            return
        self._has_hard_failure = False
        models_dir = Path(str(self._draft["models"]["dir"])).expanduser()
        missing = [
            entry
            for entry in self._required_entries
            if not is_model_in_dir(models_dir, entry)
        ]
        if not missing:
            self._mark_setup_done()
            self.download_page.mark_all_finished()
            return
        self._downloader.set_models_dir(models_dir)
        for entry in missing:
            self._downloader.enqueue(entry)

    def _on_hard_failure(self) -> None:
        self._has_hard_failure = True
        self._retry_timer.stop()
        self._downloader.cancel_all()

    def _cancel_and_back(self) -> None:
        self._session_active = False
        self._retry_timer.stop()
        self._downloader.cancel_all()
        self.download_page.shutdown()
        self.stack.setCurrentIndex(2)

    def _on_progress(
        self, model_id: str, done: int, total: int, _speed: float, _eta: int
    ) -> None:
        if not self._session_active:
            return
        self.download_page.on_progress(model_id, done, total)

    def _on_state_changed(self, model_id: str, state: str, message: str) -> None:
        if not self._session_active:
            return
        self.download_page.on_state_changed(model_id, state, message)

    def _on_queue_finished(self) -> None:
        if not self._session_active or self._has_hard_failure:
            return
        models_dir = Path(str(self._draft["models"]["dir"])).expanduser()
        all_ok = all(
            is_model_in_dir(models_dir, entry) for entry in self._required_entries
        )
        if all_ok:
            self._mark_setup_done()
            self.download_page.mark_all_finished()
            return
        delay_s = RETRY_BACKOFF_S[min(self._retry_attempt, len(RETRY_BACKOFF_S) - 1)]
        self._retry_attempt += 1
        self._retry_timer.start(delay_s * 1000)

    def _mark_setup_done(self) -> None:
        self._session_active = False
        self._retry_timer.stop()
        self._draft["setup"]["completed"] = True
        settings.apply_snapshot(self._draft)

    def start_rerun(self) -> None:
        self._is_rerun = True
        self._session_active = False
        self._has_hard_failure = False
        self._retry_timer.stop()
        self.languages_page.refresh_from_settings()
        self.welcome_page.set_rerun_mode(is_rerun=True)
        self.stack.setCurrentIndex(0)

    def _exit_rerun(self) -> None:
        self._session_active = False
        self._retry_timer.stop()
        self.download_page.shutdown()
        self._is_rerun = False
        self.welcome_page.set_rerun_mode(is_rerun=False)
        self.completed.emit()

    def _skip_to_settings(self) -> None:
        self._session_active = False
        self._retry_timer.stop()
        self._downloader.cancel_all()
        self.download_page.shutdown()
        snapshot = settings.snapshot()
        snapshot["setup"]["completed"] = True
        settings.apply_snapshot(snapshot)
        self._is_rerun = False
        self.welcome_page.set_rerun_mode(is_rerun=False)
        self.completed.emit()

    def _on_finish_clicked(self) -> None:
        self.download_page.shutdown()
        self._is_rerun = False
        self.welcome_page.set_rerun_mode(is_rerun=False)
        self.completed.emit()
