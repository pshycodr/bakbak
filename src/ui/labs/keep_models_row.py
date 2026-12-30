"""Compact Keep models loaded feature card for the Labs Performance section."""

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from constants.settings import DEFAULT_KEEP_MODEL_SLOTS
from core.keep_models import active_pipeline_slots, slot_model_label
from ui.labs.collapsible import CollapsibleSection
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_SLOT_ITEMS: tuple[tuple[str, str], ...] = (
    ("cleaner", "Speech cleaner"),
    ("detector", "Language detector"),
    ("english", "English model"),
    ("indian", "Indian model"),
    ("formatter", "Text formatter"),
)


class KeepModelsRow(QFrame):
    """Expandable Keep models loaded card with per-pipeline-slot checkboxes."""

    draft_changed = Signal()
    category = "models"
    search_title = "Keep models loaded"
    search_desc = "Keep selected pipeline models in RAM after each run"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LabsFeatureCard")
        self.setProperty("active", False)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()
        self._active_slots: dict[str, bool] = {slot: True for slot, _ in _SLOT_ITEMS}
        self._checkboxes: dict[str, QCheckBox] = {}
        self._model_labels: dict[str, QLabel] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(14, 14, 14, 14)
        header.setSpacing(12)

        self._icon = make_icon_tile("bolt", self._theme, is_active=False)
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
        self.toggle.setAccessibleName("Enable Keep models loaded")
        header.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(58, 0, 14, 14)
        inner.setSpacing(8)

        actions_row = QHBoxLayout()
        actions_row.setContentsMargins(0, 0, 0, 2)
        actions_row.setSpacing(6)
        self.count_label = QLabel("0 of 5 selected")
        self.count_label.setObjectName("MutedNote")
        actions_row.addWidget(self.count_label)
        actions_row.addStretch(1)

        self.select_all_btn = QPushButton("Select all")
        self.select_all_btn.setObjectName("LabsLinkButton")
        self.select_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.select_all_btn.setAccessibleName("Select all active pipeline models")
        self.select_all_btn.clicked.connect(self._on_select_all)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("LabsLinkButton")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setAccessibleName("Clear selected pipeline models")
        self.clear_btn.clicked.connect(self._on_clear_all)

        actions_row.addWidget(self.select_all_btn)
        actions_row.addWidget(self.clear_btn)
        inner.addLayout(actions_row)

        for slot, label in _SLOT_ITEMS:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)

            checkbox = QCheckBox(label)
            checkbox.setObjectName("LabsCheckbox")
            checkbox.setAccessibleName(f"Keep {label.lower()} loaded in memory")
            checkbox.toggled.connect(self._on_changed)

            model_label = QLabel()
            model_label.setObjectName("MutedNote")
            model_label.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

            row.addWidget(checkbox)
            row.addStretch(1)
            row.addWidget(model_label)
            inner.addLayout(row)

            self._checkboxes[slot] = checkbox
            self._model_labels[slot] = model_label

        self.note_label = QLabel(
            "Selected models stay loaded after the next run. Uses more RAM."
        )
        self.note_label.setObjectName("MutedNote")
        self.note_label.setWordWrap(True)
        inner.addWidget(self.note_label)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def matches_query(self, query: str) -> bool:
        if not query:
            return True
        haystack = (
            f"{self.search_title} {self.search_desc} "
            "ram memory warm preload pin faster unload"
        ).lower()
        return query in haystack

    def _on_select_all(self) -> None:
        self._syncing = True
        try:
            for slot, checkbox in self._checkboxes.items():
                if self._active_slots.get(slot, False):
                    checkbox.setChecked(True)
        finally:
            self._syncing = False
        self._refresh_visuals(animate=False)
        self.draft_changed.emit()

    def _on_clear_all(self) -> None:
        self._syncing = True
        try:
            for checkbox in self._checkboxes.values():
                checkbox.setChecked(False)
        finally:
            self._syncing = False
        self._refresh_visuals(animate=False)
        self.draft_changed.emit()

    def _on_changed(self, *_args: object) -> None:
        self._refresh_visuals(animate=not self._syncing)
        if not self._syncing:
            self.draft_changed.emit()

    def _update_count_label(self) -> None:
        active_total = sum(1 for v in self._active_slots.values() if v)
        selected = sum(
            1
            for slot, cb in self._checkboxes.items()
            if self._active_slots.get(slot, False) and cb.isChecked()
        )
        self.count_label.setText(f"{selected} of {active_total} active selected")

    def _refresh_visuals(self, *, animate: bool) -> None:
        is_enabled = self.toggle.isChecked()
        self.setProperty("active", is_enabled)
        self.style().unpolish(self)
        self.style().polish(self)
        apply_icon_tile(self._icon, "bolt", self._theme, is_active=is_enabled)
        self._update_count_label()
        self.details.set_expanded(is_open=is_enabled, animate=animate)

    def refresh_pipeline_context(self, draft: dict[str, Any]) -> None:
        """Sync checkbox enabled/checked states and model labels from live draft."""
        self._syncing = True
        try:
            self._active_slots = active_pipeline_slots(draft)
            for slot, checkbox in self._checkboxes.items():
                is_active = self._active_slots.get(slot, False)
                checkbox.setEnabled(is_active)
                if not is_active:
                    checkbox.setChecked(False)
                    self._model_labels[slot].setText("Off in Pipeline")
                else:
                    self._model_labels[slot].setText(slot_model_label(slot, draft))
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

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
            self.toggle.setChecked(bool(labs.get("keep_models_enabled", False)))
            raw_slots = labs.get("keep_models_slots")
            selected = (
                set(raw_slots)
                if isinstance(raw_slots, (list, tuple))
                else set(DEFAULT_KEEP_MODEL_SLOTS)
            )
            self._active_slots = active_pipeline_slots(draft)
            for slot, checkbox in self._checkboxes.items():
                is_active = self._active_slots.get(slot, False)
                checkbox.setEnabled(is_active)
                checkbox.setChecked(is_active and slot in selected)
                self._model_labels[slot].setText(
                    slot_model_label(slot, draft) if is_active else "Off in Pipeline"
                )
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        # Update labs in place so sibling Labs rows preserve their own keys.
        labs = draft.setdefault("labs", {})
        labs["keep_models_enabled"] = self.toggle.isChecked()
        labs["keep_models_slots"] = [
            slot
            for slot, checkbox in self._checkboxes.items()
            if self._active_slots.get(slot, False) and checkbox.isChecked()
        ]
