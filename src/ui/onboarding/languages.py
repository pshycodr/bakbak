from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCursor, QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from constants.settings import settings
from constants.validation import ConfigValidation, validate_config
from models.catalog import validate_models_dir
from schemas.models import RegistryEntry
from system.paths import user_models_dir
from ui.onboarding.constants.languages import (
    DEFAULT_LANGUAGE_CODES,
    LANGUAGE_OPTIONS,
    MODEL_DISPLAY_BY_SHORT_ID,
)
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_ERROR,
    COLOR_FOREST,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.utils.folder_picker import pick_folder
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.utils.formatting import (
    contract_home_path,
    format_size_mb_gb,
    missing_required_entries,
    ordered_selected_languages,
)
from ui.onboarding.widgets.chunky_button import ChunkyButton
from ui.onboarding.widgets.language_card import LanguageCard

_ALT_MODELS_DIR = Path.home() / ".local" / "share" / "bakbak" / "models"


class LanguagesPage(QWidget):
    back_requested = Signal()
    download_requested = Signal(list, str, object)
    folder_picker_closed = Signal()

    def __init__(
        self,
        registry_map: dict[str, RegistryEntry],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self._registry_map = registry_map
        self._selected: set[str] = set(DEFAULT_LANGUAGE_CODES)
        self._models_dir = str(settings.models_dir)
        self._env_locked = False
        self._cards: dict[str, LanguageCard] = {}

        title = QLabel("Which languages do you speak?", self)
        title.setFont(display_font(36, QFont.Weight.ExtraBold))
        title.setStyleSheet(f"color: {COLOR_INK};")
        title.setGeometry(40, 28, 760, 44)

        subtitle = QLabel(
            "Tap each one you use. BakBak sets up the models and settings for you.",
            self,
        )
        subtitle.setFont(body_font(16, QFont.Weight.DemiBold))
        subtitle.setStyleSheet(f"color: {COLOR_MUTED};")
        subtitle.setGeometry(40, 76, 660, 26)

        self.select_all_link = QPushButton("Select all", self)
        self.select_all_link.setCursor(Qt.CursorShape.PointingHandCursor)
        self.select_all_link.setFlat(True)
        font = body_font(14, QFont.Weight.Bold)
        font.setUnderline(True)
        self.select_all_link.setFont(font)
        self.select_all_link.setStyleSheet(
            f"color: {COLOR_FOREST}; border: none; text-align: right; background: transparent;"
        )
        self.select_all_link.setGeometry(780, 76, 140, 26)
        self.select_all_link.clicked.connect(self._toggle_select_all)

        self._build_grid()
        self._build_summary_card()
        self._build_folder_row()

        self.env_note = QLabel("Set by BAKBAK_LANGUAGES", self)
        self.env_note.setFont(body_font(13, QFont.Weight.Bold))
        self.env_note.setStyleSheet(f"color: {COLOR_MUTED};")
        self.env_note.setGeometry(40, 560, 400, 22)
        self.env_note.hide()

        self.back_button = ChunkyButton("Back", self, is_small=True)
        self.back_button.setGeometry(40, 613, 86, 38)
        self.back_button.clicked.connect(self.back_requested.emit)

        self.download_button = ChunkyButton("Download", self, is_green=True)
        self.download_button.setGeometry(710, 606, 210, 52)
        self.download_button.clicked.connect(self._on_download_clicked)

        self.refresh_from_settings()

    def _build_grid(self) -> None:
        start_x = 40
        start_y = 117
        cell_w = 211
        cell_h = 72
        gap = 12
        for index, option in enumerate(LANGUAGE_OPTIONS):
            row = index // 4
            col = index % 4
            card = LanguageCard(option, self)
            card.move(
                start_x + col * (cell_w + gap), start_y + row * (cell_h + gap) - 4
            )
            card.toggled.connect(self._toggle_language)
            self._cards[option.code] = card

    def _build_summary_card(self) -> None:
        self.summary_card = QFrame(self)
        self.summary_card.setObjectName("SummaryCard")
        self.summary_card.setGeometry(40, 377, 880, 88)
        self.summary_card.setStyleSheet(
            f"QFrame#SummaryCard {{ background: {COLOR_WHITE}; border: 2px solid rgba(6, 22, 42, 0.12); border-radius: 22px; }}"
        )
        col = QVBoxLayout(self.summary_card)
        col.setContentsMargins(22, 14, 22, 14)
        col.setSpacing(4)
        top = QHBoxLayout()
        self.summary_title = QLabel(self.summary_card)
        self.summary_title.setFont(body_font(18, QFont.Weight.Bold))
        self.summary_title.setStyleSheet(f"color: {COLOR_INK}; border: none;")
        self.summary_size = QLabel(self.summary_card)
        self.summary_size.setFont(display_font(24, QFont.Weight.ExtraBold))
        self.summary_size.setStyleSheet(f"color: {COLOR_INK}; border: none;")
        top.addWidget(self.summary_title, 1)
        top.addWidget(self.summary_size)
        col.addLayout(top)
        self.summary_models = QLabel(self.summary_card)
        self.summary_models.setFont(body_font(14, QFont.Weight.DemiBold))
        self.summary_models.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        col.addWidget(self.summary_models)

    def _build_folder_row(self) -> None:
        label = QLabel("Download location", self)
        label.setFont(body_font(16, QFont.Weight.ExtraBold))
        label.setStyleSheet(f"color: {COLOR_INK};")
        label.setGeometry(40, 488, 150, 30)

        self.folder_button = QPushButton(self)
        self.folder_button.setFont(body_font(16, QFont.Weight.DemiBold))
        self.folder_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_button.setGeometry(191, 481, 729, 45)
        self.folder_button.setStyleSheet(
            f"""
            QPushButton {{
                background: {COLOR_WHITE};
                color: {COLOR_INK};
                border: 2.5px solid {COLOR_INK};
                border-radius: 12px;
                padding: 4px 16px;
                text-align: left;
            }}
            QPushButton:hover {{
                background: #F2F9F3;
            }}
            """
        )
        self.folder_button.clicked.connect(self._open_folder_menu)

        self.folder_chevron = QLabel("\u25be", self.folder_button)
        self.folder_chevron.setFont(body_font(16, QFont.Weight.ExtraBold))
        self.folder_chevron.setStyleSheet(
            f"color: {COLOR_INK}; background: transparent; border: none;"
        )
        self.folder_chevron.setGeometry(690, 0, 28, 45)
        self.folder_chevron.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.folder_chevron.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )

        self.folder_error = QLabel(self)
        self.folder_error.setFont(body_font(13, QFont.Weight.Bold))
        self.folder_error.setStyleSheet(f"color: {COLOR_ERROR};")
        self.folder_error.setGeometry(191, 530, 729, 24)
        self.folder_error.hide()

    def refresh_from_settings(self) -> None:
        env_var = settings.env_override("enabled_languages")
        self._env_locked = env_var is not None
        saved = list(settings.enabled_languages)
        self._selected = set(saved) if saved else set(DEFAULT_LANGUAGE_CODES)
        self._models_dir = str(settings.models_dir)
        self._update_folder_button_label()
        self._refresh_ui()

    def _update_folder_button_label(self) -> None:
        default_dir = str(user_models_dir())
        label = contract_home_path(self._models_dir)
        if Path(self._models_dir).expanduser() == Path(default_dir).expanduser():
            label = f"{label} (default)"
        self.folder_button.setText(label)

    def _open_folder_menu(self) -> None:
        menu = QMenu(None)
        menu.setFont(body_font(15, QFont.Weight.DemiBold))
        menu.setStyleSheet(
            f"""
            QMenu {{
                background: {COLOR_WHITE};
                color: {COLOR_INK};
                border: 2px solid {COLOR_INK};
                border-radius: 12px;
                padding: 6px;
            }}
            QMenu::item {{
                padding: 8px 14px;
                border-radius: 8px;
            }}
            QMenu::item:selected {{
                background: #D7FCD9;
                color: {COLOR_INK};
            }}
            """
        )
        default_dir = str(user_models_dir())
        alt_dir = str(_ALT_MODELS_DIR)
        default_action = menu.addAction(f"{contract_home_path(default_dir)} (default)")
        alt_action = (
            menu.addAction(contract_home_path(alt_dir))
            if Path(alt_dir) != Path(default_dir)
            else None
        )
        menu.addSeparator()
        choose_action = menu.addAction("Choose another folder\u2026")

        picked = menu.exec(QCursor.pos())
        if picked is None:
            return
        if picked == default_action:
            self._models_dir = default_dir
        elif alt_action is not None and picked == alt_action:
            self._models_dir = alt_dir
        elif picked == choose_action:
            try:
                chosen = pick_folder("Choose model folder", self._models_dir, self)
            finally:
                self.folder_picker_closed.emit()
            if chosen:
                self._models_dir = chosen
        self._update_folder_button_label()
        self._refresh_ui()

    def _toggle_language(self, code: str) -> None:
        if self._env_locked:
            return
        if code in self._selected:
            self._selected.discard(code)
        else:
            self._selected.add(code)
        self._refresh_ui()

    def _toggle_select_all(self) -> None:
        if self._env_locked:
            return
        if len(self._selected) == len(LANGUAGE_OPTIONS):
            self._selected.clear()
        else:
            self._selected = {opt.code for opt in LANGUAGE_OPTIONS}
        self._refresh_ui()

    def _validation_for_selection(self, langs: list[str]) -> ConfigValidation:
        whisper_enabled = "en" in langs
        hima_enabled = any(code != "en" for code in langs)
        english_engine = "whisper" if whisper_enabled else "hima"
        return validate_config(
            whisper_enabled=whisper_enabled,
            hima_enabled=hima_enabled,
            english_engine=english_engine,
            cleaner_enabled=settings.cleaner_enabled,
            formatter_enabled=settings.formatter_enabled,
        )

    def _refresh_ui(self) -> None:
        langs = ordered_selected_languages(self._selected)
        for code, card in self._cards.items():
            card.set_selected(is_selected=(code in self._selected))
            card.setEnabled(not self._env_locked)
        self.env_note.setVisible(self._env_locked)
        self.select_all_link.setEnabled(not self._env_locked)
        all_on = len(langs) == len(LANGUAGE_OPTIONS)
        self.select_all_link.setText("Clear all" if all_on else "Select all")

        if not langs:
            self.summary_title.setText("Pick at least one language to continue.")
            self.summary_title.setStyleSheet(f"color: {COLOR_ERROR}; border: none;")
            self.summary_size.setText("")
            self.summary_models.setText("")
            self.folder_error.hide()
            self.download_button.setText("Download")
            self.download_button.setEnabled(False)
            return

        val = self._validation_for_selection(langs)
        engines = []
        if "hima" in val.required_models:
            engines.append("Hima ASR")
        if "whisper" in val.required_models:
            engines.append("Whisper")
        self.summary_title.setText(f"BakBak will install {' + '.join(engines)}")
        self.summary_title.setStyleSheet(f"color: {COLOR_INK}; border: none;")

        models_dir = Path(self._models_dir).expanduser()
        missing = missing_required_entries(
            models_dir, val.required_models, self._registry_map
        )
        missing_bytes = sum(entry.total_bytes for entry in missing)
        self.summary_size.setText(
            format_size_mb_gb(missing_bytes) if missing_bytes else "Ready"
        )
        model_names = [
            MODEL_DISPLAY_BY_SHORT_ID[mid].title
            if mid in MODEL_DISPLAY_BY_SHORT_ID
            else self._registry_map[mid].name
            for mid in val.required_models
            if mid in self._registry_map
        ]
        self.summary_models.setText(" \u00b7 ".join(model_names))

        is_ok, err_msg, _free = validate_models_dir(self._models_dir, missing_bytes)
        if not is_ok:
            self.folder_error.setText(err_msg)
            self.folder_error.show()
            self.download_button.setEnabled(False)
        else:
            self.folder_error.hide()
            self.download_button.setEnabled(True)
        btn_label = "Choose models" if langs else "Continue"
        self.download_button.setText(btn_label)

    def _on_download_clicked(self) -> None:
        langs = ordered_selected_languages(self._selected)
        if not langs:
            return
        val = self._validation_for_selection(langs)
        self.download_requested.emit(langs, self._models_dir, val)
