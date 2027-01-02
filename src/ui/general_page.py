import sys
from typing import Any, cast

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QLabel,
    QMessageBox,
    QPushButton,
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
from system import autostart
from system.portaudio import sd
from ui.stepper import NumberStepper
from ui.widgets import (
    SegmentedControl,
    SettingCard,
    SettingRow,
    ShortcutRecorder,
    ToggleSwitch,
)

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
    """General page holding appearance, shortcuts, audio, display, and writing settings."""

    draft_changed = Signal()
    theme_changed = Signal(str)
    reset_requested = Signal()
    setup_wizard_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._toggles: list[ToggleSwitch] = []
        self._steppers: list[NumberStepper] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("General")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Appearance, push-to-talk shortcut, microphone, display, and writing preferences."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        # Appearance & Shortcut
        root.addWidget(self._section_label("APPEARANCE AND SHORTCUT"))
        self.input_card = SettingCard()
        input_card = self.input_card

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

        self.settings_hotkey_recorder = ShortcutRecorder("ctrl+alt+s")
        self.settings_hotkey_recorder.shortcut_changed.connect(self._on_changed)
        self.settings_hotkey_recorder.validation_failed.connect(
            self._show_settings_hotkey_error
        )
        self.settings_hotkey_row = SettingRow(
            "Settings shortcut",
            "Press this shortcut anywhere to open BakBak Settings.",
            self.settings_hotkey_recorder,
        )
        input_card.add_row(self.settings_hotkey_row)

        self.hands_free_mode_combo = self._make_combo()
        self.hands_free_mode_combo.addItem(
            "Double-tap push-to-talk shortcut", "double_full"
        )
        self.hands_free_mode_combo.addItem(
            "Double-tap last key (hold modifiers)", "double_last_key"
        )
        self.hands_free_mode_combo.addItem("Dedicated hotkey", "dedicated_hotkey")
        self.hands_free_mode_combo.addItem("Off", "off")
        self.hands_free_mode_combo.currentIndexChanged.connect(
            self._on_hands_free_mode_changed
        )
        input_card.add_row(
            SettingRow(
                "Hands-free trigger",
                "Lock recording on so you can use your desktop freely. Press the hotkey again to stop and paste.",
                self.hands_free_mode_combo,
            )
        )

        self.hands_free_hotkey_recorder = ShortcutRecorder("ctrl+alt+h")
        self.hands_free_hotkey_recorder.shortcut_changed.connect(self._on_changed)
        self.hands_free_hotkey_recorder.validation_failed.connect(
            self._show_hands_free_hotkey_error
        )
        self.hands_free_hotkey_row = SettingRow(
            "Hands-free shortcut",
            "Press once to start hands-free dictation, press again to stop and paste.",
            self.hands_free_hotkey_recorder,
        )
        input_card.add_row(self.hands_free_hotkey_row)

        self.hands_free_cancel_combo = self._make_combo()
        self.hands_free_cancel_combo.addItem("Double-tap Esc", "double_esc")
        self.hands_free_cancel_combo.addItem("Single-tap Esc", "single_esc")
        self.hands_free_cancel_combo.currentIndexChanged.connect(self._on_changed)
        self.hands_free_cancel_row = SettingRow(
            "Cancel hands-free",
            "Discard the current hands-free recording without pasting.",
            self.hands_free_cancel_combo,
        )
        input_card.add_row(self.hands_free_cancel_row)

        self.hands_free_max_spin = self._make_stepper("Maximum hands-free length")
        self.hands_free_max_spin.setRange(1, 60)
        self.hands_free_max_spin.setSuffix(" min")
        self.hands_free_max_spin.valueChanged.connect(self._on_changed)
        self.hands_free_max_row = SettingRow(
            "Maximum hands-free length",
            "Safety stop that finishes and pastes after this duration.",
            self.hands_free_max_spin,
        )
        input_card.add_row(self.hands_free_max_row)

        self.hands_free_tap_spin = self._make_stepper("Double-tap window")
        self.hands_free_tap_spin.setRange(150, 1000)
        self.hands_free_tap_spin.setSingleStep(50)
        self.hands_free_tap_spin.setSuffix(" ms")
        self.hands_free_tap_spin.valueChanged.connect(self._on_changed)
        self.hands_free_tap_row = SettingRow(
            "Double-tap window",
            "Maximum gap between taps to enter hands-free mode.",
            self.hands_free_tap_spin,
        )
        input_card.add_row(self.hands_free_tap_row)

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
        if autostart.is_supported():
            input_card.add_row(self.start_login_row)
        root.addWidget(input_card)

        # Audio & Display
        root.addWidget(self._section_label("AUDIO AND DISPLAY"))
        audio_card = SettingCard()

        self.mic_combo = self._make_combo()
        self.mic_combo.setMinimumWidth(220)
        self.mic_combo.currentIndexChanged.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Microphone",
                "Input device used for recording speech.",
                self.mic_combo,
            )
        )

        self.clear_combo = self._make_combo()
        for fname in config.CLEAR_FILES:
            self.clear_combo.addItem(_CLEAR_LABELS.get(fname, fname), fname)
        self.clear_combo.currentIndexChanged.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Noise cleanup profile",
                "Applies on your next recording.",
                self.clear_combo,
            )
        )

        self.whisper_combo = self._make_combo()
        for model_name in config.WHISPER_ENGLISH_MODELS:
            self.whisper_combo.addItem(model_name, model_name)
        self.whisper_combo.currentIndexChanged.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "English Whisper model",
                "Larger models are more accurate but use more memory. Applies on your next recording.",
                self.whisper_combo,
            )
        )

        self.live_transcript_toggle = self._make_toggle()
        self.live_transcript_toggle.toggled.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Show live transcript",
                "Display partial text above the recording pill while speaking.",
                self.live_transcript_toggle,
            )
        )

        self.pill_label_toggle = self._make_toggle()
        self.pill_label_toggle.toggled.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Show status text in the pill",
                "Display the short status label on the right side of the pill.",
                self.pill_label_toggle,
            )
        )

        self.margin_spin = self._make_stepper("Pill distance from bottom")
        self.margin_spin.setRange(8, 300)
        self.margin_spin.setSuffix(" px")
        self.margin_spin.valueChanged.connect(self._on_changed)
        audio_card.add_row(
            SettingRow(
                "Pill distance from bottom",
                "Vertical margin between the bottom of your screen and the pill.",
                self.margin_spin,
            )
        )
        root.addWidget(audio_card)

        # Writing & Formatting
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

        # Setup & Reset
        reset_card = SettingCard()
        rerun_btn = QPushButton("Run setup wizard")
        rerun_btn.setObjectName("ControlButton")
        rerun_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        rerun_btn.clicked.connect(self.setup_wizard_requested.emit)
        reset_card.add_row(
            SettingRow(
                "Setup wizard",
                "Re-run onboarding without deleting or modifying existing models or settings.",
                rerun_btn,
            )
        )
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

    def _make_stepper(self, label: str) -> NumberStepper:
        stepper = NumberStepper(label=label)
        self._steppers.append(stepper)
        return stepper

    @staticmethod
    def _make_combo() -> QComboBox:
        cb = QComboBox()
        cb.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        return cb

    def set_theme(self, theme: dict[str, str]) -> None:
        for toggle in self._toggles:
            toggle.set_theme(theme)
        for stepper in self._steppers:
            stepper.set_theme(theme)

    def _on_theme_selected(self, value: str) -> None:
        if not self._syncing:
            self.theme_changed.emit(value)
            self.draft_changed.emit()

    def _on_changed(self, *_args) -> None:
        if not self._syncing:
            self.draft_changed.emit()

    def _show_hotkey_error(self, message: str) -> None:
        self.hotkey_row.set_status_note(message)

    def _show_settings_hotkey_error(self, message: str) -> None:
        self.settings_hotkey_row.set_status_note(message)

    def _show_hands_free_hotkey_error(self, message: str) -> None:
        self.hands_free_hotkey_row.set_status_note(message)

    def _on_hands_free_mode_changed(self, *_args) -> None:
        self._update_hands_free_visibility()
        self._on_changed()

    def _update_hands_free_visibility(self) -> None:
        mode = self.hands_free_mode_combo.currentData() or "double_full"
        self.hands_free_hotkey_row.setVisible(mode == "dedicated_hotkey")
        self.hands_free_cancel_row.setVisible(mode != "off")
        self.hands_free_max_row.setVisible(mode != "off")
        self.hands_free_tap_row.setVisible(mode in ("double_full", "double_last_key"))
        self.input_card.sync_dividers()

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

            self.settings_hotkey_recorder.set_shortcut(draft["settings_hotkey"])
            self.settings_hotkey_row.set_env_locked(
                settings.env_override("settings_hotkey")
            )
            if settings.env_override("settings_hotkey"):
                self.settings_hotkey_recorder.setToolTip(
                    f"Overridden by {settings.env_override('settings_hotkey')}."
                )
            else:
                self.settings_hotkey_recorder.setToolTip("")
            self.settings_hotkey_row.set_status_note("")

            hf = draft["hands_free"]
            hf_mode_idx = self.hands_free_mode_combo.findData(hf["mode"])
            self.hands_free_mode_combo.setCurrentIndex(max(hf_mode_idx, 0))
            self.hands_free_hotkey_recorder.set_shortcut(hf["hotkey"])
            self.hands_free_hotkey_row.set_env_locked(
                settings.env_override("hands_free_hotkey")
            )
            if settings.env_override("hands_free_hotkey"):
                self.hands_free_hotkey_recorder.setToolTip(
                    f"Overridden by {settings.env_override('hands_free_hotkey')}."
                )
            else:
                self.hands_free_hotkey_recorder.setToolTip("")
            self.hands_free_hotkey_row.set_status_note("")
            hf_cancel_idx = self.hands_free_cancel_combo.findData(hf["cancel_mode"])
            self.hands_free_cancel_combo.setCurrentIndex(max(hf_cancel_idx, 0))
            self.hands_free_max_spin.setValue(int(hf.get("max_minutes", 10)))
            self.hands_free_tap_spin.setValue(int(hf.get("double_tap_ms", 400)))
            self._update_hands_free_visibility()

            self.auto_paste_toggle.setChecked(bool(draft["auto_paste"]))
            p_idx = self.paste_combo.findData(list(draft["paste_modifiers"]))
            self.paste_combo.setCurrentIndex(max(p_idx, 0))
            self.start_login_toggle.setChecked(bool(draft["start_at_login"]))

            self.mic_combo.clear()
            for label, val in _list_input_devices():
                self.mic_combo.addItem(label, val)
            m_idx = self.mic_combo.findData(draft["input_device"])
            self.mic_combo.setCurrentIndex(max(m_idx, 0))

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
            self.pill_label_toggle.setChecked(bool(draft["pill"]["show_label"]))
            self.margin_spin.setValue(int(draft["bubble_bottom_margin"]))
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        draft["ui"]["theme"] = self.theme_control.value()
        if not settings.env_override("hotkey"):
            draft["hotkey"] = self.hotkey_recorder._shortcut
        if not settings.env_override("settings_hotkey"):
            draft["settings_hotkey"] = self.settings_hotkey_recorder._shortcut
        draft["hands_free"]["mode"] = (
            self.hands_free_mode_combo.currentData() or "double_full"
        )
        if not settings.env_override("hands_free_hotkey"):
            draft["hands_free"]["hotkey"] = self.hands_free_hotkey_recorder._shortcut
        draft["hands_free"]["cancel_mode"] = (
            self.hands_free_cancel_combo.currentData() or "double_esc"
        )
        draft["hands_free"]["max_minutes"] = self.hands_free_max_spin.value()
        draft["hands_free"]["double_tap_ms"] = self.hands_free_tap_spin.value()
        draft["auto_paste"] = self.auto_paste_toggle.isChecked()
        draft["paste_modifiers"] = self.paste_combo.currentData() or ["ctrl"]
        draft["start_at_login"] = self.start_login_toggle.isChecked()
        draft["input_device"] = self.mic_combo.currentData()
        draft["s1_default_styling"] = self.default_style_combo.currentData()
        draft["s1_styling"] = self.s1_styling_combo.currentData()
        draft["s1_structure"] = self.s1_structure_combo.currentData()
        draft["s1_context"] = self.s1_context_combo.currentData()
        draft["clear_file"] = self.clear_combo.currentData()
        draft["whisper_model"] = self.whisper_combo.currentData()
        draft["show_live_transcript"] = self.live_transcript_toggle.isChecked()
        draft["pill"]["show_label"] = self.pill_label_toggle.isChecked()
        draft["bubble_bottom_margin"] = self.margin_spin.value()
