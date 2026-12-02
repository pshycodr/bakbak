from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from constants.validation import ConfigValidation
from models.catalog import (
    format_bytes,
    get_model_specs,
    is_model_installed,
    missing_download_bytes,
)
from models.download_manager import DownloadManager
from ui.model_cards import (
    EngineCard,
    EnglishEngineRow,
    ModelFolderRow,
    SupportingModelRow,
)
from ui.widgets import SettingCard


class ModelsPage(QWidget):
    """Models page managing engines, supporting models, folder, and downloads."""

    draft_changed = Signal()
    folder_change_requested = Signal(str)
    remove_model_requested = Signal(str)
    retry_model_requested = Signal(str)

    def __init__(
        self, downloader: DownloadManager, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._downloader = downloader
        self._syncing = False

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Models")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Choose which speech engines to install and where model files are stored."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        self.warning_banner = QFrame()
        self.warning_banner.setObjectName("WarningBanner")
        wb_layout = QHBoxLayout(self.warning_banner)
        wb_layout.setContentsMargins(16, 12, 16, 12)
        self.warning_label = QLabel()
        self.warning_label.setObjectName("SettingHelper")
        self.warning_label.setWordWrap(True)
        wb_layout.addWidget(self.warning_label)
        self.warning_banner.hide()
        root.addWidget(self.warning_banner)

        specs = get_model_specs()
        self.whisper_card = EngineCard(specs["whisper"])
        self.hima_card = EngineCard(specs["hima"])
        self.english_row = EnglishEngineRow()

        self.whisper_card.toggled.connect(self._on_widget_changed)
        self.hima_card.toggled.connect(self._on_widget_changed)
        self.english_row.changed.connect(self._on_widget_changed)

        for card in (self.whisper_card, self.hima_card):
            card.cancel_requested.connect(self._downloader.cancel_model)
            card.retry_requested.connect(self.retry_model_requested)
            card.remove_requested.connect(self.remove_model_requested)

        root.addWidget(self.whisper_card)
        root.addWidget(self.hima_card)
        root.addWidget(self.english_row)

        supp_header = QLabel("SUPPORTING MODELS")
        supp_header.setObjectName("SectionHeader")
        root.addWidget(supp_header)

        supp_card = SettingCard()
        self.supporting_rows: dict[str, SupportingModelRow] = {}
        for mid in ("detector", "clear", "s1-mini"):
            row = SupportingModelRow(specs[mid])
            row.cancel_requested.connect(self._downloader.cancel_model)
            row.retry_requested.connect(self.retry_model_requested)
            row.remove_requested.connect(self.remove_model_requested)
            self.supporting_rows[mid] = row
            supp_card.add_row(row)
        root.addWidget(supp_card)

        self.folder_row = ModelFolderRow()
        self.folder_row.folder_changed.connect(self.folder_change_requested)
        root.addWidget(self.folder_row)

        self.overall_card = QFrame()
        self.overall_card.setObjectName("Surface2Card")
        ov = QVBoxLayout(self.overall_card)
        ov.setContentsMargins(16, 12, 16, 12)
        ov.setSpacing(8)
        ov_top = QHBoxLayout()
        self.overall_label = QLabel("Downloading models...")
        self.overall_label.setObjectName("SettingTitle")
        self.cancel_all_btn = QPushButton("Cancel all")
        self.cancel_all_btn.setObjectName("ControlButton")
        self.cancel_all_btn.clicked.connect(self._downloader.cancel_all)
        ov_top.addWidget(self.overall_label)
        ov_top.addStretch(1)
        ov_top.addWidget(self.cancel_all_btn)
        self.overall_bar = QProgressBar()
        self.overall_bar.setRange(0, 1000)
        ov.addLayout(ov_top)
        ov.addWidget(self.overall_bar)
        self.overall_card.hide()
        root.addWidget(self.overall_card)

        root.addStretch(1)

    def _on_widget_changed(self, *_args) -> None:
        if not self._syncing:
            self.draft_changed.emit()

    def set_theme(self, theme: dict[str, str]) -> None:
        self.whisper_card.set_theme(theme)
        self.hima_card.set_theme(theme)

    def sync_from_draft(
        self, draft: dict[str, Any], validation: ConfigValidation
    ) -> tuple[bool, str, int]:
        self._syncing = True
        try:
            engines = draft["engines"]
            self.whisper_card.toggle.setChecked(bool(engines["whisper_enabled"]))
            self.hima_card.toggle.setChecked(bool(engines["hima_enabled"]))

            if validation.warnings:
                self.warning_label.setText("\n".join(validation.warnings))
                self.warning_banner.show()
            else:
                self.warning_banner.hide()

            lock_reason = ""
            if validation.english_engine_locked:
                lock_reason = (
                    "Only Whisper is enabled, so English uses Whisper."
                    if validation.effective_english_engine == "whisper"
                    else "Only Hima ASR is enabled, so English uses Hima ASR."
                )
            self.english_row.set_state(
                validation.effective_english_engine,
                validation.english_engine_locked,
                lock_reason,
            )

            specs = get_model_specs(
                whisper_model=draft["whisper_model"],
                clear_file=draft["clear_file"],
            )
            models_dir = Path(draft["models"]["dir"]).expanduser()

            self.whisper_card.update_spec(specs["whisper"])
            self.hima_card.update_spec(specs["hima"])

            for mid, card in (
                ("whisper", self.whisper_card),
                ("hima", self.hima_card),
            ):
                installed = is_model_installed(models_dir, specs[mid])
                state = self._downloader.state_for(mid, installed)
                card.set_state(state, self._downloader.error_for(mid))

            detector_reason = (
                "Required because both Whisper and Hima ASR are enabled."
                if validation.detector_required
                else "Skipped automatically because only one engine is enabled."
            )
            cleaner_reason = (
                "Enabled in Pipeline settings."
                if validation.cleaner_required
                else "Disabled in Pipeline settings."
            )
            if not draft["pipeline"]["formatter_enabled"]:
                formatter_reason = "Disabled in Pipeline settings."
            elif validation.formatter_required:
                formatter_reason = "Formats Whisper English transcripts."
            else:
                formatter_reason = (
                    "Not used because English does not route through Whisper."
                )

            reasons = {
                "detector": detector_reason,
                "clear": cleaner_reason,
                "s1-mini": formatter_reason,
            }
            for mid, row in self.supporting_rows.items():
                row.update_spec(specs[mid], reasons[mid])
                installed = is_model_installed(models_dir, specs[mid])
                state = self._downloader.state_for(mid, installed)
                row.set_state(state, self._downloader.error_for(mid))

            needed_bytes = missing_download_bytes(
                models_dir,
                validation.required_models,
                draft["whisper_model"],
                draft["clear_file"],
            )
            ok, err = self.folder_row.set_path(draft["models"]["dir"], needed_bytes)
            self.overall_card.setVisible(self._downloader.is_running())
            return ok, err, needed_bytes
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        draft["engines"]["whisper_enabled"] = self.whisper_card.toggle.isChecked()
        draft["engines"]["hima_enabled"] = self.hima_card.toggle.isChecked()
        draft["engines"]["english_engine"] = self.english_row.control.value()
        draft["models"]["dir"] = self.folder_row.path_edit.text().strip()

    def on_download_progress(
        self, model_id: str, done: int, total: int, speed: float, eta: float
    ) -> None:
        if model_id == "whisper":
            self.whisper_card.set_progress(done, total, speed, eta)
        elif model_id == "hima":
            self.hima_card.set_progress(done, total, speed, eta)
        elif model_id in self.supporting_rows:
            self.supporting_rows[model_id].set_progress(done, total, speed, eta)

    def on_download_state(self, model_id: str, state: str, message: str) -> None:
        if model_id == "whisper":
            self.whisper_card.set_state(state, message)
        elif model_id == "hima":
            self.hima_card.set_state(state, message)
        elif model_id in self.supporting_rows:
            self.supporting_rows[model_id].set_state(state, message)
        self.overall_card.setVisible(self._downloader.is_running())

    def on_overall_progress(self, done: int, total: int) -> None:
        self.overall_card.setVisible(self._downloader.is_running())
        ratio = int(min(1000, (done / max(total, 1)) * 1000))
        self.overall_bar.setValue(ratio)
        self.overall_label.setText(
            f"Downloading models ({format_bytes(done)} / {format_bytes(total)})"
        )
