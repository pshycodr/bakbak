from PySide6.QtCore import QSize, Qt, QUrl, Signal
from PySide6.QtGui import (
    QDesktopServices,
    QFontMetrics,
    QKeyEvent,
    QMouseEvent,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from constants.settings import settings
from schemas.models import RegistryEntry
from ui.models.helpers import format_ram_mb, format_size_mb, short_languages
from ui.models.progress_ring import ProgressRing
from ui.theme import get_theme, svg_icon

COL_DISK_W = 84
COL_RAM_W = 84
COL_ACTION_W = 104
COL_ARROW_W = 52


class _ElidedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._full = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def set_full_text(self, text: str) -> None:
        self._full = text
        self._apply_elide()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._apply_elide()

    def _apply_elide(self) -> None:
        fm = QFontMetrics(self.font())
        elided = fm.elidedText(
            self._full, Qt.TextElideMode.ElideRight, max(20, self.width())
        )
        super().setText(elided)


class ModelRowWidget(QFrame):
    open_requested = Signal(str)
    download_requested = Signal(str)
    cancel_requested = Signal(str)
    retry_requested = Signal(str)
    remove_requested = Signal(str)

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
        self._in_use = False
        self._error = ""
        self._last_progress: float | None = None
        self._theme: dict[str, str] | None = None

        self.setObjectName("TableRow")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(entry.name)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 10, 10, 10)
        row.setSpacing(8)

        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        title_line = QHBoxLayout()
        title_line.setSpacing(6)
        self._name_lbl = _ElidedLabel(entry.name)
        self._name_lbl.setObjectName("SectionHeading")
        title_line.addWidget(self._name_lbl, 1)

        self._in_use_badge = QLabel("In use")
        self._in_use_badge.setObjectName("StatusPill")
        self._in_use_badge.setProperty("state", "installed")
        self._in_use_badge.hide()
        title_line.addWidget(self._in_use_badge)

        self._exp_badge = QLabel("Experimental")
        self._exp_badge.setObjectName("StatusPill")
        self._exp_badge.setVisible(
            entry.category != "component" and entry.status != "verified" and fits
        )
        title_line.addWidget(self._exp_badge)
        name_col.addLayout(title_line)

        self._sub_lbl = _ElidedLabel(short_languages(entry))
        self._sub_lbl.setObjectName("Helper")
        name_col.addWidget(self._sub_lbl)
        row.addLayout(name_col, 1)

        self._disk_lbl = QLabel(format_size_mb(entry.total_bytes))
        self._disk_lbl.setFixedWidth(COL_DISK_W)
        row.addWidget(self._disk_lbl)

        self._ram_lbl = QLabel(format_ram_mb(entry.est_ram_mb))
        self._ram_lbl.setFixedWidth(COL_RAM_W)
        row.addWidget(self._ram_lbl)

        self._action_box = QWidget()
        self._action_box.setFixedWidth(COL_ACTION_W)
        act_lay = QHBoxLayout(self._action_box)
        act_lay.setContentsMargins(0, 0, 0, 0)
        act_lay.setSpacing(6)
        act_lay.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        self._status_pill = QLabel("")
        self._status_pill.setObjectName("StatusPill")
        self._status_pill.hide()
        act_lay.addWidget(self._status_pill)

        self._pct_lbl = QLabel("")
        self._pct_lbl.setObjectName("Helper")
        self._pct_lbl.hide()
        act_lay.addWidget(self._pct_lbl)

        self._ring_host = QWidget()
        self._ring_host.setFixedSize(36, 36)
        ring_stack = QStackedLayout(self._ring_host)
        ring_stack.setStackingMode(QStackedLayout.StackingMode.StackAll)
        self._ring = ProgressRing(36, self._ring_host)
        ring_stack.addWidget(self._ring)
        self._cancel_btn = QPushButton()
        self._cancel_btn.setObjectName("IconButtonFlat")
        self._cancel_btn.setToolTip("Cancel download")
        self._cancel_btn.clicked.connect(
            lambda: self.cancel_requested.emit(self.entry.id)
        )
        ring_stack.addWidget(self._cancel_btn)
        self._cancel_btn.raise_()
        self._ring_host.hide()
        act_lay.addWidget(self._ring_host)

        self._download_btn = QPushButton()
        self._download_btn.setObjectName("IconButton")
        self._download_btn.setToolTip(f"Download {entry.name}")
        self._download_btn.clicked.connect(self._on_download_or_hf)
        act_lay.addWidget(self._download_btn)

        self._retry_btn = QPushButton()
        self._retry_btn.setObjectName("IconButton")
        self._retry_btn.setToolTip(f"Retry {entry.name}")
        self._retry_btn.clicked.connect(
            lambda: self.retry_requested.emit(self.entry.id)
        )
        act_lay.addWidget(self._retry_btn)

        self._delete_btn = QPushButton()
        self._delete_btn.setObjectName("IconButton")
        self._delete_btn.clicked.connect(self._on_delete)
        act_lay.addWidget(self._delete_btn)
        row.addWidget(self._action_box)

        arrow_wrap = QWidget()
        arrow_wrap.setFixedWidth(COL_ARROW_W)
        arrow_lay = QHBoxLayout(arrow_wrap)
        arrow_lay.setContentsMargins(0, 0, 0, 0)
        arrow_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.arrow_btn = QPushButton()
        self.arrow_btn.setObjectName("IconButtonFlat")
        self.arrow_btn.setToolTip(f"Details for {entry.name}")
        self.arrow_btn.clicked.connect(lambda: self.open_requested.emit(self.entry.id))
        arrow_lay.addWidget(self.arrow_btn)
        row.addWidget(arrow_wrap)

        self.refresh_icons()

    def refresh_icons(self, theme: dict[str, str] | None = None) -> None:
        if theme is not None:
            self._theme = theme
            self._ring.set_theme(theme)
        active_theme = self._theme or get_theme(settings.theme)
        fg = active_theme["text"]
        sz = QSize(16, 16)
        for btn, name in (
            (self._download_btn, "download"),
            (self._cancel_btn, "cancel"),
            (self._retry_btn, "retry"),
            (self._delete_btn, "delete"),
            (self.arrow_btn, "arrow"),
        ):
            btn.setIcon(svg_icon(name, fg, 16))
            btn.setIconSize(sz)

    def has_active_timer(self) -> bool:
        return self._ring.has_active_timer()

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", "true" if selected else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if isinstance(child, QPushButton) and child is not self.arrow_btn:
                return
            self.open_requested.emit(self.entry.id)
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.open_requested.emit(self.entry.id)
            event.accept()
            return
        super().keyPressEvent(event)

    def sync_state(
        self,
        state: str,
        *,
        error: str = "",
        in_use: bool = False,
    ) -> None:
        prev_state = self._state
        self._state = state
        self._in_use = in_use
        self._error = error
        if state not in ("downloading", "verifying") or prev_state not in (
            "downloading",
            "verifying",
        ):
            self._last_progress = None
        self._in_use_badge.setVisible(in_use and self.entry.category != "component")

        for w in (
            self._status_pill,
            self._pct_lbl,
            self._ring_host,
            self._download_btn,
            self._retry_btn,
            self._delete_btn,
        ):
            w.hide()

        if not self._fits:
            self._ring.set_progress(None, False)
            self._status_pill.setText("Not available")
            self._status_pill.setProperty("state", "no")
            self._status_pill.setToolTip(self._fit_reason or "Unavailable on this PC")
            self._repolish(self._status_pill)
            self._status_pill.show()
            return

        if state in ("queued", "downloading"):
            if state == "queued":
                self._pct_lbl.setText("Queued")
                self._ring.set_progress(None, True)
            elif self._last_progress is not None:
                pct = min(100, max(0, round(self._last_progress * 100)))
                self._pct_lbl.setText(f"{pct}%")
                self._ring.set_progress(self._last_progress, True)
            else:
                self._pct_lbl.setText("0%")
                self._ring.set_progress(0.0, True)
            self._pct_lbl.show()
            self._ring_host.show()
            self._cancel_btn.show()
            return

        if state == "verifying":
            self._pct_lbl.setText("Verifying")
            self._pct_lbl.show()
            self._ring_host.show()
            self._cancel_btn.hide()
            self._ring.set_progress(None, True)
            return

        self._ring.set_progress(None, False)

        if state == "failed":
            self._retry_btn.setToolTip(error or f"Retry {self.entry.name}")
            self._retry_btn.show()
            self._delete_btn.setEnabled(True)
            self._delete_btn.setToolTip(error or f"Delete {self.entry.name}")
            self._delete_btn.show()
            return

        if state == "installed":
            if self.entry.category == "component":
                self._status_pill.setText("Ready")
                self._status_pill.setProperty("state", "ok")
                self._repolish(self._status_pill)
                self._status_pill.show()
                return
            self._delete_btn.setEnabled(not in_use)
            self._delete_btn.setToolTip(
                "Choose another model first" if in_use else f"Delete {self.entry.name}"
            )
            self._delete_btn.show()
            return

        if self.entry.gated:
            self._download_btn.setToolTip("Open on Hugging Face")
        else:
            self._download_btn.setToolTip(f"Download {self.entry.name}")
        self._download_btn.show()

    def set_progress(self, done: int, total: int, speed_bps: float, eta: int) -> None:
        del speed_bps, eta
        frac = (done / total) if total > 0 else 0.0
        clamped = max(self._last_progress or 0.0, max(0.0, min(1.0, frac)))
        self._last_progress = clamped
        pct = min(100, max(0, round(clamped * 100)))
        self._pct_lbl.setText(f"{pct}%")
        self._pct_lbl.show()
        self._ring_host.show()
        self._cancel_btn.show()
        self._ring.set_progress(clamped, True)

    def _repolish(self, widget: QWidget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def _on_download_or_hf(self) -> None:
        if self.entry.gated:
            QDesktopServices.openUrl(QUrl(self.entry.info_url))
            return
        self.download_requested.emit(self.entry.id)

    def _on_delete(self) -> None:
        if self._in_use:
            return
        if self._state == "failed":
            self.remove_requested.emit(self.entry.id)
            return
        reply = QMessageBox.question(
            self,
            "Delete model files",
            f"Delete downloaded files for {self.entry.name}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.remove_requested.emit(self.entry.id)
