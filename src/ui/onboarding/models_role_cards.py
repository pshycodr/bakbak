from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from schemas.models import RegistryEntry
from ui.onboarding.constants.tokens import (
    COLOR_INK,
    COLOR_MUTED,
    COLOR_PALE,
    COLOR_WHITE,
)
from ui.onboarding.utils.fonts import body_font
from ui.onboarding.utils.formatting import format_size_mb_gb


class _RoleCard(QWidget):
    remove_clicked = Signal(str)

    def __init__(
        self, label: str, empty_hint: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._label = label
        self._empty_hint = empty_hint
        self._entry: RegistryEntry | None = None
        self.setFixedHeight(74)

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 12, 12)
        row.setSpacing(8)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(1)
        self._role_lbl = QLabel(label, self)
        self._role_lbl.setFont(body_font(11, QFont.Weight.Bold))
        self._role_lbl.setStyleSheet(f"color: {COLOR_MUTED}; background: transparent;")
        self._name_lbl = QLabel("None", self)
        self._name_lbl.setFont(body_font(14, QFont.Weight.ExtraBold))
        self._name_lbl.setStyleSheet(f"color: {COLOR_INK}; background: transparent;")
        self._meta_lbl = QLabel(empty_hint, self)
        self._meta_lbl.setFont(body_font(12, QFont.Weight.DemiBold))
        self._meta_lbl.setStyleSheet(f"color: {COLOR_MUTED}; background: transparent;")
        col.addWidget(self._role_lbl)
        col.addWidget(self._name_lbl)
        col.addWidget(self._meta_lbl)
        row.addLayout(col, 1)

        self._remove_btn = QPushButton("\u00d7", self)
        self._remove_btn.setFixedSize(22, 22)
        self._remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._remove_btn.setFont(body_font(14, QFont.Weight.Black))
        self._remove_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: {COLOR_WHITE};
                color: {COLOR_INK};
                border: 2px solid {COLOR_INK};
                border-radius: 11px;
                padding-bottom: 2px;
            }}
            QPushButton:hover {{
                background: #FFD9D9;
            }}
            """
        )
        self._remove_btn.clicked.connect(self._on_remove)
        self._remove_btn.hide()
        row.addWidget(self._remove_btn, 0, Qt.AlignmentFlag.AlignTop)

    def set_entry(self, entry: RegistryEntry | None) -> None:
        self._entry = entry
        if entry is None:
            self._name_lbl.setText("None")
            self._meta_lbl.setText(self._empty_hint)
            self._remove_btn.hide()
        else:
            self._name_lbl.setText(entry.name)
            self._meta_lbl.setText(format_size_mb_gb(entry.total_bytes))
            self._remove_btn.setAccessibleName(f"Remove {entry.name}")
            self._remove_btn.show()
        self.update()

    def _on_remove(self) -> None:
        if self._entry is not None:
            self.remove_clicked.emit(self._entry.id)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._entry is not None:
            rect = self.rect().adjusted(1, 1, -1, -5)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(COLOR_INK))
            painter.drawRoundedRect(rect.translated(0, 4), 16, 16)
            painter.setBrush(QColor(COLOR_PALE))
            painter.setPen(QPen(QColor(COLOR_INK), 2.0))
            painter.drawRoundedRect(rect, 16, 16)
        else:
            rect = self.rect().adjusted(1, 1, -1, -5)
            pen = QPen(QColor(6, 22, 42, 46), 2.0, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(QColor(COLOR_WHITE))
            painter.drawRoundedRect(rect, 16, 16)


class ModelRoleCardsRow(QWidget):
    remove_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        self.english_card = _RoleCard("English", "Select below", self)
        self.indian_card = _RoleCard("Indian languages", "Select below", self)
        self.extra_card = _RoleCard("Extra", "Optional", self)

        for card in (self.english_card, self.indian_card, self.extra_card):
            card.remove_clicked.connect(self.remove_requested.emit)
            row.addWidget(card, 1)

    def set_picks(
        self,
        english: RegistryEntry | None,
        indian: RegistryEntry | None,
        extra: RegistryEntry | None,
    ) -> None:
        self.english_card.set_entry(english)
        self.indian_card.set_entry(indian)
        self.extra_card.set_entry(extra)
