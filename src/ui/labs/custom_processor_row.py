"""Compact Custom processor feature card for the 2-column Labs grid."""

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from ui.labs.collapsible import CollapsibleSection
from ui.labs.form_row import make_field_row
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_TIMEOUT_OPTIONS: tuple[tuple[int, str], ...] = (
    (1000, "1 second"),
    (3000, "3 seconds"),
    (10000, "10 seconds"),
    (30000, "30 seconds"),
    (60000, "60 seconds"),
)


def _apply_placeholder_color(widget: QLineEdit, theme: dict[str, str]) -> None:
    palette = widget.palette()
    placeholder = QColor(theme["muted"])
    placeholder.setAlphaF(0.65)
    palette.setColor(QPalette.ColorRole.PlaceholderText, placeholder)
    widget.setPalette(palette)


class CustomProcessorRow(QFrame):
    """Expandable Custom processor feature card under Text output."""

    draft_changed = Signal()
    category = "text_output"
    search_title = "Custom processor"
    search_desc = "Pipe each transcript through a local command"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LabsFeatureCard")
        self.setProperty("active", False)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(14, 14, 14, 14)
        header.setSpacing(12)

        self._icon = make_icon_tile("term", self._theme, is_active=False)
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
        self.toggle.setAccessibleName("Enable Custom processor")
        header.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(58, 0, 14, 14)
        inner.setSpacing(8)

        self.command_input = QLineEdit()
        self.command_input.setObjectName("LabsInput")
        self.command_input.setPlaceholderText("python3 ~/fix.py")
        self.command_input.setAccessibleName("Custom processor command")
        _apply_placeholder_color(self.command_input, self._theme)
        inner.addLayout(make_field_row("Command", self.command_input, label_width=76))

        self.timeout_combo = QComboBox()
        self.timeout_combo.setObjectName("LabsSelect")
        self.timeout_combo.setAccessibleName("Command timeout")
        self.timeout_combo.setMinimumWidth(116)
        for milliseconds, label in _TIMEOUT_OPTIONS:
            self.timeout_combo.addItem(label, milliseconds)
        inner.addLayout(make_field_row("Timeout", self.timeout_combo, label_width=76))

        self.fallback_toggle = ToggleSwitch()
        self.fallback_toggle.setAccessibleName(
            "Keep original transcript on empty output"
        )
        inner.addLayout(
            make_field_row("Keep if empty", self.fallback_toggle, label_width=92)
        )

        self.hint_label = QLabel("Add a command above to run it after transcription.")
        self.hint_label.setObjectName("MutedNote")
        self.hint_label.setWordWrap(True)
        inner.addWidget(self.hint_label)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.command_input.textChanged.connect(self._on_changed)
        self.timeout_combo.currentIndexChanged.connect(self._on_changed)
        self.fallback_toggle.toggled.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def matches_query(self, query: str) -> bool:
        if not query:
            return True
        haystack = (
            f"{self.search_title} {self.search_desc} script hook post process"
        ).lower()
        return query in haystack

    def _on_changed(self, *_args: object) -> None:
        self._refresh_visuals(animate=not self._syncing)
        if not self._syncing:
            self.draft_changed.emit()

    def _refresh_visuals(self, *, animate: bool) -> None:
        is_enabled = self.toggle.isChecked()
        self.setProperty("active", is_enabled)
        self.style().unpolish(self)
        self.style().polish(self)
        apply_icon_tile(self._icon, "term", self._theme, is_active=is_enabled)
        self.hint_label.setVisible(is_enabled and not self.command_input.text().strip())
        self.details.set_expanded(is_open=is_enabled, animate=animate)

    def set_reduce_motion(self, *, enabled: bool) -> None:
        self.details.set_reduce_motion(enabled=enabled)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.toggle.set_theme(theme)
        self.fallback_toggle.set_theme(theme)
        _apply_placeholder_color(self.command_input, theme)
        self._refresh_visuals(animate=False)

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        self._syncing = True
        try:
            post_process = draft.get("post_process", {})
            self.toggle.setChecked(bool(post_process.get("enabled", False)))
            command = str(post_process.get("command", ""))
            if self.command_input.text() != command:
                self.command_input.setText(command)
            timeout_ms = int(post_process.get("timeout_ms", 3000))
            timeout_index = self.timeout_combo.findData(timeout_ms)
            if timeout_index >= 0:
                self.timeout_combo.setCurrentIndex(timeout_index)
            self.fallback_toggle.setChecked(
                bool(post_process.get("fallback_on_empty", True))
            )
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        draft["post_process"] = {
            "enabled": self.toggle.isChecked(),
            "command": self.command_input.text().strip(),
            "timeout_ms": int(self.timeout_combo.currentData() or 3000),
            "fallback_on_empty": self.fallback_toggle.isChecked(),
        }
