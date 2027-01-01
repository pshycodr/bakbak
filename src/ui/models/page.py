from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import (
    QFontMetrics,
    QHideEvent,
    QKeyEvent,
    QKeySequence,
    QResizeEvent,
    QShortcut,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.download.storage import remove_model_files, resolve_model_dir
from models.registry import index_registry, load_registry
from schemas.hardware import HardwareInfo
from schemas.models import RegistryEntry
from system.hardware import detect_hardware, fits_pc
from ui.models.details_drawer import DetailsDrawer
from ui.models.role_cards import RoleCardsRow
from ui.models.row_widget import (
    COL_ACTION_W,
    COL_ARROW_W,
    COL_DISK_W,
    COL_RAM_W,
    ModelRowWidget,
)
from ui.models.toast import ToastBanner
from ui.theme import get_theme


class _TableSection(QWidget):
    sort_requested = Signal(str)

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 10, 0, 0)
        col.setSpacing(6)

        self._title = QLabel(title)
        self._title.setObjectName("SectionHeader")
        col.addWidget(self._title)

        self._card = QFrame()
        self._card.setObjectName("Card")
        card_lay = QVBoxLayout(self._card)
        card_lay.setContentsMargins(0, 0, 0, 0)
        card_lay.setSpacing(0)

        hdr = QWidget()
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(12, 4, 10, 4)
        hdr_lay.setSpacing(8)

        m_lbl = QLabel("MODEL")
        m_lbl.setObjectName("TableHeader")
        hdr_lay.addWidget(m_lbl, 1)

        self._disk_btn = QPushButton("DISK ↕")
        self._disk_btn.setObjectName("SortHeader")
        self._disk_btn.setFixedWidth(COL_DISK_W)
        self._disk_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._disk_btn.clicked.connect(lambda: self.sort_requested.emit("disk"))
        hdr_lay.addWidget(self._disk_btn)

        self._ram_btn = QPushButton("RAM ↕")
        self._ram_btn.setObjectName("SortHeader")
        self._ram_btn.setFixedWidth(COL_RAM_W)
        self._ram_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._ram_btn.clicked.connect(lambda: self.sort_requested.emit("ram"))
        hdr_lay.addWidget(self._ram_btn)

        act_sp = QWidget()
        act_sp.setFixedWidth(COL_ACTION_W)
        hdr_lay.addWidget(act_sp)

        arr_sp = QWidget()
        arr_sp.setFixedWidth(COL_ARROW_W)
        hdr_lay.addWidget(arr_sp)

        card_lay.addWidget(hdr)

        self._rows_lay = QVBoxLayout()
        self._rows_lay.setContentsMargins(0, 0, 0, 0)
        self._rows_lay.setSpacing(0)
        card_lay.addLayout(self._rows_lay)
        col.addWidget(self._card)

    def clear_rows(self) -> None:
        while self._rows_lay.count():
            self._rows_lay.takeAt(0)

    def add_row(self, row: ModelRowWidget) -> None:
        self._rows_lay.addWidget(row)

    def sync_visibility(self) -> None:
        self.setVisible(self._rows_lay.count() > 0)

    def update_sort_headers(self, sort_key: str | None, sort_dir: int) -> None:
        arrow = "↑" if sort_dir > 0 else "↓"
        self._disk_btn.setText(f"DISK {arrow}" if sort_key == "disk" else "DISK ↕")
        self._ram_btn.setText(f"RAM {arrow}" if sort_key == "ram" else "RAM ↕")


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
        self._hardware_dir: Path | None = self._models_dir if hardware is None else None
        self._roles: dict[str, str] = {
            "english": "whisper-small.en",
            "indian": "hima-asr-onnx-int8",
            "other": "",
        }
        self._enabled_langs: tuple[str, ...] = ("en", "hi", "bn")
        self._sort_key: str | None = None
        self._sort_dir = 1
        self._open_id: str | None = None
        self._rows: dict[str, ModelRowWidget] = {}
        self._last_section_ids: dict[_TableSection, tuple[str, ...]] = {}
        self._max_done_by_id: dict[str, int] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(10)

        title = QLabel("Models")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        sub = QLabel("Choose a model for each language group.")
        sub.setObjectName("PageSubtitle")
        root.addWidget(sub)

        self._hw_lbl = QLabel("")
        self._hw_lbl.setObjectName("SettingHelper")
        root.addWidget(self._hw_lbl)

        self._toast = ToastBanner(self)
        root.addWidget(self._toast)

        self._role_cards = RoleCardsRow(self)
        self._role_cards.role_changed.connect(self._on_role_changed)
        root.addWidget(self._role_cards)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search models")
        self.search_input.setAccessibleName("Search models")
        self.search_input.textChanged.connect(self._apply_filters)
        self.search_input.installEventFilter(self)
        root.addWidget(self.search_input)

        self._sec_downloaded = _TableSection("DOWNLOADED", self)
        self._sec_available = _TableSection("AVAILABLE", self)
        self._sec_unavailable = _TableSection("NOT AVAILABLE ON THIS PC", self)
        self._sec_components = _TableSection("REQUIRED COMPONENTS", self)
        self._sections = (
            self._sec_downloaded,
            self._sec_available,
            self._sec_unavailable,
            self._sec_components,
        )
        for sec in self._sections:
            sec.sort_requested.connect(self._toggle_sort)
            root.addWidget(sec)

        self._empty_lbl = QLabel("No models match your search.")
        self._empty_lbl.setObjectName("SectionHeader")
        self._empty_lbl.hide()
        root.addWidget(self._empty_lbl)
        root.addStretch(1)

        self._populate_rows()
        self.drawer = DetailsDrawer(self)
        self.drawer.close_requested.connect(self._close_drawer)
        self.drawer.download_requested.connect(self._on_download)
        self.drawer.cancel_requested.connect(self._on_cancel)
        self.drawer.retry_requested.connect(self._on_download)
        self.drawer.remove_requested.connect(self._on_remove)
        self.drawer.assign_role_requested.connect(self._on_role_changed)
        self._setup_shortcuts()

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
        if event.key() == Qt.Key.Key_Escape and self._open_id is not None:
            self._close_drawer()
            event.accept()
            return
        super().keyPressEvent(event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._update_hw_line()
        self.drawer.sync_geometry()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        for row in self._rows.values():
            row._ring.set_progress(None, False)
        self.drawer._ring.set_progress(None, False)

    def has_active_timers(self) -> bool:
        return self.drawer._ring.has_active_timer() or any(
            row.has_active_timer() for row in self._rows.values()
        )

    def _populate_rows(self) -> None:
        for entry in self._entries:
            fits, reason = fits_pc(entry, self._hardware)
            row = ModelRowWidget(entry, fits=fits, fit_reason=reason, parent=self)
            row.open_requested.connect(self._open_drawer)
            row.download_requested.connect(self._on_download)
            row.cancel_requested.connect(self._on_cancel)
            row.retry_requested.connect(self._on_download)
            row.remove_requested.connect(self._on_remove)
            self._rows[entry.id] = row

    def _toggle_sort(self, key: str) -> None:
        if self._sort_key == key:
            self._sort_dir = -self._sort_dir
        else:
            self._sort_key = key
            self._sort_dir = 1
        for sec in self._sections:
            sec.update_sort_headers(self._sort_key, self._sort_dir)
        self._apply_filters()

    def _open_drawer(self, model_id: str) -> None:
        entry = self._by_id.get(model_id)
        if entry is None:
            return
        self._open_id = model_id
        for mid, row in self._rows.items():
            row.set_selected(mid == model_id)
        fits, _ = fits_pc(entry, self._hardware)
        state = self._effective_state(entry)
        self.drawer.open_entry(
            entry,
            fits=fits,
            state=state,
            error=self._downloader.error_of(entry.id),
            roles=self._roles,
            enabled_languages=self._enabled_langs,
        )

    def _close_drawer(self) -> None:
        prev_id = self._open_id
        self._open_id = None
        for row in self._rows.values():
            row.set_selected(False)
        self.drawer.close_drawer()
        if prev_id and prev_id in self._rows:
            self._rows[prev_id].arrow_btn.setFocus()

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
        remove_model_files(self._models_dir, entry, self._in_use_ids())
        if hasattr(self._downloader, "clear_state"):
            self._downloader.clear_state(model_id)
        self._toast.show_message(f"Removed {entry.name}.")
        self.refresh_status(None)

    def _on_role_changed(self, role: str, model_id: str) -> None:
        self._roles[role] = model_id
        self.draft_changed.emit()
        self.refresh_status(None)

    def _in_use_ids(self) -> set[str]:
        return {v for v in self._roles.values() if v}

    def _is_installed(self, entry: RegistryEntry) -> bool:
        return resolve_model_dir(self._models_dir, entry) is not None

    def _effective_state(self, entry: RegistryEntry) -> str:
        state = str(self._downloader.state_of(entry))
        if state == "not_installed" and self._is_installed(entry):
            return "installed"
        return state

    def _matches_search(self, entry: RegistryEntry, query: str) -> bool:
        if not query:
            return True
        hay = f"{entry.name} {entry.vendor} {' '.join(entry.languages)}".lower()
        return query in hay

    def _sorted_entries(self, entries: list[RegistryEntry]) -> list[RegistryEntry]:
        if self._sort_key is None:
            return entries

        def _val(e: RegistryEntry) -> tuple[int, int]:
            num = e.total_bytes if self._sort_key == "disk" else e.est_ram_mb
            if num is None or num <= 0:
                return (1, 0)
            return (0, num * self._sort_dir)

        return sorted(entries, key=_val)

    def _apply_filters(self) -> None:
        query = self.search_input.text().strip().lower()
        grouped: dict[_TableSection, list[ModelRowWidget]] = {
            sec: [] for sec in self._sections
        }

        matched = 0
        for entry in self._sorted_entries(list(self._entries)):
            row = self._rows[entry.id]
            show = self._matches_search(entry, query)
            row.setVisible(show)
            if not show:
                continue
            matched += 1
            fits, _ = fits_pc(entry, self._hardware)
            if entry.category != "transcription":
                grouped[self._sec_components].append(row)
            elif not fits:
                grouped[self._sec_unavailable].append(row)
            elif self._effective_state(entry) == "installed":
                grouped[self._sec_downloaded].append(row)
            else:
                grouped[self._sec_available].append(row)

        for sec in self._sections:
            rows = grouped[sec]
            row_ids = tuple(row.entry.id for row in rows)
            if self._last_section_ids.get(sec) != row_ids:
                sec.clear_rows()
                for row in rows:
                    sec.add_row(row)
                self._last_section_ids[sec] = row_ids
            sec.sync_visibility()
        self._empty_lbl.setVisible(matched == 0)

    def _update_hw_line(self) -> None:
        full_path = str(self._models_dir)
        prefix = (
            f"{self._hardware.disk_free_mb / 1024:.1f} GB free · "
            f"{self._hardware.total_ram_mb / 1024:.1f} GB RAM · "
        )
        avail = max(
            80,
            self.width()
            - 56
            - QFontMetrics(self._hw_lbl.font()).horizontalAdvance(prefix),
        )
        elided = QFontMetrics(self._hw_lbl.font()).elidedText(
            full_path, Qt.TextElideMode.ElideMiddle, avail
        )
        self._hw_lbl.setText(prefix + elided)
        self._hw_lbl.setToolTip(full_path)

    def load_draft(self, draft: dict[str, Any]) -> None:
        self._models_dir = Path(str(draft["models"]["dir"])).expanduser()
        self._roles = dict(draft.get("roles", self._roles))
        self._enabled_langs = tuple(draft.get("enabled_languages", ("en", "hi", "bn")))
        self.refresh_status(draft)

    def collect_draft(self, draft: dict[str, Any]) -> None:
        draft["roles"] = dict(self._roles)

    def write_to_draft(self, draft: dict[str, Any]) -> None:
        self.collect_draft(draft)

    def sync_from_draft(
        self, draft: dict[str, Any], val: Any = None
    ) -> tuple[bool, str, int]:
        del val
        self.load_draft(draft)
        return True, "", 0

    def set_theme(self, theme: dict[str, str] | str) -> None:
        resolved = theme if isinstance(theme, dict) else get_theme(theme)
        for row in self._rows.values():
            row.refresh_icons(resolved)
        self.drawer.refresh_icons(resolved)
        self.update()

    def refresh_status(self, draft: dict[str, Any] | None) -> None:
        if draft is not None:
            self._models_dir = Path(str(draft["models"]["dir"])).expanduser()
        if self._models_dir != self._hardware_dir:
            self._hardware = detect_hardware(self._models_dir)
            self._hardware_dir = self._models_dir
        self._update_hw_line()
        installed_ids: set[str] = set()
        in_use = self._in_use_ids()
        for entry in self._entries:
            state = self._effective_state(entry)
            if state == "installed":
                installed_ids.add(entry.id)
            self._rows[entry.id].sync_state(
                state,
                error=self._downloader.error_of(entry.id),
                in_use=entry.id in in_use,
            )
        self._role_cards.sync(
            self._roles,
            self._entries,
            installed_ids,
            self._enabled_langs,
        )
        self._apply_filters()
        if self._open_id and self._open_id in self._by_id:
            open_entry = self._by_id[self._open_id]
            self.drawer.update_live_state(
                self._effective_state(open_entry),
                error=self._downloader.error_of(open_entry.id),
                roles=self._roles,
                enabled_languages=self._enabled_langs,
            )

    def on_download_progress(
        self, model_id: str, done: int, total: int, speed: float, eta: int
    ) -> None:
        clamped_done = max(self._max_done_by_id.get(model_id, 0), done)
        self._max_done_by_id[model_id] = clamped_done
        row = self._rows.get(model_id)
        if row is not None:
            row.set_progress(clamped_done, total, speed, eta)
        if self._open_id == model_id:
            self.drawer.set_progress(clamped_done, total)

    def on_overall_progress(self, done: int, total: int) -> None:
        del done, total

    def on_download_state(self, model_id: str, state: str, message: str) -> None:
        if state in ("installed", "failed", "not_installed"):
            self._max_done_by_id.pop(model_id, None)
        if state == "installed":
            entry = self._by_id.get(model_id)
            self._toast.show_message(f"{entry.name if entry else model_id} installed.")
        elif state == "failed":
            self._toast.show_message(message or f"{model_id} failed.")
        self.refresh_status(None)
