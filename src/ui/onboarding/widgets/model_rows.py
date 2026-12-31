from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.onboarding.constants.tokens import (
    COLOR_ERROR,
    COLOR_GREEN,
    COLOR_INK,
    COLOR_LIME,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.types.models import RowSnapshot
from ui.onboarding.utils.fonts import body_font
from ui.onboarding.utils.formatting import format_size_mb_gb
from ui.onboarding.widgets.overall_bar import PillProgressBar


class _StatusBadge(QWidget):
    def __init__(self, number: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._number = number
        self._state = "queued"
        self.setFixedSize(32, 32)
        self._font = body_font(14, QFont.Weight.ExtraBold)

    def set_state(self, state: str) -> None:
        self._state = state
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(1.25, 1.25, 29.5, 29.5)
        if self._state == "installed":
            fill = COLOR_GREEN
            glyph = "✓"
            text_color = COLOR_INK
        elif self._state == "failed":
            fill = COLOR_ERROR
            glyph = "!"
            text_color = COLOR_WHITE
        elif self._state in ("downloading", "verifying"):
            fill = COLOR_LIME
            glyph = str(self._number)
            text_color = COLOR_INK
        else:
            fill = COLOR_WHITE
            glyph = str(self._number)
            text_color = COLOR_INK
        painter.setBrush(QColor(fill))
        painter.setPen(QPen(QColor(COLOR_INK), 2.0))
        painter.drawEllipse(rect)
        painter.setFont(self._font)
        painter.setPen(QColor(text_color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, glyph)


def status_text_for_row(row: RowSnapshot) -> str:
    if row.state == "installed":
        return "✓"
    if row.state == "failed":
        return "Failed"
    if row.state == "verifying":
        return "Checking"
    if row.state == "downloading":
        if row.total_bytes <= 0:
            return "0%"
        pct = min(99, int((row.done_bytes / row.total_bytes) * 100))
        return f"{pct}%"
    return "Queued"


class ModelRow(QWidget):
    def __init__(self, snapshot: RowSnapshot, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(66)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(14)

        self._badge = _StatusBadge(snapshot.index, self)
        layout.addWidget(self._badge)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)
        self._title = QLabel(snapshot.title)
        self._title.setFont(body_font(15, QFont.Weight.Bold))
        self._title.setStyleSheet(f"color: {COLOR_INK};")
        self._desc = QLabel(
            f"{snapshot.description} \u00b7 {format_size_mb_gb(snapshot.total_bytes)}"
        )
        self._desc.setFont(body_font(13, QFont.Weight.DemiBold))
        self._desc.setStyleSheet(f"color: {COLOR_MUTED};")
        text_col.addWidget(self._title)
        text_col.addWidget(self._desc)
        text_wrap = QWidget()
        text_wrap.setFixedWidth(315)
        text_wrap.setLayout(text_col)
        layout.addWidget(text_wrap)

        self._bar = PillProgressBar(height=8, parent=self)
        self._bar.set_track_style(has_border=False)
        layout.addWidget(self._bar, 1)

        self._status = QLabel("Queued")
        self._status.setFixedWidth(68)
        self._status.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._status.setFont(body_font(14, QFont.Weight.ExtraBold))
        self._status.setStyleSheet(f"color: {COLOR_INK};")
        layout.addWidget(self._status)

        self.apply_snapshot(snapshot)

    def apply_snapshot(self, row: RowSnapshot) -> None:
        self._badge.set_state(row.state)
        self._status.setText(status_text_for_row(row))
        frac = (
            1.0
            if row.state == "installed"
            else (row.done_bytes / max(row.total_bytes, 1))
        )
        self._bar.set_value(frac, is_stalled=False)
        color = COLOR_ERROR if row.state == "failed" else COLOR_INK
        self._status.setStyleSheet(f"color: {color};")
        self._status.setToolTip(row.error if row.state == "failed" else "")


class MiniModelCol(QWidget):
    def __init__(self, snapshot: RowSnapshot, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(4)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(6)
        self._name = QLabel(snapshot.title)
        self._name.setFont(body_font(13, QFont.Weight.Bold))
        self._name.setStyleSheet(f"color: {COLOR_INK};")
        self._status = QLabel("Queued")
        self._status.setFont(body_font(13, QFont.Weight.Bold))
        self._status.setStyleSheet(f"color: {COLOR_MUTED};")
        top.addWidget(self._name, 1)
        top.addWidget(self._status)
        col.addLayout(top)
        self._bar = PillProgressBar(height=4, parent=self)
        self._bar.set_track_style(has_border=False)
        col.addWidget(self._bar)
        self.apply_snapshot(snapshot)

    def apply_snapshot(self, row: RowSnapshot) -> None:
        self._status.setText(status_text_for_row(row))
        frac = (
            1.0
            if row.state == "installed"
            else (row.done_bytes / max(row.total_bytes, 1))
        )
        self._bar.set_value(frac, is_stalled=False)
