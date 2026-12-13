from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QHideEvent, QKeyEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.roles import INDIAN_LANGUAGES
from models.download.storage import remove_model_files, resolve_model_dir
from models.registry import index_registry, load_registry
from schemas.hardware import HardwareInfo
from schemas.models import RegistryEntry
from system.hardware import detect_hardware, fits_pc
from ui.models.role_cards import RoleCardsRow
from ui.models.row_widget import ModelRowWidget
from ui.models.toast import ToastBanner

_FILTERS = ("All", "Installed", "English", "Indian", "Multilingual", "Verified")
_SORTS = ("Recommended", "Size", "RAM", "Name")


class _CollapsibleSection(QWidget):
    def __init__(
        self, title: str, *, collapsed: bool = False, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._base_title = title
        self._collapsed = collapsed
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 6, 0, 0)
        col.setSpacing(6)

        self._toggle_btn = QPushButton()
        self._toggle_btn.setObjectName("SidebarBtn")
        self._toggle_btn.clicked.connect(self._toggle)
        col.addWidget(self._toggle_btn, 0, Qt.AlignmentFlag.AlignLeft)

        self._body = QWidget()
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 0, 0, 0)
        self._body_layout.setSpacing(8)
        self._body.setVisible(not collapsed)
        col.addWidget(self._body)
        self._sync_label(0)

    def add_row(self, widget: QWidget) -> None:
        self._body_layout.addWidget(widget)

    def set_count(self, count: int) -> None:
        self.setVisible(count > 0)
        self._sync_label(count)

    def _toggle(self) -> None:
        self._collapsed = not self._collapsed
        self._body.setVisible(not self._collapsed)
        self._sync_label(self._body_layout.count())

    def _sync_label(self, count: int) -> None:
        arrow = ">" if self._collapsed else "v"
        self._toggle_btn.setText(f"{arrow} {self._base_title} ({count})")


class ModelsPage(QWidget):
    draft_changed = Signal()
    folder_change_requested = Signal(str)
    remove_model_requested = Signal(str)
    retry_model_requested = Signal(str)

    def __init__(
        self,
        downloader: Any,
        *,
        hardware: HardwareInfo | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._downloader = downloader
        self._entries = load_registry()
        self._by_id = index_registry(self._entries)
        self._hardware = hardware or detect_hardware()
        self._models_dir = Path.home() / ".cache" / "huggingface"
        self._roles: dict[str, str] = {
            "english": "whisper-small.en",
            "indian": "hima-asr-onnx-int8",
            "other": "",
        }
        self._enabled_langs: tuple[str, ...] = ("en", "hi", "bn")
        self._active_filter = "All"
        self._rows: dict[str, ModelRowWidget] = {}
        self._filter_btns: dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        self._build_header(root)
        self._build_controls(root)

        self._toast = ToastBanner(self)
        root.addWidget(self._toast)

        self._role_cards = RoleCardsRow(self)
        self._role_cards.role_changed.connect(self._on_role_changed)
        root.addWidget(self._role_cards)

        self._sec_downloaded = _CollapsibleSection("Downloaded")
        self._sec_available = _CollapsibleSection("Available")
        self._sec_unavailable = _CollapsibleSection("Not available on this PC")
        self._sec_components = _CollapsibleSection(
            "Required components", collapsed=True
        )
        for sec in (
            self._sec_downloaded,
            self._sec_available,
            self._sec_unavailable,
            self._sec_components,
        ):
            root.addWidget(sec)

        self._populate_rows()
        root.addStretch(1)
        self._setup_shortcuts()

    def _build_header(self, root: QVBoxLayout) -> None:
        top = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Models")
        title.setObjectName("PageTitle")
        title_col.addWidget(title)
        self._disk_lbl = QLabel("")
        self._disk_lbl.setObjectName("Helper")
        title_col.addWidget(self._disk_lbl)
        top.addLayout(title_col, 1)

        self._reduce_motion_cb = QCheckBox("Reduce motion")
        self._reduce_motion_cb.toggled.connect(lambda: self.draft_changed.emit())
        top.addWidget(self._reduce_motion_cb)

        self._folder_btn = QPushButton("Folder...")
        self._folder_btn.clicked.connect(self._browse_folder)
        top.addWidget(self._folder_btn)
        root.addLayout(top)

    def _build_controls(self, root: QVBoxLayout) -> None:
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search models (Ctrl+F or /)")
        self.search_input.textChanged.connect(self._apply_filters)
        self.search_input.installEventFilter(self)
        search_row.addWidget(self.search_input, 1)

        self.sort_combo = QComboBox()
        for name in _SORTS:
            self.sort_combo.addItem(f"Sort: {name}", name)
        self.sort_combo.currentIndexChanged.connect(self._apply_filters)
        search_row.addWidget(self.sort_combo)
        root.addLayout(search_row)

        chip_row = QHBoxLayout()
        chip_row.setSpacing(6)
        for chip in _FILTERS:
            btn = QPushButton(chip)
            btn.setCheckable(True)
            btn.setChecked(chip == "All")
            btn.clicked.connect(lambda _c=False, f=chip: self._set_filter(f))
            chip_row.addWidget(btn)
            self._filter_btns[chip] = btn
        chip_row.addStretch(1)
        root.addLayout(chip_row)

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+F"), self).activated.connect(self._focus_search)
        QShortcut(QKeySequence("/"), self).activated.connect(self._focus_search)

    def _focus_search(self) -> None:
        self.search_input.setFocus()
        self.search_input.selectAll()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.search_input and event.type() == QEvent.Type.KeyPress:
            assert isinstance(event, QKeyEvent)
            if event.key() == Qt.Key.Key_Escape:
                if self.search_input.text():
                    self.search_input.clear()
                else:
                    self.search_input.clearFocus()
                return True
        return super().eventFilter(watched, event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            visible = [r for r in self._rows.values() if r.isVisible()]
            focused = self.focusWidget()
            if isinstance(focused, ModelRowWidget) and focused in visible:
                idx = visible.index(focused)
                step = 1 if event.key() == Qt.Key.Key_Down else -1
                nxt = visible[(idx + step) % len(visible)]
                nxt.setFocus()
                event.accept()
                return
        super().keyPressEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        for row in self._rows.values():
            row._ring.set_progress(None, False)

    def has_active_timers(self) -> bool:
        return any(row.has_active_timer() for row in self._rows.values())

    def _populate_rows(self) -> None:
        for entry in self._entries:
            fits, reason = fits_pc(entry, self._hardware)
            row = ModelRowWidget(entry, fits=fits, fit_reason=reason, parent=self)
            row.download_requested.connect(self._on_download)
            row.cancel_requested.connect(self._on_cancel)
            row.retry_requested.connect(self._on_download)
            row.remove_requested.connect(self._on_remove)
            row.assign_role_requested.connect(self._on_role_changed)
            self._rows[entry.id] = row

    def _set_filter(self, chip: str) -> None:
        self._active_filter = chip
        for name, btn in self._filter_btns.items():
            btn.setChecked(name == chip)
        self._apply_filters()

    def _browse_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select models folder", str(self._models_dir)
        )
        if chosen:
            self.folder_change_requested.emit(chosen)

    def _on_download(self, model_id: str) -> None:
        entry = self._by_id.get(model_id)
        if entry is None:
            return
        self._downloader.enqueue(entry)
        self.refresh_status(None)

    def _on_cancel(self, model_id: str) -> None:
        self._downloader.cancel_model(model_id)
        self.refresh_status(None)

    def _on_remove(self, model_id: str) -> None:
        entry = self._by_id.get(model_id)
        if entry is None:
            return
        remove_model_files(self._models_dir, entry, self._protected_ids())
        self._toast.show_message(f"Removed {entry.name}.")
        self.refresh_status(None)

    def _on_role_changed(self, role: str, model_id: str) -> None:
        self._roles[role] = model_id
        self.draft_changed.emit()
        self._toast.show_message("Applies on next dictation.")
        self.refresh_status(None)

    def _protected_ids(self) -> set[str]:
        ids = {v for v in self._roles.values() if v}
        ids.update({"language-detector", "clear-studio", "clear-natural", "s1-mini"})
        return ids

    def _is_installed(self, entry: RegistryEntry) -> bool:
        return resolve_model_dir(self._models_dir, entry) is not None

    def _matches_filter(self, entry: RegistryEntry, query: str) -> bool:
        if query:
            hay = f"{entry.name} {entry.vendor} {entry.family} {entry.description} {' '.join(entry.languages)}".lower()
            if query not in hay:
                return False
        f = self._active_filter
        if f == "Installed":
            return self._is_installed(entry)
        if f == "English":
            return "en" in entry.languages
        if f == "Indian":
            return bool(set(entry.languages) & INDIAN_LANGUAGES)
        if f == "Multilingual":
            return len(entry.languages) > 1
        if f == "Verified":
            return entry.status == "verified"
        return True

    def _sort_entries(self, entries: list[RegistryEntry]) -> list[RegistryEntry]:
        mode = str(self.sort_combo.currentData() or "Recommended")
        if mode == "Size":
            return sorted(entries, key=lambda e: e.total_bytes)
        if mode == "RAM":
            return sorted(
                entries,
                key=lambda e: e.est_ram_mb if e.est_ram_mb is not None else 10**9,
            )
        if mode == "Name":
            return sorted(entries, key=lambda e: e.name.lower())
        return sorted(
            entries,
            key=lambda e: (
                0 if e.status == "verified" else 1,
                e.est_ram_mb if e.est_ram_mb is not None else 10**9,
            ),
        )

    def _apply_filters(self) -> None:
        query = self.search_input.text().strip().lower()
        dl_cnt = av_cnt = un_cnt = comp_cnt = 0
        for sec in (
            self._sec_downloaded,
            self._sec_available,
            self._sec_unavailable,
            self._sec_components,
        ):
            layout = sec._body_layout
            while layout.count():
                layout.takeAt(0)

        for entry in self._sort_entries(list(self._entries)):
            row = self._rows[entry.id]
            show = self._matches_filter(entry, query)
            row.setVisible(show)
            if not show:
                continue
            fits, _ = fits_pc(entry, self._hardware)
            if entry.category != "transcription":
                self._sec_components.add_row(row)
                comp_cnt += 1
            elif not fits:
                self._sec_unavailable.add_row(row)
                un_cnt += 1
            elif self._is_installed(entry):
                self._sec_downloaded.add_row(row)
                dl_cnt += 1
            else:
                self._sec_available.add_row(row)
                av_cnt += 1

        self._sec_downloaded.set_count(dl_cnt)
        self._sec_available.set_count(av_cnt)
        self._sec_unavailable.set_count(un_cnt)
        self._sec_components.set_count(comp_cnt)

    def load_draft(self, draft: dict[str, Any]) -> None:
        self._models_dir = Path(str(draft["models"]["dir"])).expanduser()
        self._roles = dict(draft.get("roles", self._roles))
        self._enabled_langs = tuple(draft.get("enabled_languages", ("en", "hi", "bn")))
        self._reduce_motion_cb.blockSignals(True)
        self._reduce_motion_cb.setChecked(
            bool(draft.get("ui", {}).get("reduce_motion", False))
        )
        self._reduce_motion_cb.blockSignals(False)
        self.refresh_status(draft)

    def collect_draft(self, draft: dict[str, Any]) -> None:
        draft["roles"] = dict(self._roles)
        draft.setdefault("ui", {})["reduce_motion"] = self._reduce_motion_cb.isChecked()

    def refresh_status(self, draft: dict[str, Any] | None) -> None:
        if draft is not None:
            self._models_dir = Path(str(draft["models"]["dir"])).expanduser()
        hw = detect_hardware(self._models_dir)
        self._hardware = hw
        self._disk_lbl.setText(
            f"{self._models_dir} | {hw.disk_free_mb / 1024:.1f} GB free | {hw.total_ram_mb / 1024:.1f} GB RAM"
        )
        installed_ids = {e.id for e in self._entries if self._is_installed(e)}
        protected = self._protected_ids()
        for entry in self._entries:
            state = self._downloader.state_of(entry)
            if state == "not_installed" and entry.id in installed_ids:
                state = "installed"
            err = self._downloader.error_of(entry.id)
            self._rows[entry.id].sync_state(
                state,
                error=err,
                protected=entry.id in protected,
                enabled_languages=self._enabled_langs,
            )
        self._role_cards.sync(
            self._roles,
            self._entries,
            installed_ids,
            self._enabled_langs,
        )
        self._apply_filters()

    def on_download_progress(
        self, model_id: str, done: int, total: int, speed: float, eta: int
    ) -> None:
        row = self._rows.get(model_id)
        if row is not None:
            row.set_progress(done, total, speed, eta)

    def on_overall_progress(self, done: int, total: int) -> None:
        del done, total

    def set_theme(self, theme: dict[str, str] | str) -> None:
        del theme
        self.update()

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        self.collect_draft(draft)

    def sync_from_draft(
        self, draft: dict[str, Any], val: Any = None
    ) -> tuple[bool, str, int]:
        del val
        self.load_draft(draft)
        return True, "", 0

    def on_download_state(self, model_id: str, state: str, message: str) -> None:
        if state == "installed":
            entry = self._by_id.get(model_id)
            name = entry.name if entry else model_id
            self._toast.show_message(f"{name} installed.")
        elif state == "failed":
            self._toast.show_message(message or f"{model_id} failed.")
        self.refresh_status(None)
