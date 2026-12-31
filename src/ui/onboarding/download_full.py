from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ui.onboarding.constants.tokens import (
    COLOR_ERROR,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
    PANEL_FULL_HEIGHT,
    PANEL_WIDTH,
)
from ui.onboarding.types.models import ProgressSnapshot, RowSnapshot
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.utils.formatting import format_size_mb_gb, format_speed_mb_s
from ui.onboarding.widgets.chunky_button import ChunkyButton
from ui.onboarding.widgets.model_rows import ModelRow
from ui.onboarding.widgets.overall_bar import PillProgressBar


class FullProgressPanel(QWidget):
    cancel_clicked = Signal()
    back_clicked = Signal()
    play_clicked = Signal()
    retry_clicked = Signal()
    start_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setGeometry(0, 0, PANEL_WIDTH, PANEL_FULL_HEIGHT)
        self._row_widgets: dict[str, ModelRow] = {}

        full = QVBoxLayout(self)
        full.setContentsMargins(0, 0, 0, 0)
        full.setSpacing(14)

        header = QHBoxLayout()
        left_col = QVBoxLayout()
        left_col.setSpacing(2)
        self.pct_label = QLabel("0%", self)
        self.pct_label.setFont(display_font(76, QFont.Weight.ExtraBold))
        self.pct_label.setStyleSheet(f"color: {COLOR_INK};")
        self.eta_label = QLabel("Starting...", self)
        self.eta_label.setFont(body_font(16, QFont.Weight.Bold))
        self.eta_label.setStyleSheet(f"color: {COLOR_INK};")
        left_col.addWidget(self.pct_label)
        left_col.addWidget(self.eta_label)
        header.addLayout(left_col, 1)

        right_col = QVBoxLayout()
        right_col.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom
        )
        right_col.setSpacing(4)
        self.bytes_label = QLabel("0 MB of 0 MB", self)
        self.bytes_label.setFont(body_font(15, QFont.Weight.DemiBold))
        self.bytes_label.setStyleSheet(f"color: {COLOR_MUTED};")
        self.bytes_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.speed_label = QLabel("0 MB/s", self)
        self.speed_label.setFont(body_font(15, QFont.Weight.DemiBold))
        self.speed_label.setStyleSheet(f"color: {COLOR_MUTED};")
        self.speed_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        right_col.addWidget(self.bytes_label)
        right_col.addWidget(self.speed_label)
        header.addLayout(right_col)
        full.addLayout(header)

        self.overall_bar = PillProgressBar(height=18, parent=self)
        full.addWidget(self.overall_bar)

        self.rows_card = QFrame(self)
        self.rows_card.setObjectName("RowsCard")
        self.rows_card.setStyleSheet(
            f"QFrame#RowsCard {{ background: {COLOR_WHITE}; border: 2px solid rgba(6, 22, 42, 0.12); border-radius: 22px; }}"
        )
        self.rows_layout = QVBoxLayout(self.rows_card)
        self.rows_layout.setContentsMargins(0, 2, 0, 2)
        self.rows_layout.setSpacing(0)
        full.addWidget(self.rows_card)

        self.error_label = QLabel(self)
        self.error_label.setFont(body_font(14, QFont.Weight.Bold))
        self.error_label.setStyleSheet(f"color: {COLOR_ERROR};")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        full.addWidget(self.error_label)
        full.addStretch(1)

        footer = QHBoxLayout()
        self.cancel_btn = ChunkyButton("Cancel", self, is_small=True)
        self.cancel_btn.clicked.connect(self.cancel_clicked.emit)
        self.back_btn = ChunkyButton("Back", self, is_small=True)
        self.back_btn.clicked.connect(self.back_clicked.emit)
        self.back_btn.hide()
        self.savedir_label = QLabel(self)
        self.savedir_label.setFont(body_font(14, QFont.Weight.DemiBold))
        self.savedir_label.setStyleSheet(f"color: {COLOR_MUTED};")
        self.savedir_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.play_btn = ChunkyButton(
            "Play a game", self, is_small=True, has_gamepad_icon=True
        )
        self.play_btn.clicked.connect(self.play_clicked.emit)
        self.retry_btn = ChunkyButton("Retry", self, is_green=True, is_small=True)
        self.retry_btn.clicked.connect(self.retry_clicked.emit)
        self.retry_btn.hide()
        self.start_btn = ChunkyButton("Start using BakBak", self, is_green=True)
        self.start_btn.clicked.connect(self.start_clicked.emit)
        self.start_btn.hide()

        footer.addWidget(self.cancel_btn)
        footer.addWidget(self.back_btn)
        footer.addWidget(self.savedir_label, 1)
        footer.addWidget(self.play_btn)
        footer.addWidget(self.retry_btn)
        footer.addWidget(self.start_btn)
        full.addLayout(footer)

    def set_rows(self, rows: list[RowSnapshot]) -> None:
        self._row_widgets.clear()
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        for idx, row in enumerate(rows):
            if idx > 0:
                divider = QFrame(self.rows_card)
                divider.setFixedHeight(2)
                divider.setStyleSheet(
                    "background: rgba(6, 22, 42, 0.08); border: none;"
                )
                self.rows_layout.addWidget(divider)
            row_widget = ModelRow(row, self.rows_card)
            self.rows_layout.addWidget(row_widget)
            self._row_widgets[row.registry_id] = row_widget

    def update_row(self, row: RowSnapshot) -> None:
        widget = self._row_widgets.get(row.registry_id)
        if widget is not None:
            widget.apply_snapshot(row)

    def update_overall(self, snap: ProgressSnapshot) -> None:
        self.pct_label.setText(f"{snap.percent}%")
        self.eta_label.setText(snap.eta_text)
        self.bytes_label.setText(
            f"{format_size_mb_gb(snap.done_bytes)} of {format_size_mb_gb(snap.total_bytes)}"
        )
        if snap.is_finished:
            self.speed_label.hide()
        else:
            self.speed_label.show()
            self.speed_label.setText(format_speed_mb_s(snap.speed_bps))
        self.overall_bar.set_value(snap.percent / 100.0, is_stalled=snap.is_stalled)

    def set_session_mode(self, *, already_done: bool, savedir_text: str) -> None:
        self.error_label.hide()
        self.back_btn.hide()
        self.retry_btn.hide()
        self.cancel_btn.setVisible(not already_done)
        self.play_btn.setVisible(not already_done)
        self.start_btn.setVisible(already_done)
        self.savedir_label.setText(savedir_text)

    def show_finished(self) -> None:
        self.cancel_btn.hide()
        self.back_btn.hide()
        self.retry_btn.hide()
        self.play_btn.hide()
        self.start_btn.show()

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()
        self.cancel_btn.hide()
        self.play_btn.hide()
        self.back_btn.show()
        self.retry_btn.show()

    def show_network_error(self, message: str) -> None:
        if message:
            self.error_label.setText(message)
            self.error_label.show()
        self.cancel_btn.show()
        self.retry_btn.show()
