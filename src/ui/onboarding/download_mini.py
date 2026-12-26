from PySide6.QtCore import Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.onboarding.constants.tokens import (
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.types.models import ProgressSnapshot, RowSnapshot
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.widgets.chunky_button import ChunkyButton
from ui.onboarding.widgets.model_rows import MiniModelCol
from ui.onboarding.widgets.overall_bar import PillProgressBar


class MiniProgressPanel(QWidget):
    show_details_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cols: dict[str, MiniModelCol] = {}
        self.setObjectName("MiniCard")
        self.setStyleSheet(
            f"QWidget#MiniCard {{ background: {COLOR_WHITE}; border: 2px solid {COLOR_INK}; border-radius: 22px; }}"
        )

        col = QVBoxLayout(self)
        col.setContentsMargins(16, 12, 16, 12)
        col.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(14)
        self.pct_label = QLabel("0%", self)
        self.pct_label.setFont(display_font(30, QFont.Weight.ExtraBold))
        self.pct_label.setStyleSheet(f"color: {COLOR_INK}; border: none;")
        self.eta_label = QLabel("Starting...", self)
        self.eta_label.setFont(body_font(14, QFont.Weight.Bold))
        self.eta_label.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        self.details_btn = ChunkyButton("Show details", self, is_small=True)
        self.details_btn.clicked.connect(self.show_details_clicked.emit)
        top.addWidget(self.pct_label)
        top.addWidget(self.eta_label, 1)
        top.addWidget(self.details_btn)
        col.addLayout(top)

        self.overall_bar = PillProgressBar(height=12, parent=self)
        col.addWidget(self.overall_bar)

        self.cols_row = QHBoxLayout()
        self.cols_row.setSpacing(12)
        col.addLayout(self.cols_row)

    def set_rows(self, rows: list[RowSnapshot]) -> None:
        self._cols.clear()
        while self.cols_row.count():
            item = self.cols_row.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        for row in rows:
            col_widget = MiniModelCol(row, self)
            self.cols_row.addWidget(col_widget, 1)
            self._cols[row.registry_id] = col_widget

    def update_row(self, row: RowSnapshot) -> None:
        widget = self._cols.get(row.registry_id)
        if widget is not None:
            widget.apply_snapshot(row)

    def update_overall(self, snap: ProgressSnapshot) -> None:
        self.pct_label.setText(f"{snap.percent}%")
        self.eta_label.setText(snap.eta_text)
        self.overall_bar.set_value(snap.percent / 100.0, is_stalled=snap.is_stalled)
