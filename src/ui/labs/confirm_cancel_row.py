"""Compact Confirm long cancels feature card for the 2-column Labs grid."""

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ui.labs.collapsible import CollapsibleSection
from ui.labs.form_row import make_field_row
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.labs.segmented_control import SegmentedControl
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


class ConfirmCancelRow(QFrame):
    """Expandable Confirm long cancels feature card under Recording."""

    draft_changed = Signal()
    category = "recording"
    search_title = "Confirm long cancels"
    search_desc = "Confirm before discarding recordings past a time limit"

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

        self._icon = make_icon_tile("shield", self._theme, is_active=False)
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
        self.toggle.setAccessibleName("Enable Confirm long cancels")
        header.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(58, 0, 14, 14)
        inner.setSpacing(8)

        self.threshold_combo = QComboBox()
        self.threshold_combo.setObjectName("LabsSelect")
        self.threshold_combo.setAccessibleName("Confirm cancel threshold")
        self.threshold_combo.setMinimumWidth(124)
        for seconds, label in _THRESHOLD_OPTIONS:
            self.threshold_combo.addItem(label, seconds)
        inner.addLayout(make_field_row("After", self.threshold_combo, label_width=76))

        self.ask_control = SegmentedControl(
            _ASK_OPTIONS,
            "pill",
            accessible_prefix="Confirm cancel via",
            parent=self,
        )
        # Keep button dict alias for tests and direct access.
        self._ask_buttons = self.ask_control.buttons
        inner.addLayout(make_field_row("Confirm via", self.ask_control, label_width=76))

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.threshold_combo.currentIndexChanged.connect(self._on_changed)
        self.ask_control.value_changed.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def matches_query(self, query: str) -> bool:
        if not query:
            return True
        haystack = (
            f"{self.search_title} {self.search_desc} discard esc cancel pill dialog"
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
            self.ask_control.set_value(ask)
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        # Update labs in place so sibling Labs rows preserve their own keys.
        labs = draft.setdefault("labs", {})
        labs["confirm_cancel_enabled"] = self.toggle.isChecked()
        labs["confirm_cancel_seconds"] = int(self.threshold_combo.currentData() or 30)
        labs["confirm_cancel_ask"] = self.ask_control.value()
