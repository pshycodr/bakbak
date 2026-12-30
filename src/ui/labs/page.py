from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from ui.labs.confirm_cancel_row import ConfirmCancelRow
from ui.labs.custom_processor_row import CustomProcessorRow
from ui.labs.signature_row import SignatureRow
from ui.labs.transliteration_row import TransliterationRow
from ui.widgets import SettingCard


class LabsPage(QWidget):
    """Experimental Labs tab matching bakbak-labs.html with smooth reveals."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Labs")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Experimental features. Turn on only what you need.")
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        section = QLabel("TEXT OUTPUT")
        section.setObjectName("SectionHeader")
        root.addWidget(section)

        self.card = SettingCard()
        card_layout = self.card.layout()
        if card_layout is not None:
            card_layout.setContentsMargins(0, 0, 0, 0)
            card_layout.setSpacing(0)

        self.transliteration_row = TransliterationRow(self)
        divider_top = QFrame()
        divider_top.setObjectName("CardDivider")
        divider_top.setFrameShape(QFrame.Shape.HLine)
        self.signature_row = SignatureRow(self)
        divider_bottom = QFrame()
        divider_bottom.setObjectName("CardDivider")
        divider_bottom.setFrameShape(QFrame.Shape.HLine)
        self.custom_processor_row = CustomProcessorRow(self)

        if card_layout is not None:
            card_layout.addWidget(self.transliteration_row)
            card_layout.addWidget(divider_top)
            card_layout.addWidget(self.signature_row)
            card_layout.addWidget(divider_bottom)
            card_layout.addWidget(self.custom_processor_row)
        root.addWidget(self.card)

        recording_section = QLabel("RECORDING")
        recording_section.setObjectName("SectionHeader")
        root.addWidget(recording_section)

        self.recording_card = SettingCard()
        recording_layout = self.recording_card.layout()
        if recording_layout is not None:
            recording_layout.setContentsMargins(0, 0, 0, 0)
            recording_layout.setSpacing(0)
        self.confirm_cancel_row = ConfirmCancelRow(self)
        if recording_layout is not None:
            recording_layout.addWidget(self.confirm_cancel_row)
        root.addWidget(self.recording_card)
        root.addStretch(1)

        self.transliteration_row.draft_changed.connect(self.draft_changed.emit)
        self.signature_row.draft_changed.connect(self.draft_changed.emit)
        self.custom_processor_row.draft_changed.connect(self.draft_changed.emit)
        self.confirm_cancel_row.draft_changed.connect(self.draft_changed.emit)

    def set_theme(self, theme: dict[str, str]) -> None:
        self.transliteration_row.set_theme(theme)
        self.signature_row.set_theme(theme)
        self.custom_processor_row.set_theme(theme)
        self.confirm_cancel_row.set_theme(theme)

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        reduce_motion = bool(draft.get("ui", {}).get("reduce_motion", False))
        self.transliteration_row.set_reduce_motion(enabled=reduce_motion)
        self.signature_row.set_reduce_motion(enabled=reduce_motion)
        self.custom_processor_row.set_reduce_motion(enabled=reduce_motion)
        self.confirm_cancel_row.set_reduce_motion(enabled=reduce_motion)
        self.transliteration_row.sync_from_draft(draft)
        self.signature_row.sync_from_draft(draft)
        self.custom_processor_row.sync_from_draft(draft)
        self.confirm_cancel_row.sync_from_draft(draft)

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        self.transliteration_row.write_to_draft(draft)
        self.signature_row.write_to_draft(draft)
        self.custom_processor_row.write_to_draft(draft)
        self.confirm_cancel_row.write_to_draft(draft)
