from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from ui.labs.collapsible import CollapsibleSection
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


class CustomProcessorRow(QWidget):
    """Expandable Custom processor row inside the Labs Text output card."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(16, 12, 16, 12)
        header.setSpacing(14)

        self._icon = make_icon_tile("term", self._theme, is_active=False)
        header.addWidget(self._icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        title = QLabel("Custom processor")
        title.setObjectName("SettingTitle")
        desc = QLabel("Run your own script on the final text")
        desc.setObjectName("SettingHelper")
        text_col.addWidget(title)
        text_col.addWidget(desc)
        header.addLayout(text_col, 1)

        self.toggle = ToggleSwitch()
        self.toggle.setAccessibleName("Enable Custom processor")
        header.addWidget(self.toggle)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(64, 2, 16, 16)
        inner.setSpacing(10)

        cmd_line = QHBoxLayout()
        cmd_line.setSpacing(12)
        cmd_label = QLabel("Command")
        cmd_label.setObjectName("SettingHelper")
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("python3 ~/fix.py")
        self.command_input.setAccessibleName("Custom processor command")
        self.command_input.setMinimumWidth(280)
        cmd_line.addWidget(cmd_label, 1)
        cmd_line.addWidget(self.command_input)
        inner.addLayout(cmd_line)

        timeout_line = QHBoxLayout()
        timeout_line.setSpacing(12)
        timeout_label = QLabel("Stop after")
        timeout_label.setObjectName("SettingHelper")
        self.timeout_combo = QComboBox()
        self.timeout_combo.setAccessibleName("Stop after")
        for milliseconds, label in _TIMEOUT_OPTIONS:
            self.timeout_combo.addItem(label, milliseconds)
        timeout_line.addWidget(timeout_label, 1)
        timeout_line.addWidget(self.timeout_combo)
        inner.addLayout(timeout_line)

        empty_line = QHBoxLayout()
        empty_line.setSpacing(12)
        empty_label = QLabel("Keep my text if the output is empty")
        empty_label.setObjectName("SettingHelper")
        self.fallback_toggle = ToggleSwitch()
        self.fallback_toggle.setAccessibleName("Keep my text if the output is empty")
        empty_line.addWidget(empty_label, 1)
        empty_line.addWidget(self.fallback_toggle)
        inner.addLayout(empty_line)

        self.hint_label = QLabel(
            "Enter a command. Until then your text stays unchanged."
        )
        self.hint_label.setObjectName("MutedNote")
        self.hint_label.setWordWrap(True)
        inner.addWidget(self.hint_label)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.command_input.textChanged.connect(self._on_changed)
        self.timeout_combo.currentIndexChanged.connect(self._on_changed)
        self.fallback_toggle.toggled.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def _on_changed(self, *_args: object) -> None:
        self._refresh_visuals(animate=not self._syncing)
        if not self._syncing:
            self.draft_changed.emit()

    def _refresh_visuals(self, *, animate: bool) -> None:
        is_enabled = self.toggle.isChecked()
        apply_icon_tile(self._icon, "term", self._theme, is_active=is_enabled)
        self.hint_label.setVisible(is_enabled and not self.command_input.text().strip())
        self.details.set_expanded(is_open=is_enabled, animate=animate)

    def set_reduce_motion(self, *, enabled: bool) -> None:
        self.details.set_reduce_motion(enabled=enabled)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.toggle.set_theme(theme)
        self.fallback_toggle.set_theme(theme)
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
