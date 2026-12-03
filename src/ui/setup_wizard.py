from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from constants.settings import settings
from constants.validation import validate_config
from models.catalog import (
    format_bytes,
    get_model_specs,
    is_model_installed,
    missing_download_bytes,
    missing_models,
)
from models.download_manager import STATE_FAILED, DownloadManager
from ui.model_cards import EngineCard, EnglishEngineRow, ModelFolderRow
from ui.theme import logo_pixmap
from ui.widgets import AnimatedStackedWidget, SegmentedControl


class SetupWizard(QWidget):
    """Four-step first-run setup wizard sharing widgets with the settings pages."""

    completed = Signal()

    def __init__(
        self, downloader: DownloadManager, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setObjectName("WizardRoot")
        self._downloader = downloader
        self._draft: dict[str, Any] = settings.snapshot()
        self._syncing = False
        self._progress_bars: dict[str, tuple[QLabel, QProgressBar, QLabel]] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 24)
        root.setSpacing(16)

        self.stack = AnimatedStackedWidget()
        self.stack.addWidget(self._build_welcome_step())
        self.stack.addWidget(self._wrap_scroll(self._build_engines_step()))
        self.stack.addWidget(self._build_folder_step())
        self.stack.addWidget(self._build_download_step())
        self.stack.addWidget(self._build_done_step())
        root.addWidget(self.stack, 1)

        self._downloader.progress.connect(self._on_progress)
        self._downloader.state_changed.connect(self._on_state_changed)
        self._downloader.overall_progress.connect(self._on_overall)
        self._downloader.finished.connect(self._on_finished)

        self._sync_engines_ui()

    @staticmethod
    def _wrap_scroll(widget: QWidget) -> QScrollArea:
        widget.setObjectName("PageScrollContent")
        widget.setAutoFillBackground(True)
        scroll = QScrollArea()
        scroll.setObjectName("PageScroll")
        scroll.viewport().setObjectName("PageScrollViewport")
        scroll.viewport().setAutoFillBackground(True)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(widget)
        return scroll

    def _build_welcome_step(self) -> QWidget:
        page = QWidget()
        col = QVBoxLayout(page)
        col.addStretch(1)

        logo = QLabel()
        pix = logo_pixmap(112)
        if not pix.isNull():
            logo.setPixmap(pix)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Welcome to BakBak")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        desc = QLabel(
            "Fast, private voice dictation on your computer for English and Indian languages."
        )
        desc.setObjectName("PageSubtitle")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)

        cont = QPushButton("Continue")
        cont.setObjectName("PrimaryButton")
        cont.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        cont.clicked.connect(lambda: self.stack.setCurrentIndex(1))

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        btn_row.addWidget(cont)
        btn_row.addStretch(1)

        col.addWidget(logo)
        col.addSpacing(12)
        col.addWidget(title)
        col.addWidget(desc)
        col.addSpacing(20)
        col.addLayout(btn_row)
        col.addStretch(1)
        return page

    def _build_engines_step(self) -> QWidget:
        page = QWidget()
        page.setObjectName("PageScrollContent")
        col = QVBoxLayout(page)
        col.setSpacing(14)

        title = QLabel("Choose speech engines")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Pick a preset or toggle individual engines below.")
        subtitle.setObjectName("PageSubtitle")
        col.addWidget(title)
        col.addWidget(subtitle)

        self.preset_control = SegmentedControl(
            [
                ("indic", "Indian languages only (Hima)"),
                ("english", "English only (Whisper)"),
                ("both", "Both"),
            ]
        )
        self.preset_control.set_value("both")
        self.preset_control.changed.connect(self._apply_preset)
        col.addWidget(self.preset_control)

        specs = get_model_specs()
        self.whisper_card = EngineCard(specs["whisper"])
        self.hima_card = EngineCard(specs["hima"])
        self.english_row = EnglishEngineRow()

        self.whisper_card.toggled.connect(self._on_engine_edited)
        self.hima_card.toggled.connect(self._on_engine_edited)
        self.english_row.changed.connect(self._on_engine_edited)

        col.addWidget(self.whisper_card)
        col.addWidget(self.hima_card)
        col.addWidget(self.english_row)

        self.engine_error = QLabel()
        self.engine_error.setObjectName("InlineError")
        self.engine_error.hide()
        col.addWidget(self.engine_error)

        nav = QHBoxLayout()
        back = QPushButton("Back")
        back.setObjectName("ControlButton")
        back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.engines_next = QPushButton("Continue")
        self.engines_next.setObjectName("PrimaryButton")
        self.engines_next.clicked.connect(self._go_to_folder_step)
        nav.addWidget(back)
        nav.addStretch(1)
        nav.addWidget(self.engines_next)
        col.addLayout(nav)
        return page

    def _build_folder_step(self) -> QWidget:
        page = QWidget()
        col = QVBoxLayout(page)
        col.setSpacing(16)

        title = QLabel("Choose model folder")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Models are stored locally on your disk and never leave your computer."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        col.addWidget(title)
        col.addWidget(subtitle)

        self.folder_row = ModelFolderRow()
        self.folder_row.folder_changed.connect(self._on_folder_changed)
        col.addWidget(self.folder_row)

        self.download_summary = QLabel()
        self.download_summary.setObjectName("SettingTitle")
        col.addWidget(self.download_summary)
        col.addStretch(1)

        nav = QHBoxLayout()
        back = QPushButton("Back")
        back.setObjectName("ControlButton")
        back.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        self.install_btn = QPushButton("Save and download")
        self.install_btn.setObjectName("PrimaryButton")
        self.install_btn.clicked.connect(self._start_install)
        nav.addWidget(back)
        nav.addStretch(1)
        nav.addWidget(self.install_btn)
        col.addLayout(nav)
        return page

    def _build_download_step(self) -> QWidget:
        page = QWidget()
        col = QVBoxLayout(page)
        col.setSpacing(14)

        title = QLabel("Installing models")
        title.setObjectName("PageTitle")
        col.addWidget(title)

        self.dl_overall_label = QLabel("Preparing downloads...")
        self.dl_overall_label.setObjectName("SettingTitle")
        self.dl_overall_bar = QProgressBar()
        self.dl_overall_bar.setRange(0, 1000)
        col.addWidget(self.dl_overall_label)
        col.addWidget(self.dl_overall_bar)

        self.dl_list_box = QVBoxLayout()
        self.dl_list_box.setSpacing(10)
        col.addLayout(self.dl_list_box)

        self.dl_error = QLabel()
        self.dl_error.setObjectName("InlineError")
        self.dl_error.setWordWrap(True)
        self.dl_error.hide()
        col.addWidget(self.dl_error)
        col.addStretch(1)

        nav = QHBoxLayout()
        self.dl_back_btn = QPushButton("Back")
        self.dl_back_btn.setObjectName("ControlButton")
        self.dl_back_btn.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        self.dl_back_btn.hide()

        self.dl_cancel_btn = QPushButton("Cancel")
        self.dl_cancel_btn.setObjectName("ControlButton")
        self.dl_cancel_btn.clicked.connect(self._cancel_install)

        self.dl_retry_btn = QPushButton("Retry")
        self.dl_retry_btn.setObjectName("PrimaryButton")
        self.dl_retry_btn.clicked.connect(self._start_install)
        self.dl_retry_btn.hide()

        nav.addWidget(self.dl_back_btn)
        nav.addStretch(1)
        nav.addWidget(self.dl_cancel_btn)
        nav.addWidget(self.dl_retry_btn)
        col.addLayout(nav)
        return page

    def _build_done_step(self) -> QWidget:
        page = QWidget()
        col = QVBoxLayout(page)
        col.addStretch(1)

        title = QLabel("You are ready to dictate")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        hint = QLabel(f"Hold {settings.hotkey} whenever you want to speak.")
        hint.setObjectName("PageSubtitle")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        finish = QPushButton("Finish")
        finish.setObjectName("PrimaryButton")
        finish.clicked.connect(self.completed.emit)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(finish)
        row.addStretch(1)

        col.addWidget(title)
        col.addWidget(hint)
        col.addSpacing(20)
        col.addLayout(row)
        col.addStretch(1)
        return page

    def set_theme(self, theme: dict[str, str]) -> None:
        self.whisper_card.set_theme(theme)
        self.hima_card.set_theme(theme)

    def _apply_preset(self, preset: str) -> None:
        if self._syncing:
            return
        if preset == "indic":
            self._draft["engines"]["whisper_enabled"] = False
            self._draft["engines"]["hima_enabled"] = True
            self._draft["engines"]["english_engine"] = "hima"
        elif preset == "english":
            self._draft["engines"]["whisper_enabled"] = True
            self._draft["engines"]["hima_enabled"] = False
            self._draft["engines"]["english_engine"] = "whisper"
        else:
            self._draft["engines"]["whisper_enabled"] = True
            self._draft["engines"]["hima_enabled"] = True
            self._draft["engines"]["english_engine"] = "whisper"
        self._sync_engines_ui()

    def _on_engine_edited(self, *_args) -> None:
        if self._syncing:
            return
        self._draft["engines"]["whisper_enabled"] = self.whisper_card.toggle.isChecked()
        self._draft["engines"]["hima_enabled"] = self.hima_card.toggle.isChecked()
        self._draft["engines"]["english_engine"] = self.english_row.control.value()
        self._sync_engines_ui()

    def _sync_engines_ui(self) -> None:
        self._syncing = True
        try:
            eng = self._draft["engines"]
            self.whisper_card.toggle.setChecked(bool(eng["whisper_enabled"]))
            self.hima_card.toggle.setChecked(bool(eng["hima_enabled"]))
            val = validate_config(
                whisper_enabled=bool(eng["whisper_enabled"]),
                hima_enabled=bool(eng["hima_enabled"]),
                english_engine=str(eng["english_engine"]),
                cleaner_enabled=bool(self._draft["pipeline"]["cleaner_enabled"]),
                formatter_enabled=bool(self._draft["pipeline"]["formatter_enabled"]),
            )
            lock_reason = ""
            if val.english_engine_locked:
                lock_reason = (
                    "Only Whisper is enabled."
                    if val.effective_english_engine == "whisper"
                    else "Only Hima ASR is enabled."
                )
            self.english_row.set_state(
                val.effective_english_engine, val.english_engine_locked, lock_reason
            )
            if val.valid:
                self.engine_error.hide()
                self.engines_next.setEnabled(True)
            else:
                self.engine_error.setText(val.errors[0])
                self.engine_error.show()
                self.engines_next.setEnabled(False)
        finally:
            self._syncing = False

    def _go_to_folder_step(self) -> None:
        self._refresh_folder_step()
        self.stack.setCurrentIndex(2)

    def _on_folder_changed(self, path_str: str) -> None:
        self._draft["models"]["dir"] = path_str
        self._refresh_folder_step()

    def _refresh_folder_step(self) -> None:
        eng = self._draft["engines"]
        val = validate_config(
            whisper_enabled=bool(eng["whisper_enabled"]),
            hima_enabled=bool(eng["hima_enabled"]),
            english_engine=str(eng["english_engine"]),
            cleaner_enabled=bool(self._draft["pipeline"]["cleaner_enabled"]),
            formatter_enabled=bool(self._draft["pipeline"]["formatter_enabled"]),
        )
        models_dir = Path(self._draft["models"]["dir"]).expanduser()
        needed = missing_download_bytes(
            models_dir,
            val.required_models,
            self._draft["whisper_model"],
            self._draft["clear_file"],
        )
        ok, _err = self.folder_row.set_path(self._draft["models"]["dir"], needed)
        self.install_btn.setEnabled(ok)
        if needed > 0:
            self.download_summary.setText(f"Will download {format_bytes(needed)}")
        else:
            self.download_summary.setText("All required models are already installed.")

    def _start_install(self) -> None:
        eng = self._draft["engines"]
        val = validate_config(
            whisper_enabled=bool(eng["whisper_enabled"]),
            hima_enabled=bool(eng["hima_enabled"]),
            english_engine=str(eng["english_engine"]),
            cleaner_enabled=bool(self._draft["pipeline"]["cleaner_enabled"]),
            formatter_enabled=bool(self._draft["pipeline"]["formatter_enabled"]),
        )
        models_dir = Path(self._draft["models"]["dir"]).expanduser()
        to_get = missing_models(
            models_dir,
            val.required_models,
            self._draft["whisper_model"],
            self._draft["clear_file"],
        )
        self._clear_download_rows()
        self.dl_error.hide()
        self.dl_back_btn.hide()
        self.dl_retry_btn.hide()
        self.dl_cancel_btn.show()

        for spec in to_get:
            title = QLabel(spec.title)
            title.setObjectName("SettingTitle")
            bar = QProgressBar()
            bar.setRange(0, 1000)
            status = QLabel("Queued")
            status.setObjectName("MutedNote")
            self.dl_list_box.addWidget(title)
            self.dl_list_box.addWidget(bar)
            self.dl_list_box.addWidget(status)
            self._progress_bars[spec.model_id] = (title, bar, status)

        self.stack.setCurrentIndex(3)
        if not to_get:
            self._mark_setup_done()
            self.stack.setCurrentIndex(4)
            return
        self._downloader.start(to_get, models_dir)

    def _clear_download_rows(self) -> None:
        self._progress_bars.clear()
        while self.dl_list_box.count():
            item = self.dl_list_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _cancel_install(self) -> None:
        self._downloader.cancel_all()
        self.dl_cancel_btn.hide()
        self.dl_back_btn.show()
        self.dl_retry_btn.show()

    def _on_progress(
        self, model_id: str, done: int, total: int, speed: float, eta: float
    ) -> None:
        if model_id in self._progress_bars:
            _, bar, status = self._progress_bars[model_id]
            bar.setValue(int(min(1000, (done / max(total, 1)) * 1000)))
            status.setText(
                f"{format_bytes(done)} / {format_bytes(total)}  •  {format_bytes(int(speed))}/s"
            )

    def _on_state_changed(self, model_id: str, state: str, message: str) -> None:
        if model_id in self._progress_bars:
            _, _, status = self._progress_bars[model_id]
            status.setText(message or state.replace("_", " ").title())
        if state == STATE_FAILED and message:
            self.dl_error.setText(message)
            self.dl_error.show()

    def _on_overall(self, done: int, total: int) -> None:
        self.dl_overall_bar.setValue(int(min(1000, (done / max(total, 1)) * 1000)))
        self.dl_overall_label.setText(
            f"Downloading ({format_bytes(done)} / {format_bytes(total)})"
        )

    def _on_finished(self, all_ok: bool) -> None:
        if self.stack.currentIndex() != 3:
            return
        self.dl_cancel_btn.hide()
        if all_ok and self._all_required_installed():
            self._mark_setup_done()
            self.stack.setCurrentIndex(4)
        else:
            self.dl_back_btn.show()
            self.dl_retry_btn.show()

    def _all_required_installed(self) -> bool:
        eng = self._draft["engines"]
        val = validate_config(
            whisper_enabled=bool(eng["whisper_enabled"]),
            hima_enabled=bool(eng["hima_enabled"]),
            english_engine=str(eng["english_engine"]),
            cleaner_enabled=bool(self._draft["pipeline"]["cleaner_enabled"]),
            formatter_enabled=bool(self._draft["pipeline"]["formatter_enabled"]),
        )
        models_dir = Path(self._draft["models"]["dir"]).expanduser()
        specs = get_model_specs(self._draft["whisper_model"], self._draft["clear_file"])
        return all(
            is_model_installed(models_dir, specs[mid]) for mid in val.required_models
        )

    def _mark_setup_done(self) -> None:
        self._draft["setup"]["completed"] = True
        settings.apply_snapshot(self._draft)
