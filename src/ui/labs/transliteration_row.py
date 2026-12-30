from typing import Any

from PySide6.QtCore import QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.transliterator import (
    INDIC_ONNX_FILES,
    indic_onnx_cache_dir,
    is_indic_onnx_installed,
)
from ui.labs.collapsible import CollapsibleSection
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_BEAM_OPTIONS = ("1", "2", "4", "8")


class TransliterationRow(QWidget):
    """Expandable Transliteration row inside the Labs Text output card."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()
        self._nam = QNetworkAccessManager(self)
        self._pending_files: list[tuple[str, str]] = []
        self._active_reply: QNetworkReply | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(16, 12, 16, 12)
        header.setSpacing(14)

        self._icon = make_icon_tile("languages", self._theme, is_active=False)
        header.addWidget(self._icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        title = QLabel("Transliteration")
        title.setObjectName("SettingTitle")
        desc = QLabel(
            "Write Hindi, Tamil, Telugu, Malayalam, and Kannada in English letters"
        )
        desc.setObjectName("SettingHelper")
        text_col.addWidget(title)
        text_col.addWidget(desc)
        header.addLayout(text_col, 1)

        self.toggle = ToggleSwitch()
        self.toggle.setAccessibleName("Enable Transliteration")
        header.addWidget(self.toggle)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(64, 2, 16, 16)
        inner.setSpacing(10)

        model_line = QHBoxLayout()
        model_line.setSpacing(12)
        model_label = QLabel("Language model, 12.8 MB")
        model_label.setObjectName("SettingHelper")
        self.download_btn = QPushButton("Download")
        self.download_btn.setObjectName("PrimaryButton")
        self.download_btn.clicked.connect(self._on_download)
        self.installed_label = QLabel("Installed")
        self._apply_installed_style()
        model_line.addWidget(model_label, 1)
        model_line.addWidget(self.download_btn)
        model_line.addWidget(self.installed_label)
        inner.addLayout(model_line)

        beam_line = QHBoxLayout()
        beam_line.setSpacing(12)
        beam_label = QLabel("Spellings to try")
        beam_label.setObjectName("SettingHelper")
        self.beam_combo = QComboBox()
        self.beam_combo.setAccessibleName("Spellings to try")
        for option in _BEAM_OPTIONS:
            self.beam_combo.addItem(option, int(option))
        beam_line.addWidget(beam_label, 1)
        beam_line.addWidget(self.beam_combo)
        inner.addLayout(beam_line)

        self.model_hint = QLabel(
            "Download the model to start. Until then your text stays as it is."
        )
        self.model_hint.setObjectName("MutedNote")
        self.model_hint.setWordWrap(True)
        inner.addWidget(self.model_hint)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.beam_combo.currentIndexChanged.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def _apply_installed_style(self) -> None:
        self.installed_label.setStyleSheet(
            f"color: {self._theme['accent']}; font-weight: 600; font-size: 13px;"
        )

    def _on_download(self) -> None:
        if self._active_reply is not None:
            return
        target = indic_onnx_cache_dir()
        target.mkdir(parents=True, exist_ok=True)
        self._pending_files = [
            (name, url)
            for name, url in INDIC_ONNX_FILES
            if not (target / name).is_file() or (target / name).stat().st_size == 0
        ]
        if not self._pending_files:
            self._on_download_done(True, "")
            return
        self.download_btn.setEnabled(False)
        self.download_btn.setText("Downloading...")
        self._download_next()

    def _download_next(self) -> None:
        if not self._pending_files:
            self._on_download_done(True, "")
            return
        name, url = self._pending_files.pop(0)
        request = QNetworkRequest(QUrl(url))
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy,
        )
        reply = self._nam.get(request)
        self._active_reply = reply
        reply.finished.connect(lambda: self._on_file_finished(reply, name))

    def _on_file_finished(self, reply: QNetworkReply, name: str) -> None:
        self._active_reply = None
        if reply.error() != QNetworkReply.NetworkError.NoError:
            error_msg = reply.errorString()
            reply.deleteLater()
            self._pending_files.clear()
            self._on_download_done(False, error_msg)
            return
        try:
            target = indic_onnx_cache_dir()
            target.mkdir(parents=True, exist_ok=True)
            partial_path = target / f"{name}.part"
            partial_path.write_bytes(bytes(reply.readAll().data()))
            partial_path.replace(target / name)
        except OSError as error:
            reply.deleteLater()
            self._pending_files.clear()
            self._on_download_done(False, str(error))
            return
        reply.deleteLater()
        self._download_next()

    def _on_download_done(self, ok: bool, message: str) -> None:
        self._active_reply = None
        if ok:
            self.download_btn.setText("Download")
        else:
            self.download_btn.setEnabled(True)
            self.download_btn.setText("Retry")
            self.model_hint.setText(f"Download failed: {message}")
            self.model_hint.show()
        self._refresh_visuals(animate=False)

    def _on_changed(self, *_args: object) -> None:
        self._refresh_visuals(animate=not self._syncing)
        if not self._syncing:
            self.draft_changed.emit()

    def _refresh_visuals(self, *, animate: bool) -> None:
        is_enabled = self.toggle.isChecked()
        installed = is_indic_onnx_installed()

        apply_icon_tile(self._icon, "languages", self._theme, is_active=is_enabled)
        self.download_btn.setVisible(not installed)
        self.installed_label.setVisible(installed)
        self.model_hint.setVisible(not installed)
        self.details.set_expanded(is_open=is_enabled, animate=animate)

    def set_reduce_motion(self, *, enabled: bool) -> None:
        self.details.set_reduce_motion(enabled=enabled)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.toggle.set_theme(theme)
        self._apply_installed_style()
        self._refresh_visuals(animate=False)

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        self._syncing = True
        try:
            xlit = draft.get("transliteration", {})
            self.toggle.setChecked(bool(xlit.get("enabled", False)))
            beam_text = str(int(xlit.get("onnx_beam_size", 2)))
            beam_index = self.beam_combo.findText(beam_text)
            if beam_index >= 0:
                self.beam_combo.setCurrentIndex(beam_index)
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        xlit = draft.setdefault("transliteration", {})
        xlit["enabled"] = self.toggle.isChecked()
        xlit["engine"] = "indic_onnx"
        xlit["onnx_beam_size"] = int(self.beam_combo.currentData() or 2)
