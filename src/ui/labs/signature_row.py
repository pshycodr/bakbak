"""Compact Signature feature card for the 2-column Labs grid."""

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from constants.settings import DEFAULT_SIGNATURE_TEXT
from ui.labs.collapsible import CollapsibleSection
from ui.labs.form_row import make_field_row
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.labs.segmented_control import SegmentedControl
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_PLACE_OPTIONS: tuple[tuple[str, str], ...] = (
    ("new_line", "New line"),
    ("same_line", "Same line"),
)


def _apply_placeholder_color(widget: QLineEdit, theme: dict[str, str]) -> None:
    palette = widget.palette()
    placeholder = QColor(theme["muted"])
    placeholder.setAlphaF(0.65)
    palette.setColor(QPalette.ColorRole.PlaceholderText, placeholder)
    widget.setPalette(palette)


class SignatureRow(QFrame):
    """Expandable Signature feature card under Text output."""

    draft_changed = Signal()
    category = "text_output"
    search_title = "Signature"
    search_desc = "Append custom text to the end of each transcript"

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

        self._icon = make_icon_tile("pen", self._theme, is_active=False)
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
        self.toggle.setAccessibleName("Enable signature")
        header.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(58, 0, 14, 14)
        inner.setSpacing(8)

        self.text_input = QLineEdit()
        self.text_input.setObjectName("LabsInput")
        self.text_input.setText(DEFAULT_SIGNATURE_TEXT)
        self.text_input.setPlaceholderText(DEFAULT_SIGNATURE_TEXT)
        self.text_input.setAccessibleName("Signature text")
        _apply_placeholder_color(self.text_input, self._theme)
        inner.addLayout(make_field_row("Text", self.text_input, label_width=64))

        self.place_control = SegmentedControl(
            _PLACE_OPTIONS,
            "new_line",
            accessible_prefix="Place signature on",
            parent=self,
        )
        # Keep button dict alias for tests and direct access.
        self._place_buttons = self.place_control.buttons
        inner.addLayout(make_field_row("Place on", self.place_control, label_width=64))

        self.hint_label = QLabel("Add text above to start appending it.")
        self.hint_label.setObjectName("MutedNote")
        self.hint_label.setWordWrap(True)
        inner.addWidget(self.hint_label)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.text_input.textChanged.connect(self._on_changed)
        self.place_control.value_changed.connect(self._on_changed)
        self._refresh_visuals(animate=False)

    def matches_query(self, query: str) -> bool:
        if not query:
            return True
        haystack = f"{self.search_title} {self.search_desc} signature footer".lower()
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
        apply_icon_tile(self._icon, "pen", self._theme, is_active=is_enabled)
        self.hint_label.setVisible(is_enabled and not self.text_input.text().strip())
        self.details.set_expanded(is_open=is_enabled, animate=animate)

    def set_reduce_motion(self, *, enabled: bool) -> None:
        self.details.set_reduce_motion(enabled=enabled)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        self.toggle.set_theme(theme)
        _apply_placeholder_color(self.text_input, theme)
        self._refresh_visuals(animate=False)

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        self._syncing = True
        try:
            labs = draft.get("labs", {})
            self.toggle.setChecked(bool(labs.get("signature_enabled", False)))
            signature_text = str(labs.get("signature_text", DEFAULT_SIGNATURE_TEXT))
            if self.text_input.text() != signature_text:
                self.text_input.setText(signature_text)
            place = str(labs.get("signature_place", "new_line"))
            self.place_control.set_value(place)
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        # Update labs in place so sibling Labs rows preserve their own keys.
        labs = draft.setdefault("labs", {})
        labs["signature_enabled"] = self.toggle.isChecked()
        labs["signature_text"] = self.text_input.text().strip()
        labs["signature_place"] = self.place_control.value()
