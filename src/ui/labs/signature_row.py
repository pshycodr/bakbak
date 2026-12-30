"""Expandable Signature row inside the Labs Text output card."""

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from constants.settings import DEFAULT_SIGNATURE_TEXT
from ui.labs.collapsible import CollapsibleSection
from ui.labs.icon_tile import apply_icon_tile, make_icon_tile
from ui.theme import get_theme
from ui.widgets import ToggleSwitch

_PLACE_OPTIONS: tuple[tuple[str, str], ...] = (
    ("new_line", "New line"),
    ("same_line", "Same line"),
)


class SignatureRow(QWidget):
    """Expandable Signature row matching bakbak-labs.html under Text output."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._theme: dict[str, str] = get_theme()
        self._place = "new_line"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(16, 12, 16, 12)
        header.setSpacing(14)

        self._icon = make_icon_tile("pen", self._theme, is_active=False)
        header.addWidget(self._icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        title = QLabel("Signature")
        title.setObjectName("SettingTitle")
        desc = QLabel("Add a line at the end of your text")
        desc.setObjectName("SettingHelper")
        text_col.addWidget(title)
        text_col.addWidget(desc)
        header.addLayout(text_col, 1)

        self.toggle = ToggleSwitch()
        self.toggle.setAccessibleName("Enable Signature")
        header.addWidget(self.toggle)
        layout.addLayout(header)

        self.details = CollapsibleSection(self)
        inner = QVBoxLayout(self.details.content_widget())
        inner.setContentsMargins(64, 2, 16, 16)
        inner.setSpacing(10)

        text_line = QHBoxLayout()
        text_line.setSpacing(12)
        text_label = QLabel("Signature text")
        text_label.setObjectName("SettingHelper")
        self.text_input = QLineEdit()
        self.text_input.setText(DEFAULT_SIGNATURE_TEXT)
        self.text_input.setPlaceholderText(DEFAULT_SIGNATURE_TEXT)
        self.text_input.setAccessibleName("Signature text")
        self.text_input.setMinimumWidth(280)
        text_line.addWidget(text_label, 1)
        text_line.addWidget(self.text_input)
        inner.addLayout(text_line)

        place_line = QHBoxLayout()
        place_line.setSpacing(12)
        place_label = QLabel("Place on")
        place_label.setObjectName("SettingHelper")
        place_line.addWidget(place_label, 1)

        self._place_group = QButtonGroup(self)
        self._place_group.setExclusive(True)
        self._place_buttons: dict[str, QPushButton] = {}
        seg_row = QHBoxLayout()
        seg_row.setContentsMargins(0, 0, 0, 0)
        seg_row.setSpacing(6)
        for value, label in _PLACE_OPTIONS:
            button = QPushButton(label)
            button.setObjectName("SegmentButton")
            button.setCheckable(True)
            button.setAccessibleName(f"Place signature on {label.lower()}")
            button.clicked.connect(lambda _checked, v=value: self._on_place_selected(v))
            self._place_group.addButton(button)
            self._place_buttons[value] = button
            seg_row.addWidget(button)
        place_line.addLayout(seg_row)
        inner.addLayout(place_line)

        self.hint_label = QLabel(
            "Enter signature text. Until then nothing is added to your transcript."
        )
        self.hint_label.setObjectName("MutedNote")
        self.hint_label.setWordWrap(True)
        inner.addWidget(self.hint_label)

        layout.addWidget(self.details)

        self.toggle.toggled.connect(self._on_changed)
        self.text_input.textChanged.connect(self._on_changed)
        self._place_buttons[self._place].setChecked(True)
        self._refresh_visuals(animate=False)

    def _on_place_selected(self, value: str) -> None:
        if self._place == value:
            return
        self._place = value
        if not self._syncing:
            self.draft_changed.emit()

    def _on_changed(self, *_args: object) -> None:
        self._refresh_visuals(animate=not self._syncing)
        if not self._syncing:
            self.draft_changed.emit()

    def _refresh_visuals(self, *, animate: bool) -> None:
        is_enabled = self.toggle.isChecked()
        apply_icon_tile(self._icon, "pen", self._theme, is_active=is_enabled)
        self.hint_label.setVisible(is_enabled and not self.text_input.text().strip())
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
            self.toggle.setChecked(bool(labs.get("signature_enabled", False)))
            signature_text = str(labs.get("signature_text", DEFAULT_SIGNATURE_TEXT))
            if self.text_input.text() != signature_text:
                self.text_input.setText(signature_text)
            place = str(labs.get("signature_place", "new_line"))
            self._place = place if place in self._place_buttons else "new_line"
            self._place_buttons[self._place].setChecked(True)
            self._refresh_visuals(animate=False)
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        # Update labs in place so sibling Labs rows preserve their own keys.
        labs = draft.setdefault("labs", {})
        labs["signature_enabled"] = self.toggle.isChecked()
        labs["signature_text"] = self.text_input.text().strip()
        labs["signature_place"] = self._place
