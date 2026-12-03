from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from constants import config
from constants.settings import settings
from constants.validation import ConfigValidation
from ui.widgets import SettingCard, SettingRow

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

_FOREIGN_CODES = ("en",)
_INDIAN_CODES = tuple(c for c in config.SUPPORTED_LANGUAGES if c not in _FOREIGN_CODES)


class LanguagesPage(QWidget):
    """Dedicated Languages page for spoken language selection and fallback."""

    draft_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._syncing = False
        self._lang_checks: dict[str, tuple[QCheckBox, QFrame]] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        title = QLabel("Languages")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Choose which languages BakBak listens for. At least one language must stay enabled."
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        self.hima_warning = QFrame()
        self.hima_warning.setObjectName("WarningBanner")
        hw = QHBoxLayout(self.hima_warning)
        hw.setContentsMargins(16, 12, 16, 12)
        self.hima_warning_label = QLabel(
            "Hima ASR is disabled. Indian languages will not work until Hima ASR is enabled in Models."
        )
        self.hima_warning_label.setObjectName("SettingHelper")
        self.hima_warning_label.setWordWrap(True)
        hw.addWidget(self.hima_warning_label)
        self.hima_warning.hide()
        root.addWidget(self.hima_warning)

        self.env_badge = QLabel()
        self.env_badge.setObjectName("EnvBadge")
        self.env_badge.hide()
        root.addWidget(self.env_badge, 0, Qt.AlignmentFlag.AlignLeft)

        root.addWidget(self._section_label("ENGLISH AND FOREIGN"))
        root.addWidget(self._build_grid(_FOREIGN_CODES))

        root.addWidget(self._section_label("INDIAN LANGUAGES"))
        root.addWidget(self._build_grid(_INDIAN_CODES))

        root.addWidget(self._section_label("FALLBACK AND DETECTION"))
        fb_card = SettingCard()
        self.fallback_combo = QComboBox()
        self.fallback_combo.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.fallback_combo.setMinimumWidth(180)
        self.fallback_combo.currentIndexChanged.connect(self._on_changed)
        fb_card.add_row(
            SettingRow(
                "Fallback language",
                "Used for very short utterances or when language detection confidence is low.",
                self.fallback_combo,
            )
        )
        root.addWidget(fb_card)
        root.addStretch(1)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("SectionHeader")
        return lbl

    def _build_grid(self, codes: tuple[str, ...]) -> QWidget:
        wrap = QWidget()
        grid = QGridLayout(wrap)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        for idx, code in enumerate(codes):
            tile = QFrame()
            tile.setObjectName("LangTile")
            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(14, 12, 14, 12)
            cb = QCheckBox(f"{_LANGUAGE_LABELS.get(code, code)} ({code})")
            cb.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            cb.toggled.connect(
                lambda checked, c=code: self._on_lang_toggled(c, checked)
            )
            tile_layout.addWidget(cb)
            self._lang_checks[code] = (cb, tile)
            grid.addWidget(tile, idx // 3, idx % 3)
        return wrap

    def _on_changed(self, *_args) -> None:
        if not self._syncing:
            self.draft_changed.emit()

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

    def sync_from_draft(
        self, draft: dict[str, Any], validation: ConfigValidation
    ) -> None:
        self._syncing = True
        try:
            self.hima_warning.setVisible(not bool(draft["engines"]["hima_enabled"]))
            lang_env = settings.env_override("enabled_languages")
            enabled = (
                settings.enabled_languages_list
                if lang_env
                else list(draft["enabled_languages"])
            )
            if lang_env:
                self.env_badge.setText(f"Overridden by {lang_env}")
                self.env_badge.show()
            else:
                self.env_badge.hide()

            for code, (cb, tile) in self._lang_checks.items():
                checked = code in enabled
                cb.setChecked(checked)
                cb.setEnabled(not bool(lang_env))
                cb.setToolTip(f"Overridden by {lang_env}." if lang_env else "")
                tile.setProperty("checked", checked)
                tile.style().unpolish(tile)
                tile.style().polish(tile)

            self._refresh_fallback_options(enabled, draft["fallback_language"])
            del validation
        finally:
            self._syncing = False

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        if not settings.env_override("enabled_languages"):
            draft["enabled_languages"] = [
                c for c, (cb, _) in self._lang_checks.items() if cb.isChecked()
            ]
        draft["fallback_language"] = self.fallback_combo.currentData() or "en"
