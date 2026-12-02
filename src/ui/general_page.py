import sys
from typing import Any, cast

import sounddevice as sd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from constants import config
from constants.settings import (
    CONTEXT_OPTIONS,
    STRUCTURE_OPTIONS,
    STYLING_OPTIONS,
    settings,
)
from ui.widgets import (
    SegmentedControl,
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


def _paste_choices() -> list[tuple[str, list[str]]]:
    if sys.platform == "darwin":
        return [("Cmd + V", ["super"])]
    return [
        ("Ctrl + V", ["ctrl"]),
        ("Ctrl + Shift + V", ["ctrl", "shift"]),
    ]


class GeneralPage(QWidget):
    """General page holding input, appearance, languages, writing, and audio settings."""

    draft_changed = Signal()
    theme_changed = Signal(str)
    reset_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._toggles: list[ToggleSwitch] = []
        self._lang_checks: dict[str, tuple[QCheckBox, QFrame]] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("General")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Shortcut, microphone, appearance, languages, writing style, and display."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        # Appearance & Input
        root.addWidget(self._section_label("INPUT AND APPEARANCE"))
        input_card = SettingCard()

        self.theme_control = SegmentedControl(
            [("system", "System"), ("dark", "Dark"), ("light", "Light")]
        )
        self.theme_control.changed.connect(self._on_theme_selected)
        input_card.add_row(
            SettingRow(
                "Appearance",
                "Follow system theme or lock BakBak Settings to Dark or Light.",
                self.theme_control,
            )
        )

        self.hotkey_recorder = ShortcutRecorder("ctrl+alt+space")
        self.hotkey_recorder.shortcut_changed.connect(self._on_changed)
        self.hotkey_recorder.validation_failed.connect(self._show_hotkey_error)
        self.hotkey_row = SettingRow(
            "Push-to-talk shortcut",
            "Hold this shortcut while speaking, release to paste.",
            self.hotkey_recorder,
        )
        input_card.add_row(self.hotkey_row)

        self.auto_paste_toggle = self._make_toggle()
        self.auto_paste_toggle.toggled.connect(self._on_changed)
        input_card.add_row(
            SettingRow(
                "Paste automatically",
                "Paste finished text into the active app, or only copy to clipboard.",
                self.auto_paste_toggle,
            )
        )

        self.paste_combo = self._make_combo()
        for label, mods in _paste_choices():
            self.paste_combo.addItem(label, mods)
        self.paste_combo.currentIndexChanged.connect(self._on_changed)
        input_card.add_row(
            SettingRow(
                "Paste shortcut",
                "Key combination used when pasting automatically.",
                self.paste_combo,
            )
        )

        self.start_login_toggle = self._make_toggle()
        self.start_login_toggle.toggled.connect(self._on_changed)
        self.start_login_row = SettingRow(
            "Start at login",
            "Launch BakBak automatically when you sign in.",
            self.start_login_toggle,
        )
        if sys.platform.startswith("linux"):
            input_card.add_row(self.start_login_row)

        self.mic_combo = self._make_combo()
        self.mic_combo.setMinimumWidth(220)
        self.mic_combo.currentIndexChanged.connect(self._on_changed)
        input_card.add_row(
            SettingRow(
                "Microphone",
                "Input device used for recording speech.",
                self.mic_combo,
            )
        )
        root.addWidget(input_card)

        # Languages
        root.addWidget(self._section_label("LANGUAGES"))
        self.lang_env_label = QLabel()
        self.lang_env_label.setObjectName("EnvBadge")
        self.lang_env_label.hide()
        root.addWidget(self.lang_env_label)

        lang_grid_wrap = QWidget()
        lang_grid = QGridLayout(lang_grid_wrap)
        lang_grid.setContentsMargins(0, 0, 0, 0)
        lang_grid.setSpacing(8)

        for idx, code in enumerate(config.SUPPORTED_LANGUAGES):
            tile = QFrame()
            tile.setObjectName("LangTile")
            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(12, 10, 12, 10)
            cb = QCheckBox(f"{_LANGUAGE_LABELS.get(code, code)} ({code})")
            cb.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            cb.toggled.connect(
                lambda checked, c=code: self._on_lang_toggled(c, checked)
            )
            tile_layout.addWidget(cb)
            self._lang_checks[code] = (cb, tile)
            lang_grid.addWidget(tile, idx // 3, idx % 3)

        root.addWidget(lang_grid_wrap)

        fb_card = SettingCard()
        self.fallback_combo = self._make_combo()
        self.fallback_combo.currentIndexChanged.connect(self._on_changed)
        self.fallback_row = SettingRow(
            "Fallback language",
            "Used for very short utterances or low-confidence detection.",
            self.fallback_combo,
        )
        fb_card.add_row(self.fallback_row)
        root.addWidget(fb_card)

        # Writing
        root.addWidget(self._section_label("WRITING AND FORMATTING"))
        writing_card = SettingCard()

        self.default_style_combo = self._make_combo()
        for opt in STYLING_OPTIONS:
            self.default_style_combo.addItem(opt.replace("-", " ").title(), opt)
        self.default_style_combo.currentIndexChanged.connect(self._on_changed)
        writing_card.add_row(
            SettingRow(
                "Default writing style",
                "Used when S1-mini styling is set to automatic and no context rule matches.",
                self.default_style_combo,
            )
        )

        self.s1_styling_combo = self._make_combo()
        self.s1_styling_combo.addItem("Auto", "auto")
        for opt in STYLING_OPTIONS:
            self.s1_styling_combo.addItem(opt.replace("-", " ").title(), opt)
        self.s1_styling_combo.currentIndexChanged.connect(self._on_changed)
        writing_card.add_row(
            SettingRow(
                "Tone override",
                "Choose Auto or force a fixed tone.",
                self.s1_styling_combo,
            )
        )

        self.s1_structure_combo = self._make_combo()
        self.s1_structure_combo.addItem("Auto", "auto")
        for opt in STRUCTURE_OPTIONS:
            self.s1_structure_combo.addItem(opt.title(), opt)
        self.s1_structure_combo.currentIndexChanged.connect(self._on_changed)
        writing_card.add_row(
            SettingRow(
                "Structure override",
                "Auto detects lists vs. prose, or forces one format.",
                self.s1_structure_combo,
            )
        )

        self.s1_context_combo = self._make_combo()
        self.s1_context_combo.addItem("Auto", "auto")
        for opt in CONTEXT_OPTIONS:
            self.s1_context_combo.addItem(opt.title(), opt)
        self.s1_context_combo.currentIndexChanged.connect(self._on_changed)
        writing_card.add_row(
            SettingRow(
                "Context override",
                "Auto detects emails vs. general notes, or forces one context.",
                self.s1_context_combo,
            )
        )
        root.addWidget(writing_card)

        # Audio and display
        root.addWidget(self._section_label("AUDIO, DISPLAY, AND MODELS"))
        audio_card = SettingCard()

        self.clear_combo = self._make_combo()
        for fname in config.CLEAR_FILES:
            self.clear_combo.addItem(_CLEAR_LABELS.get(fname, fname), fname)
        self.clear_combo.currentIndexChanged.connect(self._on_changed)
        self.clear_row = SettingRow(
            "Noise cleanup profile",
            "Applies on your next recording.",
            self.clear_combo,
        )
        audio_card.add_row(self.clear_row)

        self.whisper_combo = self._make_combo()
        for model_name in config.WHISPER_ENGLISH_MODELS:
            self.whisper_combo.addItem(model_name, model_name)
        self.whisper_combo.currentIndexChanged.connect(self._on_changed)
        self.whisper_row = SettingRow(
            "English Whisper model",
            "Larger models are more accurate but use more memory. Applies on your next recording.",
            self.whisper_combo,
        )
        audio_card.add_row(self.whisper_row)

        self.live_transcript_toggle = self._make_toggle()
        self.live_transcript_toggle.toggled.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Show live transcript",
                "Display partial text above the recording pill while speaking.",
                self.live_transcript_toggle,
            )
        )

        self.margin_spin = QSpinBox()
        self.margin_spin.setRange(8, 300)
        self.margin_spin.setSuffix(" px")
        self.margin_spin.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.margin_spin.valueChanged.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Pill distance from bottom",
                "Vertical margin between the bottom of your screen and the pill.",
                self.margin_spin,
            )
        )
        root.addWidget(audio_card)

        # Reset
        reset_card = SettingCard()
        reset_btn = QPushButton("Reset to defaults")
        reset_btn.setObjectName("DangerButton")
        reset_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        reset_btn.clicked.connect(self._confirm_reset)
        reset_card.add_row(
            SettingRow(
                "Reset settings",
                "Restore all BakBak settings to their default values.",
                reset_btn,
            )
        )
        root.addWidget(reset_card)
        root.addStretch(1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("SectionHeader")
        return lbl

    def _make_toggle(self) -> ToggleSwitch:
        t = ToggleSwitch()
        self._toggles.append(t)
        return t

    @staticmethod
    def _make_combo() -> QComboBox:
        cb = QComboBox()
        cb.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        return cb

    def set_theme(self, theme: dict[str, str]) -> None:
        for toggle in self._toggles:
            toggle.set_theme(theme)

    def _on_theme_selected(self, value: str) -> None:
        if not self._syncing:
            self.theme_changed.emit(value)
            self.draft_changed.emit()

    def _on_changed(self, *_args) -> None:
        if not self._syncing:
            self.draft_changed.emit()

    def _show_hotkey_error(self, message: str) -> None:
        self.hotkey_row.set_status_note(message)

    def _on_lang_toggled(self, code: str, checked: bool) -> None:
        if self._syncing:
            return
        selected = [c for c, (cb, _) in self._lang_checks.items() if cb.isChecked()]
        if not checked and not selected:
            cb, _ = self._lang_checks[code]
            cb.blockSignals(True)
            cb.setChecked(True)
            cb.blockSignals(False)
            return
        _, tile = self._lang_checks[code]
        tile.setProperty("checked", checked)
        tile.style().unpolish(tile)
        tile.style().polish(tile)
        self._refresh_fallback_options(selected)
        self.draft_changed.emit()

    def _refresh_fallback_options(
        self, enabled: list[str], current_fb: str | None = None
    ) -> None:
        prev = current_fb or self.fallback_combo.currentData()
        self.fallback_combo.blockSignals(True)
        self.fallback_combo.clear()
        for code in enabled:
            self.fallback_combo.addItem(
                f"{_LANGUAGE_LABELS.get(code, code)} ({code})", code
            )
        idx = self.fallback_combo.findData(prev)
        if idx < 0:
            idx = self.fallback_combo.findData("en")
        self.fallback_combo.setCurrentIndex(max(idx, 0))
        self.fallback_combo.blockSignals(False)

    def _confirm_reset(self) -> None:
        reply = QMessageBox.question(
            self,
            "Reset to defaults",
            "Restore all BakBak settings to their default values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.reset_requested.emit()

    def sync_from_draft(self, draft: dict[str, Any]) -> None:
        self._syncing = True
        try:
            self.theme_control.set_value(draft["ui"]["theme"])
            self.hotkey_recorder.set_shortcut(draft["hotkey"])
            self.hotkey_row.set_env_locked(settings.env_override("hotkey"))
            if settings.env_override("hotkey"):
                self.hotkey_recorder.setToolTip(
                    f"Overridden by {settings.env_override('hotkey')}."
                )
            else:
                self.hotkey_recorder.setToolTip("")
            self.hotkey_row.set_status_note("")

            self.auto_paste_toggle.setChecked(bool(draft["auto_paste"]))
            p_idx = self.paste_combo.findData(list(draft["paste_modifiers"]))
            self.paste_combo.setCurrentIndex(max(p_idx, 0))
            self.start_login_toggle.setChecked(bool(draft["start_at_login"]))

            self.mic_combo.clear()
            for label, val in _list_input_devices():
                self.mic_combo.addItem(label, val)
            m_idx = self.mic_combo.findData(draft["input_device"])
            self.mic_combo.setCurrentIndex(max(m_idx, 0))

            lang_env = settings.env_override("enabled_languages")
            enabled = (
                settings.enabled_languages_list
                if lang_env
                else list(draft["enabled_languages"])
            )
            if lang_env:
                self.lang_env_label.setText(f"Overridden by {lang_env}")
                self.lang_env_label.show()
            else:
                self.lang_env_label.hide()

            for code, (cb, tile) in self._lang_checks.items():
                checked = code in enabled
                cb.setChecked(checked)
                cb.setEnabled(not bool(lang_env))
                cb.setToolTip(f"Overridden by {lang_env}." if lang_env else "")
                tile.setProperty("checked", checked)
                tile.style().unpolish(tile)
                tile.style().polish(tile)

            self._refresh_fallback_options(enabled, draft["fallback_language"])

            for combo, key in (
                (self.default_style_combo, "s1_default_styling"),
                (self.s1_styling_combo, "s1_styling"),
                (self.s1_structure_combo, "s1_structure"),
                (self.s1_context_combo, "s1_context"),
                (self.clear_combo, "clear_file"),
                (self.whisper_combo, "whisper_model"),
            ):
                idx = combo.findData(draft[key])
                combo.setCurrentIndex(max(idx, 0))

            self.live_transcript_toggle.setChecked(bool(draft["show_live_transcript"]))
            self.margin_spin.setValue(int(draft["bubble_bottom_margin"]))
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        draft["ui"]["theme"] = self.theme_control.value()
        if not settings.env_override("hotkey"):
            draft["hotkey"] = self.hotkey_recorder._shortcut
        draft["auto_paste"] = self.auto_paste_toggle.isChecked()
        draft["paste_modifiers"] = self.paste_combo.currentData() or ["ctrl"]
        draft["start_at_login"] = self.start_login_toggle.isChecked()
        draft["input_device"] = self.mic_combo.currentData()

        if not settings.env_override("enabled_languages"):
            draft["enabled_languages"] = [
                c for c, (cb, _) in self._lang_checks.items() if cb.isChecked()
            ]
        draft["fallback_language"] = self.fallback_combo.currentData() or "en"
        draft["s1_default_styling"] = self.default_style_combo.currentData()
        draft["s1_styling"] = self.s1_styling_combo.currentData()
        draft["s1_structure"] = self.s1_structure_combo.currentData()
        draft["s1_context"] = self.s1_context_combo.currentData()
        draft["clear_file"] = self.clear_combo.currentData()
        draft["whisper_model"] = self.whisper_combo.currentData()
        draft["show_live_transcript"] = self.live_transcript_toggle.isChecked()
        draft["bubble_bottom_margin"] = self.margin_spin.value()
