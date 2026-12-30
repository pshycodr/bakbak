"""Expandable Confirm long cancels row inside the Labs Recording card."""

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.labs.collapsible import CollapsibleSection
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_THRESHOLD_OPTIONS: tuple[tuple[int, str], ...] = (
    (10, "10 seconds"),
    (30, "30 seconds"),
    (60, "60 seconds"),
    (300, "5 minutes"),
)

_ASK_OPTIONS: tuple[tuple[str, str], ...] = (
    ("pill", "Pill"),
    ("dialog", "Dialog"),
)


class ConfirmCancelRow(QWidget):
    """Expandable Confirm long cancels row matching bakbak-labs.html."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()
        self._ask = "pill"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(16, 12, 16, 12)
        header.setSpacing(14)

        self._icon = make_icon_tile("shield", self._theme, is_active=False)
        header.addWidget(self._icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        title = QLabel("Confirm long cancels")
        title.setObjectName("SettingTitle")
        desc = QLabel("Ask before discarding a long recording")
        desc.setObjectName("SettingHelper")
        text_col.addWidget(title)
        text_col.addWidget(desc)
        header.addLayout(text_col, 1)

        self.toggle = ToggleSwitch()
        self.toggle.setAccessibleName("Enable Confirm long cancels")
        header.addWidget(self.toggle)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(64, 2, 16, 16)
        inner.setSpacing(10)

        over_line = QHBoxLayout()
        over_line.setSpacing(12)
        over_label = QLabel("When longer than")
        over_label.setObjectName("SettingHelper")
        self.threshold_combo = QComboBox()
        self.threshold_combo.setAccessibleName("When longer than")
        for seconds, label in _THRESHOLD_OPTIONS:
            self.threshold_combo.addItem(label, seconds)
        over_line.addWidget(over_label, 1)
        over_line.addWidget(self.threshold_combo)
        inner.addLayout(over_line)

        ask_line = QHBoxLayout()
        ask_line.setSpacing(12)
        ask_label = QLabel("Ask in")
        ask_label.setObjectName("SettingHelper")
        ask_line.addWidget(ask_label, 1)

        self._ask_group = QButtonGroup(self)
        self._ask_group.setExclusive(True)
        self._ask_buttons: dict[str, QPushButton] = {}
        seg_row = QHBoxLayout()
        seg_row.setContentsMargins(0, 0, 0, 0)
        seg_row.setSpacing(6)
        for value, label in _ASK_OPTIONS:
            button = QPushButton(label)
            button.setObjectName("SegmentButton")
            button.setCheckable(True)
            button.setAccessibleName(f"Ask to confirm cancel in {label.lower()}")
            button.clicked.connect(lambda _checked, v=value: self._on_ask_selected(v))
            self._ask_group.addButton(button)
            self._ask_buttons[value] = button
            seg_row.addWidget(button)
        ask_line.addLayout(seg_row)
        inner.addLayout(ask_line)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.threshold_combo.currentIndexChanged.connect(self._on_changed)
        self._ask_buttons[self._ask].setChecked(True)
        self._refresh_visuals(animate=False)

    def _on_ask_selected(self, value: str) -> None:
        if self._ask == value:
            return
        self._ask = value
        if not self._syncing:
            self.draft_changed.emit()

    def _on_changed(self, *_args: object) -> None:
        self._refresh_visuals(animate=not self._syncing)
        if not self._syncing:
            self.draft_changed.emit()

    def _refresh_visuals(self, *, animate: bool) -> None:
        is_enabled = self.toggle.isChecked()
        apply_icon_tile(self._icon, "shield", self._theme, is_active=is_enabled)
        self.details.set_expanded(is_open=is_enabled, animate=animate)

    def set_reduce_motion(self, *, enabled: bool) -> None:
        self.details.set_reduce_motion(enabled=enabled)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.toggle.set_theme(theme)
        self._refresh_visuals(animate=False)

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        self._syncing = True
        try:
            labs = draft.get("labs", {})
            self.toggle.setChecked(bool(labs.get("confirm_cancel_enabled", False)))
            seconds = int(labs.get("confirm_cancel_seconds", 30))
            threshold_index = self.threshold_combo.findData(seconds)
            if threshold_index >= 0:
                self.threshold_combo.setCurrentIndex(threshold_index)
            ask = str(labs.get("confirm_cancel_ask", "pill"))
            self._ask = ask if ask in self._ask_buttons else "pill"
            self._ask_buttons[self._ask].setChecked(True)
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        # Update labs in place so sibling Labs rows preserve their own keys.
        labs = draft.setdefault("labs", {})
        labs["confirm_cancel_enabled"] = self.toggle.isChecked()
        labs["confirm_cancel_seconds"] = int(self.threshold_combo.currentData() or 30)
        labs["confirm_cancel_ask"] = self._ask
