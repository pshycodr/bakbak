import sys
from typing import cast

import sounddevice as sd
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QCursor, QGuiApplication, QShowEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from constants import config
from constants.settings import settings
from models.auto_style import CONTEXTS, STRUCTURES, STYLINGS
from system import autostart
from ui.theme import build_stylesheet, get_theme, svg_icon
from ui.widgets import (
    AnimatedStackedWidget,
    SettingCard,
    SettingRow,
    ShortcutRecorder,
    ToggleSwitch,
)

_LANGUAGE_LABELS = {
    "en": "English",
    "hi": "Hindi",
    "bn": "Bengali",
    "as": "Assamese",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "pa": "Punjabi",
    "ta": "Tamil",
    "te": "Telugu",
}

_CLEAR_LABELS = {
    "clear-studio.onnx": "Studio (clear-studio.onnx)",
    "clear-natural.onnx": "Natural (clear-natural.onnx)",
}


def _list_input_devices() -> list[tuple[str, str | None]]:
    items: list[tuple[str, str | None]] = [("System default", None)]
    try:
        devices = sd.query_devices()
    except (OSError, sd.PortAudioError):
        return items

    seen: set[str] = set()
    for dev in devices:
        info = cast(dict, dev)
        if info.get("max_input_channels", 0) > 0:
            name = str(info.get("name", "")).strip()
            if name and name not in seen:
                seen.add(name)
                items.append((name, name))
    return items


def _paste_choices() -> list[tuple[str, tuple[str, ...]]]:
    if sys.platform == "darwin":
        return [("Cmd + V", ("super",))]
    return [
        ("Ctrl + V", ("ctrl",)),
        ("Ctrl + Shift + V", ("ctrl", "shift")),
    ]


class SettingsWindow(QMainWindow):
    """Multi-page settings window for BakBak."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("BakBak Settings")
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.resize(960, 680)
        self.setMinimumSize(760, 540)
        self._centered = False

        self._nav_buttons: list[tuple[str, QPushButton]] = []
        self._toggles: list[ToggleSwitch] = []
        self._lang_checks: dict[str, tuple[QCheckBox, QFrame]] = {}
        self._syncing = False
        self._quit_requested = False

        root = QWidget()
        root.setObjectName("SettingsRoot")
        self.setCentralWidget(root)

        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._sidebar = self._build_sidebar()
        self._pages = AnimatedStackedWidget()
        self._pages.addWidget(self._wrap_scroll(self._build_general_page()))
        self._pages.addWidget(self._wrap_scroll(self._build_languages_page()))
        self._pages.addWidget(self._wrap_scroll(self._build_writing_page()))
        self._pages.addWidget(self._wrap_scroll(self._build_audio_page()))
        self._pages.addWidget(self._wrap_scroll(self._build_advanced_page()))

        layout.addWidget(self._sidebar)
        layout.addWidget(self._pages, 1)

        self._select_page(0)
        self.sync_from_settings()
        self.apply_theme()

        QGuiApplication.styleHints().colorSchemeChanged.connect(
            lambda _scheme: self.apply_theme()
        )

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._centered:
            self._centered = True
            screen = (
                QGuiApplication.screenAt(QCursor.pos())
                or QGuiApplication.primaryScreen()
            )
            geo = screen.availableGeometry()
            self.move(
                geo.center().x() - self.width() // 2,
                geo.center().y() - self.height() // 2,
            )

    def allow_close(self) -> None:
        self._quit_requested = True

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._quit_requested:
            super().closeEvent(event)
            return
        event.ignore()
        self.hide()

    def apply_theme(self, dark: bool | None = None) -> None:
        mode = "system" if dark is None else ("dark" if dark else "light")
        theme = get_theme(mode)
        self.setStyleSheet(build_stylesheet(theme))
        for icon_name, btn in self._nav_buttons:
            is_active = bool(btn.property("active"))
            color = theme["accent"] if is_active else theme["muted"]
            btn.setIcon(svg_icon(icon_name, color, 20))
        for toggle in self._toggles:
            toggle.set_theme(theme)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        col = QVBoxLayout(sidebar)
        col.setContentsMargins(14, 20, 14, 20)
        col.setSpacing(6)

        brand = QLabel("BakBak")
        brand.setObjectName("SidebarBrand")
        subtitle = QLabel("Voice dictation")
        subtitle.setObjectName("SidebarSubtitle")
        col.addWidget(brand)
        col.addWidget(subtitle)

        entries = [
            ("general", "General"),
            ("languages", "Languages"),
            ("writing", "Writing"),
            ("audio", "Audio and display"),
            ("advanced", "Advanced"),
        ]
        for idx, (icon_name, label) in enumerate(entries):
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, i=idx: self._select_page(i))
            col.addWidget(btn)
            self._nav_buttons.append((icon_name, btn))

        col.addStretch(1)
        return sidebar

    def _select_page(self, index: int) -> None:
        self._pages.setCurrentIndex(index)
        theme = get_theme()
        for idx, (icon_name, btn) in enumerate(self._nav_buttons):
            active = idx == index
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.setIcon(
                svg_icon(icon_name, theme["accent"] if active else theme["muted"], 20)
            )

    @staticmethod
    def _wrap_scroll(page: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        return scroll

    @staticmethod
    def _page_shell(title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        page.setObjectName("ScrollContent")
        col = QVBoxLayout(page)
        col.setContentsMargins(28, 26, 28, 28)
        col.setSpacing(14)

        head = QLabel(title)
        head.setObjectName("PageTitle")
        sub = QLabel(subtitle)
        sub.setObjectName("PageSubtitle")
        sub.setWordWrap(True)
        col.addWidget(head)
        col.addWidget(sub)
        return page, col

    def _make_toggle(self) -> ToggleSwitch:
        toggle = ToggleSwitch()
        self._toggles.append(toggle)
        return toggle

    def _build_general_page(self) -> QWidget:
        page, col = self._page_shell(
            "General", "Shortcut, pasting behaviour, startup, and microphone input."
        )
        card = SettingCard()

        self._shortcut_rec = ShortcutRecorder(settings.hotkey)
        self._shortcut_row = SettingRow(
            "Push-to-talk shortcut",
            "Hold to record and release to transcribe and paste.",
            self._shortcut_rec,
        )
        self._shortcut_rec.shortcut_changed.connect(self._on_shortcut_changed)
        self._shortcut_rec.validation_failed.connect(self._shortcut_row.set_status_note)
        card.add_row(self._shortcut_row)

        self._auto_paste_toggle = self._make_toggle()
        self._auto_paste_toggle.toggled.connect(
            lambda checked: self._update_setting(auto_paste=checked)
        )
        card.add_row(
            SettingRow(
                "Paste automatically",
                "Copy and paste finished text into the active window.",
                self._auto_paste_toggle,
            )
        )

        self._paste_combo = QComboBox()
        for label, mods in _paste_choices():
            self._paste_combo.addItem(label, list(mods))
        self._paste_combo.currentIndexChanged.connect(self._on_paste_changed)
        card.add_row(
            SettingRow(
                "Paste shortcut",
                "Key combination sent when pasting into the active app.",
                self._paste_combo,
            )
        )

        self._autostart_toggle = self._make_toggle()
        self._autostart_toggle.toggled.connect(
            lambda checked: self._update_setting(start_at_login=checked)
        )
        self._autostart_row = SettingRow(
            "Start at login",
            "Launch BakBak automatically when you sign in.",
            self._autostart_toggle,
        )
        if autostart.is_supported():
            card.add_row(self._autostart_row)
        else:
            self._autostart_row.hide()

        self._mic_combo = QComboBox()
        for label, dev_name in _list_input_devices():
            self._mic_combo.addItem(label, dev_name)
        self._mic_combo.currentIndexChanged.connect(self._on_mic_changed)
        card.add_row(
            SettingRow(
                "Microphone",
                "Input device used for live recording.",
                self._mic_combo,
            )
        )

        col.addWidget(card)
        col.addStretch(1)
        return page

    def _build_languages_page(self) -> QWidget:
        page, col = self._page_shell(
            "Languages",
            "Choose which languages detection considers and the fallback when speech is brief.",
        )

        self._lang_env_note = QLabel()
        self._lang_env_note.setObjectName("EnvBadge")
        self._lang_env_note.hide()
        col.addWidget(self._lang_env_note, 0, Qt.AlignmentFlag.AlignLeft)

        self._lang_status = QLabel()
        self._lang_status.setObjectName("StatusNote")
        self._lang_status.hide()
        col.addWidget(self._lang_status)

        grid_wrap = QWidget()
        grid = QGridLayout(grid_wrap)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)

        for idx, code in enumerate(config.SUPPORTED_LANGUAGES):
            card = QFrame()
            card.setObjectName("LangCard")
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(12, 10, 12, 10)
            cb = QCheckBox(_LANGUAGE_LABELS.get(code, code))
            cb.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            cb.toggled.connect(
                lambda checked, c=code: self._on_lang_toggled(c, checked)
            )
            card_layout.addWidget(cb)
            grid.addWidget(card, idx // 3, idx % 3)
            self._lang_checks[code] = (cb, card)

        col.addWidget(grid_wrap)

        fallback_card = SettingCard()
        self._fallback_combo = QComboBox()
        self._fallback_combo.currentIndexChanged.connect(self._on_fallback_changed)
        fallback_card.add_row(
            SettingRow(
                "Fallback language",
                "Used when an utterance is shorter than 1 second or uncertain.",
                self._fallback_combo,
            )
        )
        col.addWidget(fallback_card)
        col.addStretch(1)
        return page

    def _build_writing_page(self) -> QWidget:
        page, col = self._page_shell(
            "Writing", "Configure S1-mini formatting for English transcripts."
        )
        card = SettingCard()

        self._formatter_toggle = self._make_toggle()
        self._formatter_toggle.toggled.connect(
            lambda checked: self._update_setting(enable_formatter=checked)
        )
        card.add_row(
            SettingRow(
                "S1-mini formatting",
                "Clean punctuation, casing, and structure on English speech.",
                self._formatter_toggle,
            )
        )

        self._default_style_combo = QComboBox()
        for style in STYLINGS:
            self._default_style_combo.addItem(style, style)
        self._default_style_combo.currentIndexChanged.connect(
            lambda: self._update_setting(
                s1_default_styling=self._default_style_combo.currentData()
            )
        )
        card.add_row(
            SettingRow(
                "Writing style",
                "Default tone when auto-style does not detect a specific style.",
                self._default_style_combo,
            )
        )

        col.addWidget(card)
        col.addStretch(1)
        return page

    def _build_audio_page(self) -> QWidget:
        page, col = self._page_shell(
            "Audio and display", "Noise cleanup model and floating pill appearance."
        )
        card = SettingCard()

        self._clear_combo = QComboBox()
        for filename in config.CLEAR_FILES:
            self._clear_combo.addItem(_CLEAR_LABELS.get(filename, filename), filename)
        self._clear_combo.currentIndexChanged.connect(self._on_clear_changed)
        self._clear_row = SettingRow(
            "Noise cleanup",
            "Studio removes all background noise; Natural keeps subtle room tone.",
            self._clear_combo,
        )
        card.add_row(self._clear_row)

        self._live_transcript_toggle = self._make_toggle()
        self._live_transcript_toggle.toggled.connect(
            lambda checked: self._update_setting(show_live_transcript=checked)
        )
        card.add_row(
            SettingRow(
                "Show live transcript",
                "Display partial text above the pill while you speak.",
                self._live_transcript_toggle,
            )
        )

        self._margin_spin = QSpinBox()
        self._margin_spin.setRange(8, 300)
        self._margin_spin.setSuffix(" px")
        self._margin_spin.valueChanged.connect(
            lambda value: self._update_setting(bubble_bottom_margin=value)
        )
        card.add_row(
            SettingRow(
                "Pill distance from bottom",
                "Vertical spacing between the pill and the bottom of the screen.",
                self._margin_spin,
            )
        )

        col.addWidget(card)
        col.addStretch(1)
        return page

    def _build_advanced_page(self) -> QWidget:
        page, col = self._page_shell(
            "Advanced", "English transcription model, S1 overrides, and reset."
        )
        card = SettingCard()

        self._whisper_combo = QComboBox()
        for model_name in config.WHISPER_ENGLISH_MODELS:
            self._whisper_combo.addItem(model_name, model_name)
        self._whisper_combo.currentIndexChanged.connect(self._on_whisper_changed)
        self._whisper_row = SettingRow(
            "English model",
            "Larger models improve accuracy at the cost of speed and RAM.",
            self._whisper_combo,
        )
        card.add_row(self._whisper_row)

        self._s1_styling_combo = QComboBox()
        for val in ("auto", *STYLINGS):
            self._s1_styling_combo.addItem(val, val)
        self._s1_styling_combo.currentIndexChanged.connect(
            lambda: self._update_setting(
                s1_styling=self._s1_styling_combo.currentData()
            )
        )
        card.add_row(
            SettingRow(
                "S1 styling mode",
                "Force a fixed styling or detect it automatically.",
                self._s1_styling_combo,
            )
        )

        self._s1_structure_combo = QComboBox()
        for val in ("auto", *STRUCTURES):
            self._s1_structure_combo.addItem(val, val)
        self._s1_structure_combo.currentIndexChanged.connect(
            lambda: self._update_setting(
                s1_structure=self._s1_structure_combo.currentData()
            )
        )
        card.add_row(
            SettingRow(
                "S1 structure mode",
                "Force prose or lists, or detect structure automatically.",
                self._s1_structure_combo,
            )
        )

        self._s1_context_combo = QComboBox()
        for val in ("auto", *CONTEXTS):
            self._s1_context_combo.addItem(val, val)
        self._s1_context_combo.currentIndexChanged.connect(
            lambda: self._update_setting(
                s1_context=self._s1_context_combo.currentData()
            )
        )
        card.add_row(
            SettingRow(
                "S1 context mode",
                "Force general or email formatting, or detect automatically.",
                self._s1_context_combo,
            )
        )

        reset_btn = QPushButton("Reset to defaults")
        reset_btn.setObjectName("DangerButton")
        reset_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._on_reset_clicked)
        card.add_row(
            SettingRow(
                "Reset settings",
                "Restore all BakBak settings to their default values.",
                reset_btn,
            )
        )

        col.addWidget(card)
        col.addStretch(1)
        return page

    def sync_from_settings(self) -> None:
        self._syncing = True
        try:
            self._shortcut_rec.set_shortcut(settings.hotkey)
            self._shortcut_row.set_env_locked(settings.env_override("hotkey"))
            self._shortcut_row.set_status_note("")

            self._auto_paste_toggle.setChecked(settings.auto_paste)
            self._select_combo_data(self._paste_combo, list(settings.paste_modifiers))
            self._autostart_toggle.setChecked(settings.start_at_login)
            self._select_combo_data(self._mic_combo, settings.input_device)

            enabled = settings.enabled_languages_list
            lang_env = settings.env_override("enabled_languages")
            if lang_env:
                self._lang_env_note.setText(f"Overridden by {lang_env}")
                self._lang_env_note.show()
            else:
                self._lang_env_note.hide()

            for code, (cb, card) in self._lang_checks.items():
                checked = code in enabled
                cb.setChecked(checked)
                cb.setEnabled(lang_env is None)
                card.setProperty("checked", checked)
                card.style().unpolish(card)
                card.style().polish(card)

            self._rebuild_fallback_combo(enabled, settings.fallback_language)

            self._formatter_toggle.setChecked(settings.enable_formatter)
            self._select_combo_data(
                self._default_style_combo, settings.s1_default_styling
            )

            self._select_combo_data(self._clear_combo, settings.clear_file)
            self._live_transcript_toggle.setChecked(settings.show_live_transcript)
            self._margin_spin.setValue(settings.bubble_bottom_margin)

            self._select_combo_data(self._whisper_combo, settings.whisper_model)
            self._select_combo_data(self._s1_styling_combo, settings.s1_styling)
            self._select_combo_data(self._s1_structure_combo, settings.s1_structure)
            self._select_combo_data(self._s1_context_combo, settings.s1_context)
        finally:
            self._syncing = False

    def _rebuild_fallback_combo(self, enabled: list[str], selected: str) -> None:
        self._fallback_combo.clear()
        for code in enabled:
            self._fallback_combo.addItem(_LANGUAGE_LABELS.get(code, code), code)
        self._select_combo_data(self._fallback_combo, selected)

    @staticmethod
    def _select_combo_data(combo: QComboBox, value: object) -> None:
        for idx in range(combo.count()):
            if combo.itemData(idx) == value:
                combo.setCurrentIndex(idx)
                return

    def _update_setting(self, **changes: object) -> None:
        if self._syncing:
            return
        settings.update(**changes)

    def _on_shortcut_changed(self, chord: str) -> None:
        if self._syncing:
            return
        self._shortcut_row.set_status_note("")
        settings.update(hotkey=chord)

    def _on_paste_changed(self) -> None:
        self._update_setting(paste_modifiers=self._paste_combo.currentData())

    def _on_mic_changed(self) -> None:
        self._update_setting(input_device=self._mic_combo.currentData())

    def _on_lang_toggled(self, code: str, checked: bool) -> None:
        if self._syncing:
            return
        selected = [c for c, (cb, _) in self._lang_checks.items() if cb.isChecked()]
        if not checked and not selected:
            self._syncing = True
            self._lang_checks[code][0].setChecked(True)
            self._syncing = False
            self._lang_status.setText("At least one language must stay enabled.")
            self._lang_status.show()
            return

        self._lang_status.hide()
        for cb, card in self._lang_checks.values():
            card.setProperty("checked", cb.isChecked())
            card.style().unpolish(card)
            card.style().polish(card)

        settings.update(enabled_languages=selected)
        self._syncing = True
        self._rebuild_fallback_combo(
            settings.enabled_languages_list, settings.fallback_language
        )
        self._syncing = False

    def _on_fallback_changed(self) -> None:
        if self._syncing:
            return
        code = self._fallback_combo.currentData()
        if code:
            settings.update(fallback_language=code)

    def _on_clear_changed(self) -> None:
        if self._syncing:
            return
        changed = settings.update(clear_file=self._clear_combo.currentData())
        if "clear_file" in changed:
            self._clear_row.set_status_note("Applies on your next recording")

    def _on_whisper_changed(self) -> None:
        if self._syncing:
            return
        changed = settings.update(whisper_model=self._whisper_combo.currentData())
        if "whisper_model" in changed:
            self._whisper_row.set_status_note("Applies on your next recording")

    def _on_reset_clicked(self) -> None:
        answer = QMessageBox.question(
            self,
            "Reset settings",
            "Reset all BakBak settings to their default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            changed = settings.reset_to_defaults()
            self.sync_from_settings()
            if "clear_file" in changed:
                self._clear_row.set_status_note("Applies on your next recording")
            if "whisper_model" in changed:
                self._whisper_row.set_status_note("Applies on your next recording")
