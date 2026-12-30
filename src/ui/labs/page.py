"""Experimental Labs tab with search, category chips, and 2-column cards."""

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.labs.confirm_cancel_row import ConfirmCancelRow
from ui.labs.custom_processor_row import CustomProcessorRow
from ui.labs.keep_models_row import KeepModelsRow
from ui.labs.segmented_control import SegmentedControl
from ui.labs.signature_row import SignatureRow
from ui.labs.transliteration_row import TransliterationRow
from ui.theme import get_theme

LabsCard = (
    TransliterationRow
    | SignatureRow
    | CustomProcessorRow
    | ConfirmCancelRow
    | KeepModelsRow
)

_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("all", "All"),
    ("text_output", "Text output"),
    ("recording", "Recording"),
    ("models", "Models"),
)


def _apply_search_placeholder_color(widget: QLineEdit, theme: dict[str, str]) -> None:
    palette = widget.palette()
    placeholder = QColor(theme["muted"])
    placeholder.setAlphaF(0.65)
    palette.setColor(QPalette.ColorRole.PlaceholderText, placeholder)
    widget.setPalette(palette)


class LabsPage(QWidget):
    """Experimental Labs tab featuring live search, filters, and 2-column cards."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme: dict[str, str] = get_theme()
        self._active_category = "all"
        self._section_open: dict[str, bool] = {
            "text_output": True,
            "recording": True,
            "models": True,
        }

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 28)
        root.setSpacing(0)

        self.transliteration_row = TransliterationRow(self)
        self.signature_row = SignatureRow(self)
        self.custom_processor_row = CustomProcessorRow(self)
        self.confirm_cancel_row = ConfirmCancelRow(self)
        self.keep_models_row = KeepModelsRow(self)

        self._all_cards = (
            self.transliteration_row,
            self.signature_row,
            self.custom_processor_row,
            self.confirm_cancel_row,
            self.keep_models_row,
        )
        self._sections: dict[str, tuple[str, list[LabsCard]]] = {
            "text_output": (
                "Text output",
                [
                    self.transliteration_row,
                    self.signature_row,
                    self.custom_processor_row,
                ],
            ),
            "recording": ("Recording", [self.confirm_cancel_row]),
            "models": ("Models", [self.keep_models_row]),
        }

        # Top toolbar: title + live search + Discover / Turned on switcher.
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(12)

        title = QLabel("Labs")
        title.setObjectName("PageTitle")
        top_bar.addWidget(title)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("LabsSearch")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setPlaceholderText(f"Search {len(self._all_cards)} labs")
        self.search_input.setAccessibleName("Search labs")
        self.search_input.setMinimumWidth(180)
        self.search_input.setMaximumWidth(280)
        _apply_search_placeholder_color(self.search_input, self._theme)
        top_bar.addWidget(self.search_input, 1)

        top_bar.addStretch(1)

        self.mode_switch = SegmentedControl(
            (("discover", "Discover"), ("on", "Turned on · 0")),
            "discover",
            accessible_prefix="Show labs",
            parent=self,
        )
        top_bar.addWidget(self.mode_switch)
        root.addLayout(top_bar)

        root.addSpacing(12)

        # Category filter chip bar.
        chip_row = QHBoxLayout()
        chip_row.setContentsMargins(0, 0, 0, 0)
        chip_row.setSpacing(8)
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)
        self._chips: dict[str, QPushButton] = {}
        for key, label in _CATEGORIES:
            count = (
                len(self._all_cards) if key == "all" else len(self._sections[key][1])
            )
            chip = QPushButton(f"{label}  {count}")
            chip.setObjectName("LabsChip")
            chip.setCheckable(True)
            chip.setAccessibleName(f"Filter by {label.lower()}")
            chip.clicked.connect(lambda _checked, k=key: self._on_category_selected(k))
            self._chip_group.addButton(chip)
            self._chips[key] = chip
            chip_row.addWidget(chip)
        self._chips["all"].setChecked(True)
        chip_row.addStretch(1)
        root.addLayout(chip_row)

        root.addSpacing(18)

        # Collapsible sections containing independent 2-column card stacks
        # so expanding one card never leaves a vertical void beneath its neighbor.
        self._section_widgets: dict[str, QWidget] = {}
        self._section_headers: dict[str, QPushButton] = {}
        self._section_columns: dict[str, tuple[QVBoxLayout, QVBoxLayout]] = {}
        self._section_bodies: dict[str, QWidget] = {}

        for key, (label, _cards) in self._sections.items():
            wrapper = QWidget(self)
            wrapper_layout = QVBoxLayout(wrapper)
            wrapper_layout.setContentsMargins(0, 0, 0, 18)
            wrapper_layout.setSpacing(10)

            header_btn = QPushButton()
            header_btn.setObjectName("LabsSectionToggle")
            header_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            header_btn.clicked.connect(lambda _checked, k=key: self._toggle_section(k))
            wrapper_layout.addWidget(header_btn, 0, Qt.AlignmentFlag.AlignLeft)

            body = QWidget(wrapper)
            cols_layout = QHBoxLayout(body)
            cols_layout.setContentsMargins(0, 0, 0, 0)
            cols_layout.setSpacing(12)
            left_col = QVBoxLayout()
            left_col.setContentsMargins(0, 0, 0, 0)
            left_col.setSpacing(12)
            right_col = QVBoxLayout()
            right_col.setContentsMargins(0, 0, 0, 0)
            right_col.setSpacing(12)
            cols_layout.addLayout(left_col, 1)
            cols_layout.addLayout(right_col, 1)
            wrapper_layout.addWidget(body)

            self._section_widgets[key] = wrapper
            self._section_headers[key] = header_btn
            self._section_bodies[key] = body
            self._section_columns[key] = (left_col, right_col)
            root.addWidget(wrapper)

        self.empty_label = QLabel("No matching labs found.")
        self.empty_label.setObjectName("LabsEmptyState")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setVisible(False)
        root.addWidget(self.empty_label)

        root.addStretch(1)

        for card in self._all_cards:
            card.draft_changed.connect(self._on_card_changed)
        self.search_input.textChanged.connect(self._refresh_view)
        self.mode_switch.value_changed.connect(self._refresh_view)

        self._refresh_view()

    def _on_card_changed(self) -> None:
        self._refresh_view()
        self.draft_changed.emit()

    def _on_category_selected(self, key: str) -> None:
        if self._active_category == key:
            return
        self._active_category = key
        self._refresh_view()

    def _toggle_section(self, key: str) -> None:
        self._section_open[key] = not self._section_open[key]
        self._refresh_view()

    def _update_turned_on_count(self) -> None:
        count = sum(1 for card in self._all_cards if card.toggle.isChecked())
        self.mode_switch.buttons["on"].setText(f"Turned on · {count}")

    def _refresh_view(self, *_args: object) -> None:
        self._update_turned_on_count()
        query = self.search_input.text().strip().lower()
        only_on = self.mode_switch.value() == "on"
        total_visible = 0

        for key, (label, cards) in self._sections.items():
            wrapper = self._section_widgets[key]
            left_col, right_col = self._section_columns[key]
            body = self._section_bodies[key]
            header_btn = self._section_headers[key]

            for col in (left_col, right_col):
                while col.count():
                    item = col.takeAt(0)
                    if item is not None:
                        widget = item.widget()
                        if widget is not None:
                            widget.setParent(body)
                        del item

            if self._active_category not in ("all", key):
                wrapper.setVisible(False)
                continue

            visible_cards = [
                card
                for card in cards
                if (not only_on or card.toggle.isChecked())
                and card.matches_query(query)
            ]
            for card in cards:
                card.setVisible(card in visible_cards)

            if not visible_cards:
                wrapper.setVisible(False)
                continue

            total_visible += len(visible_cards)
            wrapper.setVisible(True)
            is_open = self._section_open[key]
            chevron = "▾" if is_open else "▸"
            header_btn.setText(f"{label}  {len(visible_cards)}  {chevron}")
            body.setVisible(is_open)

            for index, card in enumerate(visible_cards):
                target_col = left_col if index % 2 == 0 else right_col
                target_col.addWidget(card)
            left_col.addStretch(1)
            right_col.addStretch(1)

        if only_on and total_visible == 0 and not query:
            self.empty_label.setText(
                "No labs turned on yet. Switch to Discover to browse features."
            )
        else:
            self.empty_label.setText("No matching labs found.")
        self.empty_label.setVisible(total_visible == 0)

    def set_theme(self, theme: dict[str, str]) -> None:
        self._theme = theme
        _apply_search_placeholder_color(self.search_input, theme)
        for card in self._all_cards:
            card.set_theme(theme)

    def refresh_pipeline_context(self, draft: dict[str, Any]) -> None:
        self.keep_models_row.refresh_pipeline_context(draft)

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        reduce_motion = bool(draft.get("ui", {}).get("reduce_motion", False))
        for card in self._all_cards:
            card.set_reduce_motion(enabled=reduce_motion)
            card.sync_from_draft(draft)
        self._refresh_view()

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        for card in self._all_cards:
            card.write_to_draft(draft)
