from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_CREAM,
    COLOR_FOREST,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_PALE,
    COLOR_WHITE,
)
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.utils.formatting import format_size_mb_gb
from ui.onboarding.utils.model_helpers import format_language_list
from ui.onboarding.widgets.chunky_button import ChunkyButton


class _ModalCard(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(2, 2, -2, -11)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(COLOR_INK))
        painter.drawRoundedRect(rect.translated(0, 9), 24, 24)
        painter.setBrush(QColor(COLOR_WHITE))
        painter.setPen(QPen(QColor(COLOR_INK), 2.5))
        painter.drawRoundedRect(rect, 24, 24)


class _ModalBackdrop(QWidget):
    dismissed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setGeometry(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
        self.hide()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.dismissed.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(6, 22, 42, 72))


class HimaRequiredModal(_ModalBackdrop):
    add_hima_clicked = Signal()
    continue_without_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.card = _ModalCard(self)
        self.card.setGeometry(160, 190, 640, 300)

        col = QVBoxLayout(self.card)
        col.setContentsMargins(28, 26, 28, 30)
        col.setSpacing(10)

        self._title = QLabel("Hima ASR is needed for Indian languages", self.card)
        self._title.setFont(display_font(25, QFont.Weight.ExtraBold))
        self._title.setStyleSheet(f"color: {COLOR_INK};")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setWordWrap(True)
        col.addWidget(self._title)

        self._body = QLabel(self.card)
        self._body.setFont(body_font(14, QFont.Weight.DemiBold))
        self._body.setStyleSheet(f"color: {COLOR_MUTED};")
        self._body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._body.setWordWrap(True)
        col.addWidget(self._body)

        self._pills_row = QHBoxLayout()
        self._pills_row.setSpacing(6)
        self._pills_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addLayout(self._pills_row)
        col.addStretch(1)

        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        buttons.addStretch(1)
        self.skip_btn = ChunkyButton("Continue without", self.card)
        self.skip_btn.clicked.connect(self.continue_without_clicked.emit)
        self.add_btn = ChunkyButton("Add Hima ASR", self.card, is_green=True)
        self.add_btn.clicked.connect(self.add_hima_clicked.emit)
        buttons.addWidget(self.skip_btn)
        buttons.addWidget(self.add_btn)
        buttons.addStretch(1)
        col.addLayout(buttons)

    def show_for_languages(self, names: list[str]) -> None:
        list_text = format_language_list(names)
        pronoun = "it" if len(names) == 1 else "them"
        verb = "needs" if len(names) == 1 else "need"
        btn_label = (
            f"Continue without {list_text}"
            if len(names) <= 2
            else "Continue without Indian languages"
        )
        self._title.setText(f"Hima ASR is needed for {list_text}")
        self._body.setText(
            f"{list_text} {verb} Hima ASR (575 MB) to transcribe speech. "
            f"Add it to keep {pronoun}, or continue without {pronoun}."
        )
        while self._pills_row.count():
            item = self._pills_row.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        for name in names:
            pill = QLabel(name, self.card)
            pill.setFont(body_font(11, QFont.Weight.Bold))
            pill.setStyleSheet(
                f"background: #F2EEDF; color: {COLOR_INK}; border: 1.5px solid rgba(6, 22, 42, 0.14); "
                f"border-radius: 10px; padding: 3px 9px;"
            )
            self._pills_row.addWidget(pill)
        self.skip_btn.setText(btn_label)
        self.skip_btn.setMinimumWidth(self.skip_btn.sizeHint().width())
        self.add_btn.setMinimumWidth(self.add_btn.sizeHint().width())
        buttons_w = (
            self.skip_btn.sizeHint().width() + self.add_btn.sizeHint().width() + 12
        )
        card_w = min(CANVAS_WIDTH - 64, max(640, buttons_w + 72))
        card_h = 300
        self.card.setGeometry(
            (CANVAS_WIDTH - card_w) // 2,
            (CANVAS_HEIGHT - card_h) // 2,
            card_w,
            card_h,
        )
        self.show()
        self.raise_()


class _ArrowCircle(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(38, 38)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(COLOR_PALE))
        painter.setPen(QPen(QColor(COLOR_INK), 2.0))
        painter.drawEllipse(self.rect().adjusted(2, 2, -2, -2))
        painter.setFont(body_font(18, QFont.Weight.Black))
        painter.setPen(QColor(COLOR_INK))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "\u2192")


class FormatterChoiceModal(_ModalBackdrop):
    skip_clicked = Signal()
    add_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.card = _ModalCard(self)
        self.card.setGeometry(155, 162, 650, 356)

        col = QVBoxLayout(self.card)
        col.setContentsMargins(30, 26, 30, 30)
        col.setSpacing(10)

        title = QLabel("Clean up English text?", self.card)
        title.setFont(display_font(28, QFont.Weight.ExtraBold))
        title.setStyleSheet(f"color: {COLOR_INK};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(title)

        desc = QLabel(
            "Adds S1-Mini (462 MB) to fix punctuation, capitalization, and filler words after you speak.",
            self.card,
        )
        desc.setFont(body_font(14, QFont.Weight.DemiBold))
        desc.setStyleSheet(f"color: {COLOR_MUTED};")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        col.addWidget(desc)
        col.addSpacing(4)

        compare = QHBoxLayout()
        compare.setSpacing(12)

        raw_box = QWidget(self.card)
        raw_box.setObjectName("RawBox")
        raw_box.setStyleSheet(
            f"QWidget#RawBox {{ background: {COLOR_CREAM}; border: 2px solid rgba(6, 22, 42, 0.12); border-radius: 16px; }}"
        )
        raw_lay = QVBoxLayout(raw_box)
        raw_lay.setContentsMargins(16, 13, 16, 14)
        raw_lay.setSpacing(6)
        raw_lbl = QLabel("Without formatter", raw_box)
        raw_lbl.setFont(body_font(11, QFont.Weight.Bold))
        raw_lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        raw_txt = QLabel(
            'hey <span style="text-decoration:line-through;color:#B44D50;">uh</span> '
            "can we move the meeting to tuesday at three pm and send the slides",
            raw_box,
        )
        raw_txt.setTextFormat(Qt.TextFormat.RichText)
        raw_txt.setFont(body_font(14, QFont.Weight.DemiBold))
        raw_txt.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        raw_txt.setWordWrap(True)
        raw_lay.addWidget(raw_lbl)
        raw_lay.addWidget(raw_txt)
        raw_lay.addStretch(1)

        clean_box = QWidget(self.card)
        clean_box.setObjectName("CleanBox")
        clean_box.setStyleSheet(
            f"QWidget#CleanBox {{ background: #EBFEEC; border: 2px solid {COLOR_INK}; border-radius: 16px; }}"
        )
        clean_lay = QVBoxLayout(clean_box)
        clean_lay.setContentsMargins(16, 13, 16, 14)
        clean_lay.setSpacing(6)
        clean_lbl = QLabel("With formatter", clean_box)
        clean_lbl.setFont(body_font(11, QFont.Weight.Bold))
        clean_lbl.setStyleSheet(f"color: {COLOR_FOREST}; border: none;")
        clean_txt = QLabel(
            '<span style="background:#8AF857;">Hey,</span> can we move the meeting to '
            '<span style="background:#8AF857;">Tuesday</span> at '
            '<span style="background:#8AF857;">3:00 PM</span> and send the slides'
            '<span style="background:#8AF857;">?</span>',
            clean_box,
        )
        clean_txt.setTextFormat(Qt.TextFormat.RichText)
        clean_txt.setFont(body_font(14, QFont.Weight.Bold))
        clean_txt.setStyleSheet(f"color: {COLOR_INK}; border: none;")
        clean_txt.setWordWrap(True)
        clean_lay.addWidget(clean_lbl)
        clean_lay.addWidget(clean_txt)
        clean_lay.addStretch(1)

        compare.addWidget(raw_box, 1)
        compare.addWidget(_ArrowCircle(self.card), 0, Qt.AlignmentFlag.AlignCenter)
        compare.addWidget(clean_box, 1)
        col.addLayout(compare)
        col.addStretch(1)

        buttons = QHBoxLayout()
        buttons.setSpacing(14)
        buttons.addStretch(1)
        self.skip_btn = ChunkyButton("Skip formatter", self.card)
        self.skip_btn.clicked.connect(self.skip_clicked.emit)
        self.add_btn = ChunkyButton("Add formatter (462 MB)", self.card, is_green=True)
        self.add_btn.clicked.connect(self.add_clicked.emit)
        buttons.addWidget(self.skip_btn)
        buttons.addWidget(self.add_btn)
        buttons.addStretch(1)
        col.addLayout(buttons)


class CancelDownloadModal(_ModalBackdrop):
    keep_clicked = Signal()
    confirm_clicked = Signal()
    skip_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.card = _ModalCard(self)
        self.card.setGeometry(140, 210, 680, 256)

        col = QVBoxLayout(self.card)
        col.setContentsMargins(28, 26, 28, 30)
        col.setSpacing(10)

        title = QLabel("Cancel download?", self.card)
        title.setFont(display_font(26, QFont.Weight.ExtraBold))
        title.setStyleSheet(f"color: {COLOR_INK};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(title)

        self._body = QLabel(self.card)
        self._body.setFont(body_font(14, QFont.Weight.DemiBold))
        self._body.setStyleSheet(f"color: {COLOR_MUTED};")
        self._body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._body.setWordWrap(True)
        col.addWidget(self._body)
        col.addStretch(1)

        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        buttons.addStretch(1)
        self.keep_btn = ChunkyButton("Keep downloading", self.card, is_small=True)
        self.keep_btn.clicked.connect(self.keep_clicked.emit)
        self.confirm_btn = ChunkyButton(
            "Back to models", self.card, is_danger=True, is_small=True
        )
        self.confirm_btn.clicked.connect(self.confirm_clicked.emit)
        self.skip_btn = ChunkyButton(
            "Continue without downloading",
            self.card,
            is_green=True,
            is_small=True,
        )
        self.skip_btn.clicked.connect(self.skip_clicked.emit)
        buttons.addWidget(self.keep_btn)
        buttons.addWidget(self.confirm_btn)
        buttons.addWidget(self.skip_btn)
        buttons.addStretch(1)
        col.addLayout(buttons)

    def show_for_bytes(self, done_bytes: int) -> None:
        if done_bytes >= 1024 * 1024:
            text = (
                f"{format_size_mb_gb(done_bytes)} downloaded so far will be removed. "
                "Go back to model selection, or continue to Settings and download later."
            )
        else:
            text = (
                "Stop downloading and go back to model selection, "
                "or continue to Settings without downloading now."
            )
        self._body.setText(text)
        self.show()
        self.raise_()
