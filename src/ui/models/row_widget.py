from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.roles import RoleName, validate_role_assignment
from schemas.models import RegistryEntry
from ui.models.progress_ring import ProgressRing


def _fmt_bytes(size_bytes: int) -> str:
    if size_bytes >= 1024 * 1024 * 1024:
        return f"{size_bytes / (1024**3):.2f} GB"
    return f"{size_bytes / (1024**2):.0f} MB"


class ModelRowWidget(QFrame):
    download_requested = Signal(str)
    cancel_requested = Signal(str)
    retry_requested = Signal(str)
    remove_requested = Signal(str)
    assign_role_requested = Signal(str, str)

    def __init__(
        self,
        entry: RegistryEntry,
        *,
        fits: bool,
        fit_reason: str | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.entry = entry
        self._fits = fits
        self._fit_reason = fit_reason
        self._state = "not_installed"
        self._protected = False
        self._expanded = False
        self._role_btns: dict[RoleName, QPushButton] = {}

        self.setObjectName("Card")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(entry.name)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 10)
        outer.setSpacing(8)

        header = QWidget()
        header.setMinimumHeight(64)
        top = QHBoxLayout(header)
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(12)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self._name_lbl = QLabel(entry.name)
        self._name_lbl.setObjectName("SectionHeading")
        title_row.addWidget(self._name_lbl)

        status_text = entry.status.capitalize()
        self._badge = QLabel(f"{entry.vendor} | {status_text} | {entry.precision}")
        self._badge.setObjectName("Helper")
        title_row.addWidget(self._badge)
        title_row.addStretch(1)
        info_col.addLayout(title_row)

        self._desc_lbl = QLabel(entry.description)
        self._desc_lbl.setWordWrap(False)
        info_col.addWidget(self._desc_lbl)

        langs = ", ".join(entry.languages[:6])
        if len(entry.languages) > 6:
            langs += f" (+{len(entry.languages) - 6})"
        ram_text = (
            f"~{entry.est_ram_mb} MB RAM" if entry.est_ram_mb is not None else "— RAM"
        )
        meta_text = (
            f"{_fmt_bytes(entry.total_bytes)} | {ram_text} | {langs or 'component'}"
        )
        self._meta_lbl = QLabel(meta_text)
        self._meta_lbl.setObjectName("Helper")
        info_col.addWidget(self._meta_lbl)
        top.addLayout(info_col, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self._ring = ProgressRing(28, self)
        self._ring.hide()
        actions.addWidget(self._ring)

        self._status_lbl = QLabel("")
        self._status_lbl.setObjectName("Helper")
        actions.addWidget(self._status_lbl)

        self._primary_btn = QPushButton("Download")
        self._primary_btn.setObjectName("PrimaryButton")
        self._primary_btn.clicked.connect(self._on_primary)
        actions.addWidget(self._primary_btn)

        self._secondary_btn = QPushButton("Remove")
        self._secondary_btn.clicked.connect(self._on_secondary)
        actions.addWidget(self._secondary_btn)
        top.addLayout(actions)
        outer.addWidget(header)

        self._drawer = self._build_drawer()
        self._drawer.hide()
        outer.addWidget(self._drawer)

    def _build_drawer(self) -> QWidget:
        box = QWidget()
        col = QVBoxLayout(box)
        col.setContentsMargins(0, 6, 0, 2)
        col.setSpacing(6)

        details = QLabel(
            f"License: {self.entry.license} | RAM source: {self.entry.ram_source} | "
            f"Live preview: {'Yes' if self.entry.live_preview else 'Release only'}"
        )
        details.setObjectName("Helper")
        details.setWordWrap(True)
        col.addWidget(details)

        if self.entry.notes:
            notes = QLabel(self.entry.notes)
            notes.setObjectName("Helper")
            notes.setWordWrap(True)
            col.addWidget(notes)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        role_buttons: tuple[tuple[RoleName, str], ...] = (
            ("english", "Use for English"),
            ("indian", "Use for Indian"),
            ("other", "Use for Other"),
        )
        for role, label in role_buttons:
            btn = QPushButton(label)
            btn.clicked.connect(
                lambda _c=False, r=role: self.assign_role_requested.emit(
                    r, self.entry.id
                )
            )
            btn_row.addWidget(btn)
            self._role_btns[role] = btn

        hf_btn = QPushButton("Open on HF")
        hf_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self.entry.info_url))
        )
        btn_row.addWidget(hf_btn)
        btn_row.addStretch(1)
        col.addLayout(btn_row)
        return box

    def has_active_timer(self) -> bool:
        return self._ring.has_active_timer()

    def set_expanded(self, expanded: bool) -> None:
        self._expanded = expanded
        self._drawer.setVisible(expanded)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_expanded(not self._expanded)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.set_expanded(not self._expanded)
            event.accept()
            return
        super().keyPressEvent(event)

    def sync_state(
        self,
        state: str,
        *,
        error: str = "",
        protected: bool = False,
        enabled_languages: tuple[str, ...] = ("en", "hi", "bn"),
    ) -> None:
        self._state = state
        self._protected = protected
        self._sync_role_buttons(state, enabled_languages)

        if self.entry.gated:
            self._ring.set_progress(None, False)
            self._ring.hide()
            self._status_lbl.setText("Gated terms")
            self._primary_btn.setText("Open on HF")
            self._primary_btn.setEnabled(True)
            self._primary_btn.show()
            self._secondary_btn.hide()
            return

        if not self._fits:
            self._ring.set_progress(None, False)
            self._ring.hide()
            self._status_lbl.setText(self._fit_reason or "Not available on this PC")
            self._primary_btn.hide()
            self._secondary_btn.hide()
            self.setToolTip(self._fit_reason or "")
            return

        if state in ("queued", "downloading", "verifying"):
            self._ring.show()
            self._ring.set_progress(None if state != "downloading" else 0.0, True)
            self._status_lbl.setText(state.capitalize())
            self._primary_btn.setText("Cancel")
            self._primary_btn.setEnabled(True)
            self._primary_btn.show()
            self._secondary_btn.hide()
            return

        self._ring.set_progress(None, False)
        self._ring.hide()

        if state == "failed":
            self._status_lbl.setText(error or "Failed")
            self._primary_btn.setText("Retry")
            self._primary_btn.setEnabled(True)
            self._primary_btn.show()
            self._secondary_btn.hide()
            return

        if state == "installed":
            self._status_lbl.setText("Installed")
            self._primary_btn.hide()
            self._secondary_btn.setText("In use" if protected else "Remove")
            self._secondary_btn.setEnabled(not protected)
            self._secondary_btn.setToolTip(
                "Currently assigned or required component"
                if protected
                else "Delete files"
            )
            self._secondary_btn.show()
            return

        self._status_lbl.setText("Not installed")
        self._primary_btn.setText("Download")
        self._primary_btn.setEnabled(True)
        self._primary_btn.show()
        self._secondary_btn.hide()

    def set_progress(self, done: int, total: int, speed_bps: float, eta: int) -> None:
        frac = (done / total) if total > 0 else None
        self._ring.show()
        self._ring.set_progress(frac, True)
        mb_done = done / (1024 * 1024)
        mb_tot = total / (1024 * 1024)
        mb_s = speed_bps / (1024 * 1024)
        self._status_lbl.setText(
            f"{mb_done:.0f}/{mb_tot:.0f} MB ({mb_s:.1f} MB/s, {eta}s)"
        )

    def _sync_role_buttons(
        self, state: str, enabled_languages: tuple[str, ...]
    ) -> None:
        is_tx = self.entry.category == "transcription" and state == "installed"
        for role, btn in self._role_btns.items():
            if self.entry.category != "transcription":
                btn.hide()
                continue
            btn.show()
            ok, reason = validate_role_assignment(role, self.entry, enabled_languages)
            btn.setEnabled(is_tx and ok)
            btn.setToolTip(reason or ("Assign to role" if is_tx else "Download first"))

    def _on_primary(self) -> None:
        if self.entry.gated:
            QDesktopServices.openUrl(QUrl(self.entry.info_url))
            return
        if self._state in ("queued", "downloading", "verifying"):
            self.cancel_requested.emit(self.entry.id)
        elif self._state == "failed":
            self.retry_requested.emit(self.entry.id)
        else:
            self.download_requested.emit(self.entry.id)

    def _on_secondary(self) -> None:
        if self._protected:
            return
        reply = QMessageBox.question(
            self,
            "Remove model files",
            f"Delete downloaded files for {self.entry.name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.remove_requested.emit(self.entry.id)
