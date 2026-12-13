from collections.abc import Callable, Sequence

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.roles import RoleName, validate_role_assignment
from schemas.models import RegistryEntry

_ROLE_META: tuple[tuple[RoleName, str], ...] = (
    ("english", "English"),
    ("indian", "Indian languages"),
    ("other", "Other languages"),
)


class RoleCardsRow(QWidget):
    role_changed = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._combos: dict[RoleName, QComboBox] = {}
        self._updating = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        for role, title in _ROLE_META:
            card = QFrame()
            card.setObjectName("Card")
            card.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            col = QVBoxLayout(card)
            col.setContentsMargins(12, 10, 12, 10)
            col.setSpacing(6)

            lbl = QLabel(title)
            lbl.setObjectName("SettingHelper")
            col.addWidget(lbl)

            combo = QComboBox()
            combo.setAccessibleName(f"{title} model")
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            combo.setMinimumContentsLength(8)
            combo.currentIndexChanged.connect(self._make_handler(role))
            col.addWidget(combo)
            self._combos[role] = combo

            layout.addWidget(card, 1)

    def _make_handler(self, role: RoleName) -> Callable[[int], None]:
        return lambda _idx: self._on_combo_changed(role)

    def _on_combo_changed(self, role: RoleName) -> None:
        if self._updating:
            return
        model_id = str(self._combos[role].currentData() or "")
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
            for role, _title in _ROLE_META:
                combo = self._combos[role]
                combo.clear()
                if role == "other":
                    combo.addItem("None", "")
                current = roles.get(role, "")
                for entry in entries:
                    if entry.id not in installed_ids:
                        continue
                    ok, _reason = validate_role_assignment(
                        role, entry, enabled_languages
                    )
                    if not ok:
                        continue
                    combo.addItem(entry.name, entry.id)
                idx = combo.findData(current)
                if idx >= 0:
                    combo.setCurrentIndex(idx)
                elif combo.count() > 0:
                    combo.setCurrentIndex(0)
        finally:
            self._updating = False
