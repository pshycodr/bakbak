"""Compact Transliteration feature card for the 2-column Labs grid."""

from typing import Any

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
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
from ui.labs.form_row import make_field_label, make_field_row
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_BEAM_OPTIONS = ("1", "2", "4", "8")


class TransliterationRow(QFrame):
    """Expandable Transliteration feature card under Text output."""

    draft_changed = Signal()
    category = "text_output"
    search_title = "Transliteration"
    search_desc = "Convert Hindi, Tamil, Telugu, Malayalam, and Kannada to Latin script"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LabsFeatureCard")
        self.setProperty("active", False)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()
        self._nam = QNetworkAccessManager(self)
        self._pending_files: list[tuple[str, str]] = []
        self._active_reply: QNetworkReply | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(14, 14, 14, 14)
        header.setSpacing(12)

        self._icon = make_icon_tile("languages", self._theme, is_active=False)
        self._icon.setFixedSize(32, 32)
        header.addWidget(self._icon, 0, Qt.AlignmentFlag.AlignTop)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        title = QLabel(self.search_title)
        title.setObjectName("LabsCardTitle")
        desc = QLabel(self.search_desc)
        desc.setObjectName("LabsCardDesc")
        desc.setWordWrap(True)
        text_col.addWidget(title)
        text_col.addWidget(desc)
        header.addLayout(text_col, 1)

        self.toggle = ToggleSwitch()
        self.toggle.setAccessibleName("Enable Transliteration")
        header.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(58, 0, 14, 14)
        inner.setSpacing(8)

        model_line = QHBoxLayout()
        model_line.setContentsMargins(0, 0, 0, 0)
        model_line.setSpacing(10)
        model_line.addWidget(make_field_label("Model", width=84))
        self.download_btn = QPushButton("Download")
        self.download_btn.setObjectName("PrimaryButton")
        self.download_btn.clicked.connect(self._on_download)
        self.installed_label = QLabel("Installed")
        self._apply_installed_style()
        self.size_note = QLabel("12.8 MB")
        self.size_note.setObjectName("MutedNote")
        model_line.addWidget(self.download_btn)
        model_line.addWidget(self.installed_label)
        model_line.addWidget(self.size_note)
        model_line.addStretch(1)
        inner.addLayout(model_line)

        self.beam_combo = QComboBox()
        self.beam_combo.setObjectName("LabsSelect")
        self.beam_combo.setAccessibleName("Alternatives tried")
        self.beam_combo.setMinimumWidth(84)
        for option in _BEAM_OPTIONS:
            self.beam_combo.addItem(option, int(option))
        inner.addLayout(make_field_row("Alternatives", self.beam_combo, label_width=84))

        self.model_hint = QLabel("Download the model to enable transliteration.")
        self.model_hint.setObjectName("MutedNote")
        self.model_hint.setWordWrap(True)
        inner.addWidget(self.model_hint)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.beam_combo.currentIndexChanged.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def matches_query(self, query: str) -> bool:
        if not query:
            return True
        haystack = (
            f"{self.search_title} {self.search_desc} romanize hinglish indic"
        ).lower()
        return query in haystack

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
        self.download_btn.setText("Downloading…")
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
        self.setProperty("active", is_enabled)
        self.style().unpolish(self)
        self.style().polish(self)
        apply_icon_tile(self._icon, "languages", self._theme, is_active=is_enabled)
        self.download_btn.setVisible(not installed)
        self.installed_label.setVisible(installed)
        self.size_note.setVisible(not installed)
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
