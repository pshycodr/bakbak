from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from ui.onboarding.constants.languages import LANGUAGE_OPTIONS
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_INK,
    COLOR_MUTED,
    PILL_CYCLE_MS,
)
from ui.onboarding.utils.fonts import body_font, display_font, script_font
from ui.onboarding.widgets.chunky_button import ChunkyButton
from ui.onboarding.widgets.mascot import MascotWidget
from ui.onboarding.widgets.pill_ring import PillRing
from ui.onboarding.widgets.rotating_word import RotatingWord


class WelcomePage(QWidget):
    next_requested = Signal()
    exit_requested = Signal()

    def __init__(
        self,
        *,
        reduce_motion: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self._reduce_motion = reduce_motion
        self._active_index = 0

        self.pill_ring = PillRing(self)
        self.pill_ring.pill_clicked.connect(self._on_pill_clicked)

        self.mascot = MascotWidget(
            160, self, is_happy=True, reduce_motion=reduce_motion
        )
        self.mascot.move(400 - 16, 128)

        self._headline_row = QWidget(self)
        self._headline_row.setGeometry(140, 314, 680, 84)
        self._headline_row.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row = QHBoxLayout(self._headline_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        row.addStretch(1)

        self.title = QLabel("Welcome to", self._headline_row)
        self.title.setFont(display_font(36, QFont.Weight.ExtraBold))
        self.title.setStyleSheet(f"color: {COLOR_INK};")
        self.title.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.title.setFixedHeight(84)
        row.addWidget(self.title, 0, Qt.AlignmentFlag.AlignVCenter)

        first = LANGUAGE_OPTIONS[0]
        self.rotating_word = RotatingWord(
            first.word, first.font_key, self._headline_row
        )
        self.rotating_word.prewarm(
            [(opt.word, opt.font_key) for opt in LANGUAGE_OPTIONS]
        )
        self._resize_word_slot(first.word, first.font_key)
        row.addWidget(self.rotating_word, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch(1)

        self.subtitle = QLabel("You talk. It types. All on your computer.", self)
        self.subtitle.setFont(body_font(16, QFont.Weight.DemiBold))
        self.subtitle.setStyleSheet(f"color: {COLOR_MUTED};")
        self.subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle.setGeometry(200, 412, 560, 28)

        self.start_button = ChunkyButton("Say hello back", self, is_green=True)
        self.start_button.setGeometry(399, 456, 163, 52)
        self.start_button.clicked.connect(self.next_requested.emit)

        self.back_to_settings_button = ChunkyButton(
            "Back to Settings", self, is_small=True
        )
        self.back_to_settings_button.setGeometry(405, 524, 150, 40)
        self.back_to_settings_button.clicked.connect(self.exit_requested.emit)
        self.back_to_settings_button.hide()

        self._cycle_timer = QTimer(self)
        self._cycle_timer.setInterval(PILL_CYCLE_MS)
        self._cycle_timer.timeout.connect(self._advance_language)

        self.pill_ring.set_active_index(0, instant=True)

    def _resize_word_slot(self, word: str, font_key: str) -> None:
        font = script_font(
            font_key, 56, QFont.Weight.ExtraBold, letter_spacing_em=-0.03
        )
        width = max(120, min(270, QFontMetrics(font).horizontalAdvance(word) + 18))
        self.rotating_word.setFixedWidth(width)

    def set_reduce_motion(self, *, reduce_motion: bool) -> None:
        self._reduce_motion = reduce_motion
        self.mascot.set_reduce_motion(reduce_motion=reduce_motion)

    def set_rerun_mode(self, *, is_rerun: bool) -> None:
        self.back_to_settings_button.setVisible(is_rerun)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._cycle_timer.start()

    def hideEvent(self, event) -> None:
        self._cycle_timer.stop()
        super().hideEvent(event)

    def _on_pill_clicked(self, index: int) -> None:
        self._select_language(index)
        self._cycle_timer.start()

    def _advance_language(self) -> None:
        next_index = (self._active_index + 1) % len(LANGUAGE_OPTIONS)
        self._select_language(next_index)

    def _select_language(self, index: int) -> None:
        if index == self._active_index:
            return
        self._active_index = index
        option = LANGUAGE_OPTIONS[index]
        self._resize_word_slot(option.word, option.font_key)
        self.pill_ring.set_active_index(index, instant=self._reduce_motion)
        self.rotating_word.transition_to(
            option.word, option.font_key, reduce_motion=self._reduce_motion
        )
