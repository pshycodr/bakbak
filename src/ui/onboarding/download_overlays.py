from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.widgets.chunky_button import ChunkyButton
from ui.onboarding.widgets.mascot import MascotWidget


class _ShadowCard(QWidget):
    def __init__(self, shadow_px: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shadow_px = shadow_px

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(2, 2, -2, -self._shadow_px - 2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(COLOR_INK))
        painter.drawRoundedRect(rect.translated(0, self._shadow_px), 22, 22)
        painter.setBrush(QColor(COLOR_WHITE))
        painter.setPen(QPen(QColor(COLOR_INK), 2.5))
        painter.drawRoundedRect(rect, 22, 22)


class PopupOverlay(QWidget):
    just_show_clicked = Signal()
    play_clicked = Signal()

    def __init__(
        self, *, reduce_motion: bool = False, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)

        self.card = _ShadowCard(9, self)
        self.card.setGeometry(245, 168, 470, 344)

        col = QVBoxLayout(self.card)
        col.setContentsMargins(28, 22, 28, 30)
        col.setSpacing(8)

        self.mascot = MascotWidget(
            120, self.card, is_happy=True, reduce_motion=reduce_motion
        )
        col.addWidget(self.mascot, 0, Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Wanna play a game?", self.card)
        title.setFont(display_font(30, QFont.Weight.ExtraBold))
        title.setStyleSheet(f"color: {COLOR_INK};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(title)

        desc = QLabel(
            "This takes a few minutes. Your download will continue.", self.card
        )
        desc.setFont(body_font(15, QFont.Weight.DemiBold))
        desc.setStyleSheet(f"color: {COLOR_MUTED};")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        col.addWidget(desc)
        col.addSpacing(8)

        buttons = QHBoxLayout()
        buttons.setSpacing(14)
        buttons.addStretch(1)
        self.just_show_btn = ChunkyButton("Just show progress", self.card)
        self.just_show_btn.clicked.connect(self.just_show_clicked.emit)
        self.play_btn = ChunkyButton("Play game", self.card, is_green=True)
        self.play_btn.clicked.connect(self.play_clicked.emit)
        buttons.addWidget(self.just_show_btn)
        buttons.addWidget(self.play_btn)
        buttons.addStretch(1)
        col.addLayout(buttons)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(6, 22, 42, 72))


class ReadyCard(_ShadowCard):
    keep_playing_clicked = Signal()
    start_clicked = Signal()

    def __init__(self, hotkey_label: str, parent: QWidget | None = None) -> None:
        super().__init__(8, parent)
        self.setGeometry(230, 96, 500, 178)

        col = QVBoxLayout(self)
        col.setContentsMargins(24, 22, 24, 26)
        col.setSpacing(8)

        title = QLabel("You're ready to talk", self)
        title.setFont(display_font(30, QFont.Weight.ExtraBold))
        title.setStyleSheet(f"color: {COLOR_INK};")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(title)

        self._hint = QLabel(f"Hold {hotkey_label} and speak.", self)
        self._hint.setFont(body_font(16, QFont.Weight.DemiBold))
        self._hint.setStyleSheet(f"color: {COLOR_INK};")
        self._hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(self._hint)
        col.addSpacing(8)

        buttons = QHBoxLayout()
        buttons.setSpacing(14)
        buttons.addStretch(1)
        self.keep_btn = ChunkyButton("Keep playing", self, is_small=True)
        self.keep_btn.clicked.connect(self.keep_playing_clicked.emit)
        self.start_btn = ChunkyButton(
            "Start using BakBak", self, is_green=True, is_small=True
        )
        self.start_btn.clicked.connect(self.start_clicked.emit)
        buttons.addWidget(self.keep_btn)
        buttons.addWidget(self.start_btn)
        buttons.addStretch(1)
        col.addLayout(buttons)

    def set_hotkey_label(self, hotkey_label: str) -> None:
        self._hint.setText(f"Hold {hotkey_label} and speak.")
