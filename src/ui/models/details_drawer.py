from collections.abc import Sequence

from PySide6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QRect,
    QSize,
    Qt,
    QUrl,
    Signal,
)
from PySide6.QtGui import QDesktopServices, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from constants.settings import settings
from core.roles import RoleName, validate_role_assignment
from schemas.models import RegistryEntry
from ui.models.helpers import format_ram_mb, format_size_mb
from ui.models.progress_ring import ProgressRing
from ui.theme import get_theme, svg_icon

DRAWER_WIDTH = 420

_ROLE_LABELS: tuple[tuple[RoleName, str], ...] = (
    ("english", "English"),
    ("indian", "Indian languages"),
    ("other", "Other languages"),
)


class _ChipWrap(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._col = QVBoxLayout(self)
        self._col.setContentsMargins(0, 0, 0, 0)
        self._col.setSpacing(6)

    def set_chips(self, labels: Sequence[str]) -> None:
        while self._col.count():
            item = self._col.takeAt(0)
            sub = item.layout() if item else None
            if sub is not None:
                self._clear_layout(sub)
        row: QHBoxLayout | None = None
        count = 0
        for text in labels:
            if row is None or count >= 4:
                row = QHBoxLayout()
                row.setSpacing(6)
                row.setAlignment(Qt.AlignmentFlag.AlignLeft)
                self._col.addLayout(row)
                count = 0
            pill = QLabel(text)
            pill.setObjectName("StatusPill")
            row.addWidget(pill)
            count += 1
        if row is not None:
            row.addStretch(1)

    def _clear_layout(self, lay: QLayout) -> None:
        while lay.count():
            child = lay.takeAt(0)
            w = child.widget() if child else None
            if w is not None:
                w.deleteLater()


class _Scrim(QWidget):
    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Scrim")
        self.hide()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class DetailsDrawer(QFrame):
    close_requested = Signal()
    download_requested = Signal(str)
    cancel_requested = Signal(str)
    retry_requested = Signal(str)
    remove_requested = Signal(str)
    assign_role_requested = Signal(str, str)

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("DetailsDrawer")
        self.setFixedWidth(DRAWER_WIDTH)
        self.scrim = _Scrim(parent)
        self.scrim.clicked.connect(self.close_requested.emit)
        self.hide()

        self._entry: RegistryEntry | None = None
        self._fits = True
        self._state = "not_installed"
        self._error = ""
        self._last_progress: float | None = None
        self._theme: dict[str, str] | None = None
        self._roles: dict[str, str] = {}
        self._enabled_langs: tuple[str, ...] = ("en", "hi", "bn")
        self._tech_static: list[tuple[str, str, str]] = []

        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(self._on_anim_finished)
        self._closing = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._build_header(outer)
        self._scroll = QScrollArea()
        self._scroll.setObjectName("PageScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._body = QWidget()
        self._body.setObjectName("PageScrollContent")
        self._body_lay = QVBoxLayout(self._body)
        self._body_lay.setContentsMargins(20, 16, 20, 24)
        self._body_lay.setSpacing(12)
        self._scroll.setWidget(self._body)
        outer.addWidget(self._scroll, 1)

        self._build_body_widgets()

    def _build_header(self, outer: QVBoxLayout) -> None:
        head = QFrame()
        head.setObjectName("DrawerHeader")
        row = QHBoxLayout(head)
        row.setContentsMargins(20, 16, 16, 14)
        row.setSpacing(10)

        col = QVBoxLayout()
        col.setSpacing(2)
        self._title_lbl = QLabel("")
        self._title_lbl.setObjectName("PageTitle")
        self._title_lbl.setWordWrap(True)
        col.addWidget(self._title_lbl)
        self._dev_lbl = QLabel("")
        self._dev_lbl.setObjectName("Helper")
        col.addWidget(self._dev_lbl)
        row.addLayout(col, 1)

        self.close_btn = QPushButton()
        self.close_btn.setObjectName("IconButton")
        self.close_btn.setToolTip("Close details")
        self.close_btn.setAccessibleName("Close details")
        self.close_btn.clicked.connect(self.close_requested.emit)
        row.addWidget(self.close_btn, 0, Qt.AlignmentFlag.AlignTop)
        outer.addWidget(head)

    def _build_body_widgets(self) -> None:
        top_row = QHBoxLayout()
        top_row.setSpacing(6)
        self._state_badge = QLabel("")
        self._state_badge.setObjectName("StatusPill")
        top_row.addWidget(self._state_badge)
        self._ver_badge = QLabel("")
        self._ver_badge.setObjectName("StatusPill")
        top_row.addWidget(self._ver_badge)
        top_row.addStretch(1)

        self._dl_pct = QLabel("")
        self._dl_pct.setObjectName("Helper")
        top_row.addWidget(self._dl_pct)
        self._ring = ProgressRing(28, self)
        self._ring.hide()
        top_row.addWidget(self._ring)
        self._action_btn = QPushButton()
        self._action_btn.setObjectName("IconButton")
        self._action_btn.clicked.connect(self._on_action)
        top_row.addWidget(self._action_btn)
        self._delete_btn = QPushButton()
        self._delete_btn.setObjectName("IconButton")
        self._delete_btn.clicked.connect(self._on_delete)
        top_row.addWidget(self._delete_btn)
        self._body_lay.addLayout(top_row)

        self._err_lbl = QLabel("")
        self._err_lbl.setObjectName("ErrorLabel")
        self._err_lbl.setWordWrap(True)
        self._err_lbl.hide()
        self._body_lay.addWidget(self._err_lbl)

        self._desc_lbl = QLabel("")
        self._desc_lbl.setWordWrap(True)
        self._body_lay.addWidget(self._desc_lbl)

        facts = QHBoxLayout()
        facts.setSpacing(8)
        self._disk_val = self._fact_card(facts, "Disk")
        self._ram_val = self._fact_card(facts, "RAM")
        self._body_lay.addLayout(facts)

        self._use_hdr = QLabel("USE FOR")
        self._use_hdr.setObjectName("SectionHeader")
        self._body_lay.addWidget(self._use_hdr)

        use_row = QHBoxLayout()
        use_row.setSpacing(6)
        self._role_btns: dict[RoleName, QPushButton] = {}
        for role, label in _ROLE_LABELS:
            btn = QPushButton(label)
            btn.setObjectName("ControlButton")
            btn.clicked.connect(self._make_role_cb(role))
            use_row.addWidget(btn)
            self._role_btns[role] = btn
        use_row.addStretch(1)
        self._body_lay.addLayout(use_row)

        self._use_hint = QLabel("")
        self._use_hint.setObjectName("Helper")
        self._body_lay.addWidget(self._use_hint)

        self._lang_hdr = QLabel("LANGUAGES")
        self._lang_hdr.setObjectName("SectionHeader")
        self._body_lay.addWidget(self._lang_hdr)
        self._lang_chips = _ChipWrap(self)
        self._body_lay.addWidget(self._lang_chips)

        self._src_hdr = QLabel("SOURCE")
        self._src_hdr.setObjectName("SectionHeader")
        self._body_lay.addWidget(self._src_hdr)
        self._src_card = QFrame()
        self._src_card.setObjectName("Card")
        self._src_lay = QVBoxLayout(self._src_card)
        self._src_lay.setContentsMargins(12, 4, 12, 4)
        self._src_lay.setSpacing(0)
        self._body_lay.addWidget(self._src_card)

        self._tech_hdr = QLabel("TECHNICAL")
        self._tech_hdr.setObjectName("SectionHeader")
        self._body_lay.addWidget(self._tech_hdr)
        self._tech_card = QFrame()
        self._tech_card.setObjectName("Card")
        self._tech_lay = QVBoxLayout(self._tech_card)
        self._tech_lay.setContentsMargins(12, 4, 12, 4)
        self._tech_lay.setSpacing(0)
        self._body_lay.addWidget(self._tech_card)

        self._notes_hdr = QLabel("NOTES")
        self._notes_hdr.setObjectName("SectionHeader")
        self._body_lay.addWidget(self._notes_hdr)
        self._notes_lbl = QLabel("")
        self._notes_lbl.setWordWrap(True)
        self._body_lay.addWidget(self._notes_lbl)
        self._body_lay.addStretch(1)

    def _fact_card(self, parent_lay: QHBoxLayout, label: str) -> QLabel:
        card = QFrame()
        card.setObjectName("Card")
        col = QVBoxLayout(card)
        col.setContentsMargins(12, 10, 12, 10)
        col.setSpacing(2)
        small = QLabel(label)
        small.setObjectName("Helper")
        col.addWidget(small)
        val = QLabel("")
        val.setObjectName("SectionHeading")
        col.addWidget(val)
        parent_lay.addWidget(card, 1)
        return val

    def _make_role_cb(self, role: RoleName):
        return lambda: self._emit_role(role)

    def _emit_role(self, role: RoleName) -> None:
        if self._entry is not None:
            self.assign_role_requested.emit(role, self._entry.id)

    def refresh_icons(self, theme: dict[str, str] | None = None) -> None:
        if theme is not None:
            self._theme = theme
            self._ring.set_theme(theme)
        active_theme = self._theme or get_theme(settings.theme)
        self.close_btn.setIcon(svg_icon("close", active_theme["text"], 16))
        self.close_btn.setIconSize(QSize(16, 16))
        self._sync_action_icon()

    def open_entry(
        self,
        entry: RegistryEntry,
        *,
        fits: bool,
        state: str,
        error: str,
        roles: dict[str, str],
        enabled_languages: tuple[str, ...],
    ) -> None:
        same = self._entry is not None and self._entry.id == entry.id
        if not same:
            self._last_progress = None
        self._entry = entry
        self._fits = fits
        self._roles = dict(roles)
        self._enabled_langs = enabled_languages
        self._populate_static(entry)
        self.update_live_state(
            state, error=error, roles=roles, enabled_languages=enabled_languages
        )
        if not same:
            self._scroll.verticalScrollBar().setValue(0)
        self._animate_in()

    def close_drawer(self) -> None:
        if not self.isVisible():
            return
        self.scrim.hide()
        if settings.reduce_motion:
            self.hide()
            return
        self._closing = True
        parent = self.parentWidget()
        pw = parent.width() if parent else DRAWER_WIDTH
        ph = parent.height() if parent else 600
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(QRect(pw, 0, DRAWER_WIDTH, ph))
        self._anim.start()

    def sync_geometry(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self.scrim.setGeometry(0, 0, parent.width(), parent.height())
        if self.isVisible() and self._anim.state() != QPropertyAnimation.State.Running:
            self.setGeometry(
                parent.width() - DRAWER_WIDTH, 0, DRAWER_WIDTH, parent.height()
            )

    def _animate_in(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self._closing = False
        pw, ph = parent.width(), parent.height()
        self.scrim.setGeometry(0, 0, pw, ph)
        self.scrim.show()
        self.scrim.raise_()
        target = QRect(pw - DRAWER_WIDTH, 0, DRAWER_WIDTH, ph)
        if settings.reduce_motion:
            self.setGeometry(target)
            self.show()
            self.raise_()
            self.close_btn.setFocus()
            return
        self.setGeometry(QRect(pw, 0, DRAWER_WIDTH, ph))
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setStartValue(QRect(pw, 0, DRAWER_WIDTH, ph))
        self._anim.setEndValue(target)
        self._anim.start()
        self.close_btn.setFocus()

    def _on_anim_finished(self) -> None:
        if self._closing:
            self.hide()
            self._closing = False

    def _populate_static(self, entry: RegistryEntry) -> None:
        self._title_lbl.setText(entry.name)
        self._dev_lbl.setText(entry.vendor)
        self._desc_lbl.setText(entry.description)
        self._disk_val.setText(
            "Not checked"
            if entry.total_bytes <= 0
            else format_size_mb(entry.total_bytes)
        )
        self._ram_val.setText(
            "Not measured"
            if entry.est_ram_mb is None
            else format_ram_mb(entry.est_ram_mb)
        )

        has_langs = bool(entry.languages)
        self._lang_hdr.setVisible(has_langs)
        self._lang_chips.setVisible(has_langs)
        if has_langs:
            self._lang_chips.set_chips(entry.languages)

        dl_url = f"https://huggingface.co/{entry.source.repo}"
        orig_url = (
            f"https://huggingface.co/{entry.original_repo}"
            if entry.original_repo
            else ""
        )
        self._fill_kv(
            self._src_lay,
            [
                ("Developer", entry.vendor, ""),
                ("Publisher", entry.publisher, ""),
                ("Licence", entry.license, ""),
                ("Download", entry.source.repo, dl_url),
                ("Original model", entry.original_repo, orig_url),
                (
                    "Revision",
                    entry.source.revision[:12] if entry.source.revision else "",
                    "",
                ),
            ],
        )

        params = f"{entry.params_m:.0f}M" if entry.params_m > 0 else ""
        self._notes_hdr.setVisible(bool(entry.notes.strip()))
        self._notes_lbl.setVisible(bool(entry.notes.strip()))
        self._notes_lbl.setText(entry.notes)
        self._tech_static = [
            ("Runtime", entry.runtime_label or entry.backend, ""),
            ("Format", entry.format_label or entry.precision, ""),
            ("Parameters", params, ""),
        ]

    def update_live_state(
        self,
        state: str,
        *,
        error: str = "",
        roles: dict[str, str] | None = None,
        enabled_languages: tuple[str, ...] | None = None,
    ) -> None:
        if self._entry is None:
            return
        entry = self._entry
        prev_state = self._state
        self._state = state
        self._error = error
        if state not in ("downloading", "verifying") or prev_state not in (
            "downloading",
            "verifying",
        ):
            self._last_progress = None
        if roles is not None:
            self._roles = dict(roles)
        if enabled_languages is not None:
            self._enabled_langs = enabled_languages

        self._err_lbl.setVisible(bool(error) and state == "failed")
        self._err_lbl.setText(error)

        if entry.category == "component":
            self._state_badge.setText("Required component")
            self._state_badge.setProperty("state", "ok")
            self._ver_badge.hide()
        else:
            labels = {
                "installed": "Downloaded",
                "not_installed": "Not downloaded",
                "queued": "Queued",
                "downloading": "Downloading",
                "verifying": "Verifying",
                "failed": "Failed",
            }
            self._state_badge.setText(
                labels.get(state, state) if self._fits else "Not available"
            )
            self._state_badge.setProperty(
                "state",
                "ok"
                if state == "installed" and self._fits
                else "no"
                if not self._fits
                else "",
            )
            self._ver_badge.setText(
                "Verified" if entry.status == "verified" else "Experimental"
            )
            self._ver_badge.show()
        self._state_badge.style().unpolish(self._state_badge)
        self._state_badge.style().polish(self._state_badge)

        self._sync_action_icon()
        self._sync_use_for(entry, state)

        used_roles = [
            label for role, label in _ROLE_LABELS if self._roles.get(role) == entry.id
        ]
        self._fill_kv(
            self._tech_lay,
            [*self._tech_static, ("Used for", ", ".join(used_roles), "")],
        )

    def set_progress(self, done: int, total: int) -> None:
        frac = (done / total) if total > 0 else 0.0
        clamped = max(self._last_progress or 0.0, max(0.0, min(1.0, frac)))
        self._last_progress = clamped
        pct = min(100, max(0, round(clamped * 100)))
        self._dl_pct.setText(f"{pct}%")
        self._dl_pct.show()
        self._ring.show()
        self._ring.set_progress(clamped, True)

    def _sync_action_icon(self) -> None:
        if self._entry is None:
            return
        theme = self._theme or get_theme(settings.theme)
        fg = theme["text"]
        sz = QSize(16, 16)
        self.close_btn.setIcon(svg_icon("close", fg, 16))
        self.close_btn.setIconSize(sz)
        self._dl_pct.hide()
        self._ring.hide()
        self._ring.set_progress(None, False)
        self._action_btn.hide()
        self._delete_btn.hide()

        if not self._fits or (
            self._entry.category == "component" and self._state == "installed"
        ):
            return
        if self._state in ("queued", "downloading"):
            if self._state == "queued":
                self._dl_pct.setText("Queued")
                self._ring.set_progress(None, True)
            elif self._last_progress is not None:
                pct = min(100, max(0, round(self._last_progress * 100)))
                self._dl_pct.setText(f"{pct}%")
                self._ring.set_progress(self._last_progress, True)
            else:
                self._dl_pct.setText("0%")
                self._ring.set_progress(0.0, True)
            self._dl_pct.show()
            self._ring.show()
            self._action_btn.setIcon(svg_icon("cancel", fg, 16))
            self._action_btn.setToolTip("Cancel download")
            self._action_btn.show()
            return
        if self._state == "verifying":
            self._dl_pct.setText("Verifying")
            self._dl_pct.show()
            self._ring.show()
            self._ring.set_progress(None, True)
            return
        if self._state == "failed":
            self._action_btn.setIcon(svg_icon("retry", fg, 16))
            self._action_btn.setToolTip("Retry download")
            self._action_btn.show()
            self._delete_btn.setIcon(svg_icon("delete", fg, 16))
            self._delete_btn.setEnabled(True)
            self._delete_btn.show()
            return
        if self._state == "installed":
            in_use = any(self._roles.get(r) == self._entry.id for r, _ in _ROLE_LABELS)
            self._delete_btn.setIcon(svg_icon("delete", fg, 16))
            self._delete_btn.setEnabled(not in_use)
            self._delete_btn.setToolTip(
                "Choose another model first" if in_use else "Delete files"
            )
            self._delete_btn.show()
            return
        self._action_btn.setIcon(svg_icon("download", fg, 16))
        self._action_btn.setToolTip(
            "Open on Hugging Face" if self._entry.gated else "Download"
        )
        self._action_btn.show()

    def _sync_use_for(self, entry: RegistryEntry, state: str) -> None:
        is_comp = entry.category == "component"
        self._use_hdr.setVisible(not is_comp)
        for btn in self._role_btns.values():
            btn.setVisible(not is_comp)
        self._use_hint.setVisible(not is_comp)
        if is_comp:
            return
        installed = state == "installed" and self._fits
        for role, label in _ROLE_LABELS:
            btn = self._role_btns[role]
            ok, _reason = validate_role_assignment(role, entry, self._enabled_langs)
            btn.setVisible(ok)
            if not ok:
                continue
            selected = self._roles.get(role) == entry.id
            btn.setObjectName("PrimaryButton" if selected else "ControlButton")
            btn.setText(f"✓ {label}" if selected else label)
            btn.setEnabled(installed)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if not self._fits:
            self._use_hint.setText("This PC cannot run this model.")
        elif not installed:
            self._use_hint.setText("Download this model to select it.")
        else:
            self._use_hint.setText("")

    def _fill_kv(self, lay: QVBoxLayout, rows: Sequence[tuple[str, str, str]]) -> None:
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.deleteLater()
        for key, val, url in rows:
            if not val:
                continue
            row_w = QWidget()
            r = QHBoxLayout(row_w)
            r.setContentsMargins(0, 8, 0, 8)
            r.setSpacing(12)
            k_lbl = QLabel(key)
            k_lbl.setObjectName("Helper")
            r.addWidget(k_lbl)
            if url:
                v_btn = QPushButton(val)
                v_btn.setObjectName("SortHeader")
                v_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                v_btn.clicked.connect(
                    lambda _c=False, u=url: QDesktopServices.openUrl(QUrl(u))
                )
                r.addWidget(v_btn, 1, Qt.AlignmentFlag.AlignRight)
            else:
                v_lbl = QLabel(val)
                v_lbl.setWordWrap(True)
                v_lbl.setAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
                v_lbl.setSizePolicy(
                    QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
                )
                r.addWidget(v_lbl, 1)
            lay.addWidget(row_w)

    def _on_action(self) -> None:
        if self._entry is None:
            return
        if self._state in ("queued", "downloading"):
            self.cancel_requested.emit(self._entry.id)
        elif self._state == "failed":
            self.retry_requested.emit(self._entry.id)
        elif self._entry.gated:
            QDesktopServices.openUrl(QUrl(self._entry.info_url))
        else:
            self.download_requested.emit(self._entry.id)

    def _on_delete(self) -> None:
        if self._entry is None:
            return
        if self._state == "failed":
            self.remove_requested.emit(self._entry.id)
            return
        reply = QMessageBox.question(
            self,
            "Delete model files",
            f"Delete downloaded files for {self._entry.name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.remove_requested.emit(self._entry.id)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)
