from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRect,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from schemas.models import RegistryEntry
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_CREAM,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.utils.formatting import format_size_mb_gb
from ui.onboarding.utils.model_helpers import (
    format_params_label,
    format_ram_label,
    language_name,
)
from ui.onboarding.widgets.chunky_button import ChunkyButton

DRAWER_WIDTH = 410


class _DimScrim(QWidget):
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setGeometry(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
        self.hide()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(6, 22, 42, 72))


def _stat_card(label: str, parent: QWidget) -> tuple[QFrame, QLabel]:
    card = QFrame(parent)
    card.setStyleSheet(
        f"QFrame {{ background: {COLOR_WHITE}; border: 2px solid rgba(6, 22, 42, 0.10); border-radius: 14px; }}"
    )
    lay = QVBoxLayout(card)
    lay.setContentsMargins(12, 10, 12, 10)
    lay.setSpacing(2)
    lbl = QLabel(label, card)
    lbl.setFont(body_font(11, QFont.Weight.Bold))
    lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
    val = QLabel("\u2014", card)
    val.setFont(display_font(18, QFont.Weight.ExtraBold))
    val.setStyleSheet(f"color: {COLOR_INK}; border: none;")
    lay.addWidget(lbl)
    lay.addWidget(val)
    return card, val


class ModelDetailsDrawer(QWidget):
    toggle_requested = Signal(str)
    closed = Signal()

    def __init__(
        self,
        parent: QWidget,
        *,
        reduce_motion: bool = False,
    ) -> None:
        super().__init__(parent)
        self._reduce_motion = reduce_motion
        self._entry: RegistryEntry | None = None
        self._is_open = False
        self.setGeometry(CANVAS_WIDTH, 0, DRAWER_WIDTH, CANVAS_HEIGHT)
        self.setObjectName("OnboardingDrawer")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QWidget#OnboardingDrawer {{ background: {COLOR_CREAM}; border-left: 2.5px solid {COLOR_INK}; }}"
        )
        self.hide()

        self.scrim = _DimScrim(parent)
        self.scrim.clicked.connect(self.close_drawer)

        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame(self)
        header.setStyleSheet(
            f"QFrame {{ background: {COLOR_WHITE}; border-bottom: 2px solid rgba(6, 22, 42, 0.10); }}"
        )
        hdr_lay = QHBoxLayout(header)
        hdr_lay.setContentsMargins(22, 18, 18, 14)
        hdr_lay.setSpacing(10)
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self._vendor_lbl = QLabel(header)
        self._vendor_lbl.setFont(body_font(12, QFont.Weight.Bold))
        self._vendor_lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        self._name_lbl = QLabel(header)
        self._name_lbl.setFont(display_font(22, QFont.Weight.ExtraBold))
        self._name_lbl.setStyleSheet(f"color: {COLOR_INK}; border: none;")
        self._name_lbl.setWordWrap(True)
        title_col.addWidget(self._vendor_lbl)
        title_col.addWidget(self._name_lbl)
        hdr_lay.addLayout(title_col, 1)

        close_btn = QPushButton("\u00d7", header)
        close_btn.setFixedSize(30, 30)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setAccessibleName("Close details")
        close_btn.setFont(body_font(18, QFont.Weight.ExtraBold))
        close_btn.setStyleSheet(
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
        close_btn.clicked.connect(self.close_drawer)
        hdr_lay.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignTop)
        root.addWidget(header)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(
            f"QScrollArea {{ background: {COLOR_CREAM}; border: none; }}"
        )
        body = QWidget()
        body.setStyleSheet(f"background: {COLOR_CREAM};")
        self._body_lay = QVBoxLayout(body)
        self._body_lay.setContentsMargins(22, 16, 22, 16)
        self._body_lay.setSpacing(12)

        self._desc_lbl = QLabel(body)
        self._desc_lbl.setFont(body_font(14, QFont.Weight.DemiBold))
        self._desc_lbl.setStyleSheet(f"color: {COLOR_INK};")
        self._desc_lbl.setWordWrap(True)
        self._body_lay.addWidget(self._desc_lbl)

        grid = QGridLayout()
        grid.setSpacing(10)
        c1, self._disk_val = _stat_card("Disk size", body)
        c2, self._ram_val = _stat_card("Memory", body)
        c3, self._params_val = _stat_card("Parameters", body)
        c4, self._format_val = _stat_card("Format", body)
        self._params_val.setFont(body_font(15, QFont.Weight.ExtraBold))
        self._format_val.setFont(body_font(15, QFont.Weight.ExtraBold))
        grid.addWidget(c1, 0, 0)
        grid.addWidget(c2, 0, 1)
        grid.addWidget(c3, 1, 0)
        grid.addWidget(c4, 1, 1)
        self._body_lay.addLayout(grid)

        rt_card, self._runtime_val = _stat_card("Runs on", body)
        self._runtime_val.setFont(body_font(14, QFont.Weight.Bold))
        self._hw_lbl = QLabel(rt_card)
        self._hw_lbl.setFont(body_font(12, QFont.Weight.DemiBold))
        self._hw_lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        rt_lay = rt_card.layout()
        if rt_lay is not None:
            rt_lay.addWidget(self._hw_lbl)
        self._body_lay.addWidget(rt_card)

        self._langs_lbl = QLabel("Languages", body)
        self._langs_lbl.setFont(body_font(11, QFont.Weight.Bold))
        self._langs_lbl.setStyleSheet(f"color: {COLOR_MUTED};")
        self._body_lay.addWidget(self._langs_lbl)
        self._langs_val = QLabel(body)
        self._langs_val.setFont(body_font(13, QFont.Weight.DemiBold))
        self._langs_val.setStyleSheet(
            f"color: {COLOR_INK}; background: {COLOR_WHITE}; border: 2px solid rgba(6, 22, 42, 0.10); border-radius: 14px; padding: 10px 12px;"
        )
        self._langs_val.setWordWrap(True)
        self._body_lay.addWidget(self._langs_val)

        lic_card, self._repo_val = _stat_card("Source and license", body)
        self._repo_val.setFont(body_font(12, QFont.Weight.Bold))
        self._repo_val.setWordWrap(True)
        self._lic_lbl = QLabel(lic_card)
        self._lic_lbl.setFont(body_font(12, QFont.Weight.DemiBold))
        self._lic_lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        self._lic_lbl.setWordWrap(True)
        lic_lay = lic_card.layout()
        if lic_lay is not None:
            lic_lay.addWidget(self._lic_lbl)
        self._body_lay.addWidget(lic_card)

        self._notes_card, self._notes_val = _stat_card("Notes", body)
        self._notes_val.setFont(body_font(12, QFont.Weight.DemiBold))
        self._notes_val.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        self._notes_val.setWordWrap(True)
        self._body_lay.addWidget(self._notes_card)
        self._body_lay.addStretch(1)

        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        footer = QFrame(self)
        footer.setStyleSheet(
            f"QFrame {{ background: {COLOR_WHITE}; border-top: 2px solid rgba(6, 22, 42, 0.10); }}"
        )
        ft_lay = QHBoxLayout(footer)
        ft_lay.setContentsMargins(22, 14, 22, 16)
        self._action_btn = ChunkyButton("Select model", footer, is_green=True)
        self._action_btn.clicked.connect(self._on_action_clicked)
        ft_lay.addWidget(self._action_btn)
        root.addWidget(footer)

        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(260)
        curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
        curve.addCubicBezierSegment(
            QPointF(0.32, 0.72), QPointF(0.0, 1.0), QPointF(1.0, 1.0)
        )
        self._anim.setEasingCurve(curve)
        self._anim.finished.connect(self._on_anim_finished)

    def set_reduce_motion(self, *, reduce_motion: bool) -> None:
        self._reduce_motion = reduce_motion

    def is_open(self) -> bool:
        return self._is_open

    def open_for(self, entry: RegistryEntry, *, is_selected: bool) -> None:
        self.update_entry(entry, is_selected=is_selected)
        self._is_open = True
        self.scrim.show()
        self.scrim.raise_()
        self.show()
        self.raise_()
        target = QRect(CANVAS_WIDTH - DRAWER_WIDTH, 0, DRAWER_WIDTH, CANVAS_HEIGHT)
        self._anim.stop()
        if self._reduce_motion:
            self.setGeometry(target)
            return
        self._anim.setStartValue(QRect(CANVAS_WIDTH, 0, DRAWER_WIDTH, CANVAS_HEIGHT))
        self._anim.setEndValue(target)
        self._anim.start()

    def update_entry(self, entry: RegistryEntry, *, is_selected: bool) -> None:
        self._entry = entry
        is_unavail = entry.status == "unavailable"
        self._vendor_lbl.setText(entry.vendor)
        self._name_lbl.setText(entry.name)
        self._desc_lbl.setText(entry.description)
        self._disk_val.setText(
            "\u2014" if is_unavail else format_size_mb_gb(entry.total_bytes)
        )
        self._ram_val.setText(format_ram_label(entry))
        self._params_val.setText(format_params_label(entry.params_m))
        self._format_val.setText(entry.format_label or entry.precision or "\u2014")
        self._runtime_val.setText(entry.runtime_label or entry.backend)
        self._hw_lbl.setText(
            entry.unavailable_reason or "Requires a dedicated GPU"
            if entry.gpu_required
            else "Runs locally on CPU"
        )
        if entry.languages:
            shown = [language_name(code) for code in entry.languages[:18]]
            extra = len(entry.languages) - 18
            text = ", ".join(shown) + (f" +{extra} more" if extra > 0 else "")
        else:
            text = "Language-agnostic"
        self._langs_val.setText(text)
        self._repo_val.setText(entry.source.repo)
        if entry.commercial_use is True:
            comm = "Commercial use allowed"
        elif entry.commercial_use is False:
            comm = "Non-commercial only"
        else:
            comm = "Commercial use unknown"
        self._lic_lbl.setText(f"{entry.license} \u00b7 {comm}")
        self._notes_card.setVisible(bool(entry.notes))
        self._notes_val.setText(entry.notes)
        self._action_btn.setEnabled(not is_unavail)
        if is_unavail:
            self._action_btn.setText("Requires a GPU")
        elif is_selected:
            self._action_btn.setText("Remove model")
        else:
            self._action_btn.setText("Select model")

    def close_drawer(self) -> None:
        if not self._is_open:
            return
        self._is_open = False
        self.scrim.hide()
        target = QRect(CANVAS_WIDTH, 0, DRAWER_WIDTH, CANVAS_HEIGHT)
        self._anim.stop()
        if self._reduce_motion:
            self.setGeometry(target)
            self.hide()
            self.closed.emit()
            return
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(target)
        self._anim.start()

    def _on_anim_finished(self) -> None:
        if not self._is_open:
            self.hide()
            self.closed.emit()

    def _on_action_clicked(self) -> None:
        if self._entry is not None and self._entry.status != "unavailable":
            self.toggle_requested.emit(self._entry.id)
