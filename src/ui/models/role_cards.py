from collections.abc import Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.roles import RoleName, validate_role_assignment
from schemas.models import RegistryEntry

_ROLE_META: tuple[tuple[RoleName, str, str], ...] = (
    (
        "english",
        "English dictation",
        "Used for English speech (formatted with S1-mini).",
    ),
    (
        "indian",
        "Indian languages",
        "Used for Hindi, Bengali, and other Indian languages.",
    ),
    ("other", "Other languages", "Optional model for non-English/non-Indian speech."),
)


class RoleCardsRow(QWidget):
    role_changed = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._combos: dict[RoleName, QComboBox] = {}
        self._status_labels: dict[RoleName, QLabel] = {}
        self._updating = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        for role, title, desc in _ROLE_META:
            card = QFrame()
            card.setObjectName("Card")
            col = QVBoxLayout(card)
            col.setContentsMargins(14, 12, 14, 12)
            col.setSpacing(6)

            heading = QLabel(title)
            heading.setObjectName("SectionHeading")
            col.addWidget(heading)

            helper = QLabel(desc)
            helper.setObjectName("Helper")
            helper.setWordWrap(True)
            col.addWidget(helper)

            combo = QComboBox()
            combo.setAccessibleName(f"{title} model")
            combo.currentIndexChanged.connect(self._make_handler(role))
            col.addWidget(combo)
            self._combos[role] = combo

            status = QLabel("")
            status.setObjectName("Helper")
            col.addWidget(status)
            self._status_labels[role] = status

            layout.addWidget(card, 1)

    def _make_handler(self, role: RoleName):
        return lambda _idx: self._on_combo_changed(role)

    def _on_combo_changed(self, role: RoleName) -> None:
        if self._updating:
            return
        combo = self._combos[role]
        model_id = str(combo.currentData() or "")
        self.role_changed.emit(role, model_id)

    def sync(
        self,
        roles: dict[str, str],
        entries: Sequence[RegistryEntry],
        installed_ids: set[str],
        enabled_languages: Sequence[str],
    ) -> None:
        self._updating = True
        try:
            for role, _title, _desc in _ROLE_META:
                combo = self._combos[role]
                combo.clear()
                if role == "other":
                    combo.addItem("None (disabled)", "")
                current = roles.get(role, "")
                for entry in entries:
                    ok, _reason = validate_role_assignment(
                        role, entry, enabled_languages
                    )
                    if not ok:
                        continue
                    mark = (
                        "Installed" if entry.id in installed_ids else "Download needed"
                    )
                    combo.addItem(f"{entry.name} ({mark})", entry.id)
                idx = combo.findData(current)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                elif combo.count() > 0:
                    combo.setCurrentIndex(0)

                selected_id = str(combo.currentData() or "")
                if not selected_id:
                    self._status_labels[role].setText("No model assigned")
                elif selected_id in installed_ids:
                    self._status_labels[role].setText("Ready")
                else:
                    self._status_labels[role].setText("Not downloaded yet")
        finally:
            self._updating = False
