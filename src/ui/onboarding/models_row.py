from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from schemas.models import RegistryEntry
from ui.onboarding.constants.tokens import (
    COLOR_ERROR,
    COLOR_GREEN,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.utils.fonts import body_font
from ui.onboarding.utils.formatting import format_size_mb_gb
from ui.onboarding.utils.model_helpers import format_ram_label, language_summary


class _SelectCircle(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checked = False
        self.setFixedSize(24, 24)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_checked(self, *, is_checked: bool) -> None:
        self._checked = is_checked
        self.update()

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink = QColor(COLOR_INK)
        rect = self.rect().adjusted(2, 2, -2, -2)
        painter.setBrush(QColor(COLOR_GREEN if self._checked else COLOR_WHITE))
        painter.setPen(QPen(ink, 2.5))
        painter.drawEllipse(rect)
        if self._checked:
            pen = QPen(ink, 2.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            cx = rect.center().x()
            cy = rect.center().y()
            painter.drawLine(cx - 4, cy, cx - 1, cy + 3)
            painter.drawLine(cx - 1, cy + 3, cx + 5, cy - 3)


class ModelSelectRow(QWidget):
    toggled = Signal(str)
    details_requested = Signal(str)

    def __init__(
        self,
        entry: RegistryEntry,
        *,
        is_selected: bool,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.entry = entry
        self._is_selected = is_selected
        self._is_unavailable = entry.status == "unavailable"
        self.setFixedHeight(60)
        self.setObjectName("ModelRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(
            Qt.CursorShape.ForbiddenCursor
            if self._is_unavailable
            else Qt.CursorShape.PointingHandCursor
        )

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 0, 14, 0)
        row.setSpacing(8)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(8)
        name_lbl = QLabel(entry.name, self)
        name_lbl.setFont(body_font(14, QFont.Weight.ExtraBold))
        name_lbl.setStyleSheet(f"color: {COLOR_INK}; background: transparent;")
        title_row.addWidget(name_lbl)
        if self._is_unavailable:
            gpu_pill = QLabel("Needs GPU", self)
            gpu_pill.setFont(body_font(10, QFont.Weight.Bold))
            gpu_pill.setStyleSheet(
                "background: #FFD9D9; color: #A02024; border: 1.5px solid #C62F34; "
                "border-radius: 9px; padding: 1px 7px;"
            )
            title_row.addWidget(gpu_pill)
        title_row.addStretch(1)
        text_col.addLayout(title_row)

        sub_lbl = QLabel(f"{language_summary(entry)} \u00b7 {entry.vendor}", self)
        sub_lbl.setFont(body_font(12, QFont.Weight.DemiBold))
        sub_lbl.setStyleSheet(f"color: {COLOR_MUTED}; background: transparent;")
        text_col.addWidget(sub_lbl)
        row.addLayout(text_col, 1)

        disk_text = (
            "\u2014" if self._is_unavailable else format_size_mb_gb(entry.total_bytes)
        )
        disk_lbl = QLabel(disk_text, self)
        disk_lbl.setFixedWidth(82)
        disk_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        disk_lbl.setFont(body_font(13, QFont.Weight.Bold))
        disk_lbl.setStyleSheet(f"color: {COLOR_INK}; background: transparent;")
        row.addWidget(disk_lbl)

        ram_lbl = QLabel(format_ram_label(entry), self)
        ram_lbl.setFixedWidth(82)
        ram_lbl.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        ram_lbl.setFont(body_font(13, QFont.Weight.DemiBold))
        ram_lbl.setStyleSheet(f"color: {COLOR_MUTED}; background: transparent;")
        row.addWidget(ram_lbl)

        pick_wrap = QWidget(self)
        pick_wrap.setFixedWidth(46)
        pick_wrap.setStyleSheet("background: transparent;")
        pick_lay = QHBoxLayout(pick_wrap)
        pick_lay.setContentsMargins(0, 0, 0, 0)
        pick_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._check = _SelectCircle(pick_wrap)
        pick_lay.addWidget(self._check)
        row.addWidget(pick_wrap)

        self.arrow_btn = QPushButton("\u203a", self)
        self.arrow_btn.setFixedSize(30, 30)
        self.arrow_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.arrow_btn.setAccessibleName(f"View details for {entry.name}")
        self.arrow_btn.setFont(body_font(18, QFont.Weight.ExtraBold))
        self.arrow_btn.setStyleSheet(
            f"""
            QPushButton {{
                background: {COLOR_WHITE};
                color: {COLOR_INK};
                border: 2px solid rgba(6, 22, 42, 0.14);
                border-radius: 10px;
                padding-bottom: 2px;
            }}
            QPushButton:hover {{
                border-color: {COLOR_INK};
                background: #8AF857;
            }}
            """
        )
        self.arrow_btn.clicked.connect(
            lambda: self.details_requested.emit(self.entry.id)
        )
        row.addWidget(self.arrow_btn)

        self.set_selected(is_selected=is_selected)

    def set_selected(self, *, is_selected: bool) -> None:
        self._is_selected = is_selected
        self._check.set_checked(is_checked=is_selected)
        if self._is_unavailable:
            bg = "#FAF9F4"
            hover = "#FAF9F4"
        elif is_selected:
            bg = "#EBFEEC"
            hover = "#D7FCD9"
        else:
            bg = COLOR_WHITE
            hover = "#F7FBF4"
        self.setStyleSheet(
            f"""
            QWidget#ModelRow {{
                background: {bg};
                border-bottom: 1.5px solid rgba(6, 22, 42, 0.06);
            }}
            QWidget#ModelRow:hover {{
                background: {hover};
            }}
            """
        )

    def mousePressEvent(self, event) -> None:
        if not self._is_unavailable and event.button() == Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if (
            not self._is_unavailable
            and event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.toggled.emit(self.entry.id)
            event.accept()
            return
        super().mouseReleaseEvent(event)


def unavailable_color() -> str:
    return COLOR_ERROR
