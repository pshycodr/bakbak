from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.catalog import (
    ModelSpec,
    format_bytes,
    is_model_installed,
    validate_models_dir,
)
from models.download_manager import (
    STATE_DOWNLOADING,
    STATE_FAILED,
    STATE_INSTALLED,
    STATE_NOT_INSTALLED,
    STATE_QUEUED,
    STATE_VERIFYING,
)
from ui.theme import get_theme, link_html
from ui.widgets import SegmentedControl, ToggleSwitch

_STATE_LABELS = {
    STATE_NOT_INSTALLED: "Not installed",
    STATE_QUEUED: "Queued",
    STATE_DOWNLOADING: "Downloading",
    STATE_VERIFYING: "Verifying",
    STATE_INSTALLED: "Installed",
    STATE_FAILED: "Failed",
}


class EngineCard(QFrame):
    """Card for Whisper or Hima ASR engine with status, toggle, progress, and actions."""

    toggled = Signal(bool)
    cancel_requested = Signal(str)
    retry_requested = Signal(str)
    remove_requested = Signal(str)

    def __init__(self, spec: ModelSpec, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SettingCard")
        self._spec = spec
        self._state = STATE_NOT_INSTALLED

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(12)

        info = QVBoxLayout()
        info.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.title_label = QLabel(spec.title)
        self.title_label.setObjectName("SettingTitle")
        self.size_label = QLabel(format_bytes(spec.approx_bytes))
        self.size_label.setObjectName("MutedNote")
        self.status_pill = QLabel("Not installed")
        self.status_pill.setObjectName("StatusPill")
        title_row.addWidget(self.title_label)
        title_row.addWidget(self.size_label)
        title_row.addWidget(self.status_pill)
        title_row.addStretch(1)

        self.subtitle_label = QLabel(spec.subtitle)
        self.subtitle_label.setObjectName("SettingHelper")
        self.subtitle_label.setWordWrap(True)

        info.addLayout(title_row)
        info.addWidget(self.subtitle_label)

        self.toggle = ToggleSwitch()
        self.toggle.toggled.connect(self.toggled)

        top.addLayout(info, 1)
        top.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(top)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.hide()

        self.progress_label = QLabel()
        self.progress_label.setObjectName("MutedNote")
        self.progress_label.hide()

        self.error_label = QLabel()
        self.error_label.setObjectName("InlineError")
        self.error_label.setWordWrap(True)
        self.error_label.hide()

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.licence_label = QLabel(
            link_html(spec.licence_url, spec.licence_name, get_theme()["accent"])
        )
        self.licence_label.setObjectName("MutedNote")
        self.licence_label.setOpenExternalLinks(True)
        actions.addWidget(self.licence_label)
        actions.addStretch(1)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("ControlButton")
        self.cancel_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.cancel_btn.clicked.connect(
            lambda: self.cancel_requested.emit(self._spec.model_id)
        )
        self.cancel_btn.hide()

        self.retry_btn = QPushButton("Retry")
        self.retry_btn.setObjectName("PrimaryButton")
        self.retry_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.retry_btn.clicked.connect(
            lambda: self.retry_requested.emit(self._spec.model_id)
        )
        self.retry_btn.hide()

        self.remove_btn = QPushButton("Remove files")
        self.remove_btn.setObjectName("DangerButton")
        self.remove_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.remove_btn.clicked.connect(self._confirm_remove)
        self.remove_btn.hide()

        actions.addWidget(self.cancel_btn)
        actions.addWidget(self.retry_btn)
        actions.addWidget(self.remove_btn)

        root.addWidget(self.progress_bar)
        root.addWidget(self.progress_label)
        root.addWidget(self.error_label)
        root.addLayout(actions)

    def update_spec(self, spec: ModelSpec) -> None:
        self._spec = spec
        self.title_label.setText(spec.title)
        self.size_label.setText(format_bytes(spec.approx_bytes))
        self.subtitle_label.setText(spec.subtitle)

    def set_theme(self, theme: dict[str, str]) -> None:
        self.toggle.set_theme(theme)
        self.licence_label.setText(
            link_html(self._spec.licence_url, self._spec.licence_name, theme["accent"])
        )

    def set_state(self, state: str, message: str = "") -> None:
        self._state = state
        self.status_pill.setText(_STATE_LABELS.get(state, state))
        self.status_pill.setProperty("state", state)
        self.status_pill.style().unpolish(self.status_pill)
        self.status_pill.style().polish(self.status_pill)

        busy = state in (STATE_QUEUED, STATE_DOWNLOADING, STATE_VERIFYING)
        self.progress_bar.setVisible(busy)
        self.progress_label.setVisible(busy)
        self.cancel_btn.setVisible(busy)
        self.retry_btn.setVisible(state == STATE_FAILED)
        self.remove_btn.setVisible(state == STATE_INSTALLED)
        if state == STATE_QUEUED:
            self.progress_bar.setRange(0, 0)
            self.progress_label.setText("Waiting in download queue...")
        elif state == STATE_VERIFYING:
            self.progress_bar.setRange(0, 0)
            self.progress_label.setText(message or "Verifying downloaded files...")
        elif state == STATE_FAILED and message:
            self.error_label.setText(message)
            self.error_label.show()
        else:
            self.error_label.hide()

    def set_progress(self, done: int, total: int, speed: float, eta: float) -> None:
        self.progress_bar.setRange(0, 1000)
        ratio = int(min(1000, (done / max(total, 1)) * 1000))
        self.progress_bar.setValue(ratio)
        eta_txt = f"{int(eta)}s left" if eta >= 1.0 else "finishing"
        self.progress_label.setText(
            f"{format_bytes(done)} / {format_bytes(total)}  •  {format_bytes(int(speed))}/s  •  {eta_txt}"
        )

    def _confirm_remove(self) -> None:
        reply = QMessageBox.question(
            self,
            "Remove model files",
            f"Delete local files for {self._spec.title}? You can download them again later.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.remove_requested.emit(self._spec.model_id)


class SupportingModelRow(QWidget):
    """Compact row for supporting models (detector, cleaner, S1-mini)."""

    cancel_requested = Signal(str)
    retry_requested = Signal(str)
    remove_requested = Signal(str)

    def __init__(self, spec: ModelSpec, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._spec = spec

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(10)

        col = QVBoxLayout()
        col.setSpacing(2)
        head = QHBoxLayout()
        head.setSpacing(8)
        self.title_label = QLabel(spec.title)
        self.title_label.setObjectName("SettingTitle")
        self.size_label = QLabel(format_bytes(spec.approx_bytes))
        self.size_label.setObjectName("MutedNote")
        self.status_pill = QLabel("Not installed")
        self.status_pill.setObjectName("StatusPill")
        head.addWidget(self.title_label)
        head.addWidget(self.size_label)
        head.addWidget(self.status_pill)
        head.addStretch(1)

        self.reason_label = QLabel(spec.subtitle)
        self.reason_label.setObjectName("SettingHelper")
        self.reason_label.setWordWrap(True)

        col.addLayout(head)
        col.addWidget(self.reason_label)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("ControlButton")
        self.cancel_btn.clicked.connect(
            lambda: self.cancel_requested.emit(self._spec.model_id)
        )
        self.cancel_btn.hide()

        self.retry_btn = QPushButton("Retry")
        self.retry_btn.setObjectName("PrimaryButton")
        self.retry_btn.clicked.connect(
            lambda: self.retry_requested.emit(self._spec.model_id)
        )
        self.retry_btn.hide()

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.setObjectName("DangerButton")
        self.remove_btn.clicked.connect(self._confirm_remove)
        self.remove_btn.hide()

        top.addLayout(col, 1)
        top.addWidget(self.cancel_btn)
        top.addWidget(self.retry_btn)
        top.addWidget(self.remove_btn)
        root.addLayout(top)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.hide()

        self.progress_label = QLabel()
        self.progress_label.setObjectName("MutedNote")
        self.progress_label.hide()

        self.error_label = QLabel()
        self.error_label.setObjectName("InlineError")
        self.error_label.setWordWrap(True)
        self.error_label.hide()

        root.addWidget(self.progress_bar)
        root.addWidget(self.progress_label)
        root.addWidget(self.error_label)

    def update_spec(self, spec: ModelSpec, reason: str) -> None:
        self._spec = spec
        self.title_label.setText(spec.title)
        self.size_label.setText(format_bytes(spec.approx_bytes))
        self.reason_label.setText(reason)

    def set_state(self, state: str, message: str = "") -> None:
        self.status_pill.setText(_STATE_LABELS.get(state, state))
        self.status_pill.setProperty("state", state)
        self.status_pill.style().unpolish(self.status_pill)
        self.status_pill.style().polish(self.status_pill)

        busy = state in (STATE_QUEUED, STATE_DOWNLOADING, STATE_VERIFYING)
        self.progress_bar.setVisible(busy)
        self.progress_label.setVisible(busy)
        self.cancel_btn.setVisible(busy)
        self.retry_btn.setVisible(state == STATE_FAILED)
        self.remove_btn.setVisible(state == STATE_INSTALLED)
        if state == STATE_QUEUED:
            self.progress_bar.setRange(0, 0)
            self.progress_label.setText("Waiting in queue...")
        elif state == STATE_VERIFYING:
            self.progress_bar.setRange(0, 0)
            self.progress_label.setText(message or "Verifying...")
        elif state == STATE_FAILED and message:
            self.error_label.setText(message)
            self.error_label.show()
        else:
            self.error_label.hide()

    def set_progress(self, done: int, total: int, speed: float, eta: float) -> None:
        self.progress_bar.setRange(0, 1000)
        ratio = int(min(1000, (done / max(total, 1)) * 1000))
        self.progress_bar.setValue(ratio)
        eta_txt = f"{int(eta)}s left" if eta >= 1.0 else "finishing"
        self.progress_label.setText(
            f"{format_bytes(done)} / {format_bytes(total)}  •  {format_bytes(int(speed))}/s  •  {eta_txt}"
        )

    def _confirm_remove(self) -> None:
        reply = QMessageBox.question(
            self,
            "Remove model files",
            f"Delete local files for {self._spec.title}? You can download them again later.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.remove_requested.emit(self._spec.model_id)


class EnglishEngineRow(QFrame):
    """Two-option segmented control for choosing the English engine."""

    changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SettingCard")
        row = QHBoxLayout(self)
        row.setContentsMargins(20, 16, 20, 16)
        row.setSpacing(12)

        col = QVBoxLayout()
        col.setSpacing(4)
        self.title_label = QLabel("English speech engine")
        self.title_label.setObjectName("SettingTitle")
        self.helper_label = QLabel(
            "Choose which engine transcribes English when both engines are enabled."
        )
        self.helper_label.setObjectName("SettingHelper")
        self.helper_label.setWordWrap(True)
        col.addWidget(self.title_label)
        col.addWidget(self.helper_label)

        self.control = SegmentedControl([("whisper", "Whisper"), ("hima", "Hima ASR")])
        self.control.changed.connect(self.changed)

        row.addLayout(col, 1)
        row.addWidget(self.control, 0, Qt.AlignmentFlag.AlignVCenter)

    def set_state(self, value: str, locked: bool, reason: str) -> None:
        self.control.set_value(value)
        self.control.setEnabled(not locked)
        if locked:
            self.control.setToolTip(reason)
            self.helper_label.setText(reason)
        else:
            self.control.setToolTip("")
            self.helper_label.setText(
                "Choose which engine transcribes English when both engines are enabled."
            )


class ModelFolderRow(QFrame):
    """Model storage folder selector with free disk space and inline validation."""

    folder_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SettingCard")
        self._required_bytes = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(8)

        head = QHBoxLayout()
        title = QLabel("Model folder")
        title.setObjectName("SettingTitle")
        self.space_label = QLabel()
        self.space_label.setObjectName("MutedNote")
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(self.space_label)
        root.addLayout(head)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.path_edit = QLineEdit()
        self.path_edit.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.path_edit.editingFinished.connect(
            lambda: self.folder_changed.emit(self.path_edit.text().strip())
        )
        self.browse_btn = QPushButton("Browse")
        self.browse_btn.setObjectName("ControlButton")
        self.browse_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.browse_btn.clicked.connect(self._browse)
        row.addWidget(self.path_edit, 1)
        row.addWidget(self.browse_btn)
        root.addLayout(row)

        self.error_label = QLabel()
        self.error_label.setObjectName("InlineError")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        root.addWidget(self.error_label)

    def set_path(self, path_str: str, required_bytes: int = 0) -> tuple[bool, str]:
        self._required_bytes = required_bytes
        self.path_edit.setText(path_str)
        return self.validate(required_bytes)

    def validate(self, required_bytes: int | None = None) -> tuple[bool, str]:
        if required_bytes is not None:
            self._required_bytes = required_bytes
        ok, err, free = validate_models_dir(
            self.path_edit.text().strip(), self._required_bytes
        )
        if free > 0:
            self.space_label.setText(f"{format_bytes(free)} free")
        else:
            self.space_label.setText("")
        if ok:
            self.error_label.hide()
        else:
            self.error_label.setText(err)
            self.error_label.show()
        return ok, err

    def _browse(self) -> None:
        current = self.path_edit.text().strip() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Choose model folder", current)
        if chosen:
            self.path_edit.setText(chosen)
            self.validate()
            self.folder_changed.emit(chosen)


def model_installed(models_dir: Path, spec: ModelSpec) -> bool:
    return is_model_installed(models_dir, spec)


def current_theme() -> dict[str, str]:
    return get_theme()
