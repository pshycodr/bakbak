from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from constants.validation import ConfigValidation
from ui.widgets import SettingCard, SettingRow, ToggleSwitch


def describe_routing(
    *,
    whisper_enabled: bool,
    hima_enabled: bool,
    english_engine: str,
    cleaner_enabled: bool,
    formatter_enabled: bool,
) -> list[str]:
    """Return human-readable routing lines matching runtime pipeline behavior."""
    if not whisper_enabled and not hima_enabled:
        return ["No speech engine is enabled. Enable Whisper or Hima ASR to dictate."]

    lines: list[str] = []
    prefix = ["Cleanup"] if cleaner_enabled else []

    if whisper_enabled and (not hima_enabled or english_engine == "whisper"):
        en_steps = [
            *prefix,
            "Whisper",
            *(["S1-mini"] if formatter_enabled else []),
            "Paste",
        ]
    else:
        en_steps = [
            *prefix,
            "Hima ASR",
            *(["S1-mini"] if formatter_enabled else []),
            "Paste",
        ]
    lines.append(f"English:  {' → '.join(en_steps)}")

    if hima_enabled:
        indic_steps = [*prefix, "Hima ASR", "Paste"]
        lines.append(f"Hindi / Bengali / Indian languages:  {' → '.join(indic_steps)}")
    else:
        lines.append("Hindi / Bengali / Indian languages:  Disabled (Hima ASR is off)")

    if whisper_enabled and hima_enabled:
        lines.append("Detection:  Automatic language detection runs before routing.")
    else:
        lines.append("Detection:  Skipped automatically (single engine active).")
    return lines


class PipelinePage(QWidget):
    """Pipeline page with per-module switches and live routing preview."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Pipeline")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Configure how audio flows from your microphone through cleanup, recognition, and formatting."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        card = SettingCard()

        self.cleaner_toggle = ToggleSwitch()
        self.cleaner_row = SettingRow(
            "Cleanup (Clear)",
            "Removes background noise before speech recognition.",
            self.cleaner_toggle,
        )
        card.add_row(self.cleaner_row)

        self.detector_toggle = ToggleSwitch()
        self.detector_toggle.setEnabled(False)
        self.detector_row = SettingRow(
            "Language detection",
            "Automatic: runs only when both Whisper and Hima ASR are enabled.",
            self.detector_toggle,
        )
        card.add_row(self.detector_row)

        self.whisper_toggle = ToggleSwitch()
        self.whisper_row = SettingRow(
            "Whisper path",
            "Fast English speech recognition.",
            self.whisper_toggle,
        )
        card.add_row(self.whisper_row)

        self.hima_toggle = ToggleSwitch()
        self.hima_row = SettingRow(
            "Hima path",
            "Indian languages and optional English fallback.",
            self.hima_toggle,
        )
        card.add_row(self.hima_row)

        self.formatter_toggle = ToggleSwitch()
        self.formatter_row = SettingRow(
            "Formatter (S1-mini)",
            "Cleans punctuation, casing, and structure on Whisper output.",
            self.formatter_toggle,
        )
        card.add_row(self.formatter_row)

        for toggle in (
            self.cleaner_toggle,
            self.whisper_toggle,
            self.hima_toggle,
            self.formatter_toggle,
        ):
            toggle.toggled.connect(self._on_changed)

        root.addWidget(card)

        preview_header = QLabel("ROUTING PREVIEW")
        preview_header.setObjectName("SectionHeader")
        root.addWidget(preview_header)

        self.preview_card = QFrame()
        self.preview_card.setObjectName("RoutingCard")
        pv = QVBoxLayout(self.preview_card)
        pv.setContentsMargins(20, 16, 20, 16)
        pv.setSpacing(8)
        self.preview_label = QLabel()
        self.preview_label.setObjectName("SettingTitle")
        self.preview_label.setWordWrap(True)
        pv.addWidget(self.preview_label)
        root.addWidget(self.preview_card)

        root.addStretch(1)

    def _on_changed(self, *_args) -> None:
        if not self._syncing:
            self.draft_changed.emit()

    def set_theme(self, theme: dict[str, str]) -> None:
        for toggle in (
            self.cleaner_toggle,
            self.detector_toggle,
            self.whisper_toggle,
            self.hima_toggle,
            self.formatter_toggle,
        ):
            toggle.set_theme(theme)

    def sync_from_draft(
        self, draft: dict[str, Any], validation: ConfigValidation
    ) -> None:
        self._syncing = True
        try:
            engines = draft["engines"]
            pipe = draft["pipeline"]
            self.cleaner_toggle.setChecked(bool(pipe["cleaner_enabled"]))
            self.detector_toggle.setChecked(validation.detector_required)
            self.whisper_toggle.setChecked(bool(engines["whisper_enabled"]))
            self.hima_toggle.setChecked(bool(engines["hima_enabled"]))
            self.formatter_toggle.setChecked(bool(pipe["formatter_enabled"]))

            if validation.detector_required:
                det_msg = "Automatic: enabled because both Whisper and Hima ASR are on."
            else:
                det_msg = "Automatic: skipped because only one speech engine is active."
            self.detector_row.helper_label.setText(det_msg)
            self.detector_toggle.setToolTip(det_msg)

            has_any_engine = bool(engines["whisper_enabled"]) or bool(
                engines["hima_enabled"]
            )
            self.formatter_toggle.setEnabled(has_any_engine)
            if not has_any_engine:
                reason = "Disabled because no speech engine is enabled."
                self.formatter_toggle.setToolTip(reason)
                self.formatter_row.set_status_note(reason)
            else:
                self.formatter_toggle.setToolTip("")
                self.formatter_row.set_status_note("")

            lines = describe_routing(
                whisper_enabled=bool(engines["whisper_enabled"]),
                hima_enabled=bool(engines["hima_enabled"]),
                english_engine=validation.effective_english_engine,
                cleaner_enabled=bool(pipe["cleaner_enabled"]),
                formatter_enabled=bool(pipe["formatter_enabled"]),
            )
            self.preview_label.setText("\n".join(lines))
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        draft["pipeline"]["cleaner_enabled"] = self.cleaner_toggle.isChecked()
        draft["engines"]["whisper_enabled"] = self.whisper_toggle.isChecked()
        draft["engines"]["hima_enabled"] = self.hima_toggle.isChecked()
        draft["pipeline"]["formatter_enabled"] = self.formatter_toggle.isChecked()
        draft["enable_formatter"] = self.formatter_toggle.isChecked()
