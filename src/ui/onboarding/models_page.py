from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from schemas.models import RegistryEntry
from ui.onboarding.constants.models_page import (
    DEFAULT_EN_MODEL,
    DEFAULT_IN_MODEL,
    HIDDEN_MODEL_IDS,
)
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_CREAM,
    COLOR_INK,
    COLOR_MUTED,
    COLOR_WHITE,
)
from ui.onboarding.models_drawer import ModelDetailsDrawer
from ui.onboarding.models_modals import FormatterChoiceModal, HimaRequiredModal
from ui.onboarding.models_role_cards import ModelRoleCardsRow
from ui.onboarding.models_row import ModelSelectRow
from ui.onboarding.utils.fonts import body_font, display_font
from ui.onboarding.utils.formatting import format_size_mb_gb
from ui.onboarding.utils.model_helpers import (
    compute_role_picks,
    covers_english,
    covers_indic,
    language_name,
)
from ui.onboarding.widgets.chunky_button import ChunkyButton


class ModelsPage(QWidget):
    back_requested = Signal()
    skip_requested = Signal()
    proceed_requested = Signal(list, list, str, bool)

    def __init__(
        self,
        all_entries: list[RegistryEntry],
        *,
        reduce_motion: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self._by_id: dict[str, RegistryEntry] = {e.id: e for e in all_entries}
        self._visible_entries: list[RegistryEntry] = [
            e
            for e in all_entries
            if e.category == "transcription" and e.id not in HIDDEN_MODEL_IDS
        ]
        self._languages: list[str] = ["en", "hi", "bn"]
        self._models_dir = ""
        self._selected_ids: set[str] = set()
        self._filter = "all"
        self._search_text = ""
        self._sort_key: str | None = None
        self._sort_dir = 1
        self._row_widgets: dict[str, ModelSelectRow] = {}
        self._filter_btns: dict[str, QPushButton] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 20)
        root.setSpacing(12)

        title = QLabel("Pick your speech models", self)
        title.setFont(display_font(32, QFont.Weight.ExtraBold))
        title.setStyleSheet(f"color: {COLOR_INK};")
        root.addWidget(title)

        sub = QLabel(
            "We picked defaults for your languages. Select a row to toggle it, or open details with the arrow.",
            self,
        )
        sub.setFont(body_font(14, QFont.Weight.DemiBold))
        sub.setStyleSheet(f"color: {COLOR_MUTED};")
        root.addWidget(sub)

        self.role_cards = ModelRoleCardsRow(self)
        self.role_cards.remove_requested.connect(self._remove_model)
        root.addWidget(self.role_cards)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("Parakeet, Whisper, Hindi\u2026")
        self.search_input.setFont(body_font(13, QFont.Weight.DemiBold))
        self.search_input.setStyleSheet(
            f"""
            QLineEdit {{
                background: {COLOR_WHITE};
                color: {COLOR_INK};
                border: 2px solid rgba(6, 22, 42, 0.16);
                border-radius: 12px;
                padding: 7px 13px;
            }}
            QLineEdit:focus {{ border-color: {COLOR_INK}; }}
            """
        )
        self.search_input.textChanged.connect(self._on_search_changed)
        controls.addWidget(self.search_input, 1)

        for key, label in (("all", "All"), ("en", "English"), ("in", "Indian")):
            btn = QPushButton(label, self)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFont(body_font(12, QFont.Weight.Bold))
            btn.clicked.connect(lambda _c=False, k=key: self._set_filter(k))
            self._filter_btns[key] = btn
            controls.addWidget(btn)
        root.addLayout(controls)

        table_card = QFrame(self)
        table_card.setObjectName("ModelsTableCard")
        table_card.setStyleSheet(
            f"QFrame#ModelsTableCard {{ background: {COLOR_WHITE}; border: 2px solid rgba(6, 22, 42, 0.12); border-radius: 22px; }}"
        )
        tbl_lay = QVBoxLayout(table_card)
        tbl_lay.setContentsMargins(2, 2, 2, 2)
        tbl_lay.setSpacing(0)

        hdr = QFrame(table_card)
        hdr.setFixedHeight(34)
        hdr.setStyleSheet(
            "QFrame { background: #F2EEDF; border-bottom: 1.5px solid rgba(6, 22, 42, 0.10); border-top-left-radius: 20px; border-top-right-radius: 20px; }"
        )
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(16, 0, 14, 0)
        hdr_lay.setSpacing(8)
        m_lbl = QLabel("Model", hdr)
        m_lbl.setFont(body_font(11, QFont.Weight.Bold))
        m_lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        hdr_lay.addWidget(m_lbl, 1)
        self._disk_hdr = self._make_sort_btn("Disk", "disk", hdr)
        self._ram_hdr = self._make_sort_btn("RAM", "ram", hdr)
        hdr_lay.addWidget(self._disk_hdr)
        hdr_lay.addWidget(self._ram_hdr)
        use_lbl = QLabel("Use", hdr)
        use_lbl.setFixedWidth(46)
        use_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        use_lbl.setFont(body_font(11, QFont.Weight.Bold))
        use_lbl.setStyleSheet(f"color: {COLOR_MUTED}; border: none;")
        hdr_lay.addWidget(use_lbl)
        spacer = QWidget(hdr)
        spacer.setFixedWidth(30)
        hdr_lay.addWidget(spacer)
        tbl_lay.addWidget(hdr)

        self.list_scroll = QScrollArea(table_card)
        self.list_scroll.setWidgetResizable(True)
        self.list_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.list_scroll.setStyleSheet(
            f"QScrollArea {{ background: {COLOR_WHITE}; border: none; border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }}"
        )
        self._list_host = QWidget()
        self._list_host.setStyleSheet(f"background: {COLOR_WHITE};")
        self._list_lay = QVBoxLayout(self._list_host)
        self._list_lay.setContentsMargins(0, 0, 0, 0)
        self._list_lay.setSpacing(0)
        self.list_scroll.setWidget(self._list_host)
        tbl_lay.addWidget(self.list_scroll, 1)
        root.addWidget(table_card, 1)

        footer = QHBoxLayout()
        self.back_btn = ChunkyButton("Back", self, is_small=True)
        self.back_btn.clicked.connect(self.back_requested.emit)
        self.summary_lbl = QLabel(self)
        self.summary_lbl.setFont(body_font(13, QFont.Weight.DemiBold))
        self.summary_lbl.setStyleSheet(f"color: {COLOR_MUTED};")
        self.summary_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.download_btn = ChunkyButton("Download", self, is_green=True)
        self.download_btn.clicked.connect(self._on_download_clicked)
        footer.addWidget(self.back_btn)
        footer.addWidget(self.summary_lbl, 1)
        footer.addWidget(self.download_btn)
        root.addLayout(footer)

        self.drawer = ModelDetailsDrawer(self, reduce_motion=reduce_motion)
        self.drawer.toggle_requested.connect(self._toggle_model)

        self.hima_modal = HimaRequiredModal(self)
        self.hima_modal.dismissed.connect(self.hima_modal.hide)
        self.hima_modal.add_hima_clicked.connect(self._on_hima_added)
        self.hima_modal.continue_without_clicked.connect(self._on_hima_skipped)

        self.fmt_modal = FormatterChoiceModal(self)
        self.fmt_modal.dismissed.connect(self.fmt_modal.hide)
        self.fmt_modal.skip_clicked.connect(
            lambda: self._finish_selection(is_fmt=False)
        )
        self.fmt_modal.add_clicked.connect(lambda: self._finish_selection(is_fmt=True))

    def _make_sort_btn(self, label: str, key: str, parent: QWidget) -> QPushButton:
        btn = QPushButton(f"{label} \u2195", parent)
        btn.setFixedWidth(82)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFont(body_font(11, QFont.Weight.Bold))
        btn.setStyleSheet(
            f"QPushButton {{ color: {COLOR_MUTED}; border: none; background: transparent; text-align: right; }} "
            f"QPushButton:hover {{ color: {COLOR_INK}; }}"
        )
        btn.clicked.connect(lambda: self._toggle_sort(key))
        return btn

    def configure(self, languages: list[str], models_dir: str) -> None:
        self._languages = list(languages)
        self._models_dir = models_dir
        self._selected_ids = self._suggested_ids()
        self._filter = "all"
        self._search_text = ""
        self.search_input.setText("")
        self.drawer.close_drawer()
        self.hima_modal.hide()
        self.fmt_modal.hide()
        self._refresh()

    def _has_english(self) -> bool:
        return "en" in self._languages

    def _indic_codes(self) -> list[str]:
        return [code for code in self._languages if code != "en"]

    def _suggested_ids(self) -> set[str]:
        ids: set[str] = set()
        if self._indic_codes() and DEFAULT_IN_MODEL in self._by_id:
            ids.add(DEFAULT_IN_MODEL)
        if self._has_english() and DEFAULT_EN_MODEL in self._by_id:
            ids.add(DEFAULT_EN_MODEL)
        return ids

    def _default_component_entries(self) -> list[RegistryEntry]:
        out: list[RegistryEntry] = []
        if self._has_english() and self._indic_codes():
            det = self._by_id.get("language-detector")
            if det is not None:
                out.append(det)
        clear = self._by_id.get("clear-studio")
        if clear is not None:
            out.append(clear)
        return out

    def _selected_entries(self) -> list[RegistryEntry]:
        return [e for e in self._visible_entries if e.id in self._selected_ids]

    def _toggle_model(self, model_id: str) -> None:
        entry = self._by_id.get(model_id)
        if entry is None or entry.status == "unavailable":
            return
        if model_id in self._selected_ids:
            self._selected_ids.discard(model_id)
        else:
            self._selected_ids.add(model_id)
        self._refresh()

    def _remove_model(self, model_id: str) -> None:
        self._selected_ids.discard(model_id)
        self._refresh()

    def _set_filter(self, key: str) -> None:
        self._filter = key
        self._refresh()

    def _on_search_changed(self, text: str) -> None:
        self._search_text = text.strip().lower()
        self._refresh()

    def _toggle_sort(self, key: str) -> None:
        if self._sort_key == key:
            self._sort_dir = -self._sort_dir
        else:
            self._sort_key = key
            self._sort_dir = 1
        self._refresh()

    def _matches(self, entry: RegistryEntry) -> bool:
        if self._search_text:
            hay = f"{entry.name} {entry.vendor} {entry.id} {' '.join(entry.languages)}".lower()
            if self._search_text not in hay:
                return False
        if self._filter == "en":
            return covers_english(entry)
        if self._filter == "in":
            return covers_indic(entry)
        return True

    def _sorted(self, entries: list[RegistryEntry]) -> list[RegistryEntry]:
        if not self._sort_key:
            return entries
        key_fn = (
            (lambda e: e.total_bytes)
            if self._sort_key == "disk"
            else (lambda e: e.est_ram_mb if e.est_ram_mb else 999999)
        )
        return sorted(entries, key=key_fn, reverse=(self._sort_dir < 0))

    def _refresh(self) -> None:
        for key, btn in self._filter_btns.items():
            active = key == self._filter
            bg = COLOR_INK if active else COLOR_WHITE
            fg = COLOR_CREAM if active else COLOR_MUTED
            border = COLOR_INK if active else "rgba(6, 22, 42, 0.12)"
            btn.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: {fg}; border: 2px solid {border}; border-radius: 14px; padding: 6px 14px; }}"
            )

        selected = self._selected_entries()
        self.role_cards.set_picks(*compute_role_picks(selected))

        disk_arrow = (
            ("\u2191" if self._sort_dir > 0 else "\u2193")
            if self._sort_key == "disk"
            else "\u2195"
        )
        ram_arrow = (
            ("\u2191" if self._sort_dir > 0 else "\u2193")
            if self._sort_key == "ram"
            else "\u2195"
        )
        self._disk_hdr.setText(f"Disk {disk_arrow}")
        self._ram_hdr.setText(f"RAM {ram_arrow}")

        self._rebuild_rows()

        total_bytes = sum(e.total_bytes for e in selected) + sum(
            e.total_bytes for e in self._default_component_entries()
        )
        if selected:
            note = (
                "Includes detector and noise cleanup"
                if self._has_english() and self._indic_codes()
                else "Includes noise cleanup"
            )
            self.summary_lbl.setText(f"{len(selected)} selected \u00b7 {note}")
            self.download_btn.setEnabled(True)
            self.download_btn.set_green(is_green=True)
            self.download_btn.setText(
                f"Download now ({format_size_mb_gb(total_bytes)})"
            )
        else:
            self.summary_lbl.setText(
                "No models selected. You can download them later in Settings."
            )
            self.download_btn.setEnabled(True)
            self.download_btn.set_green(is_green=False)
            self.download_btn.setText("Download later")

        if self.drawer.is_open() and self.drawer._entry is not None:
            cur = self.drawer._entry
            self.drawer.update_entry(cur, is_selected=(cur.id in self._selected_ids))

    def _rebuild_rows(self) -> None:
        self._row_widgets.clear()
        while self._list_lay.count():
            item = self._list_lay.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

        sug = self._suggested_ids()
        filtered = [e for e in self._visible_entries if self._matches(e)]
        rec = self._sorted([e for e in filtered if e.id in sug])
        rest = self._sorted([e for e in filtered if e.id not in sug])

        if rec:
            self._add_section_header("Recommended for your languages")
            for entry in rec:
                self._add_row(entry)
        if rest:
            self._add_section_header("Other speech models")
            for entry in rest:
                self._add_row(entry)
        if not rec and not rest:
            empty = QLabel(
                f'No models match "{self._search_text}".'
                if self._search_text
                else "No models match this filter.",
                self._list_host,
            )
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setFont(body_font(14, QFont.Weight.Bold))
            empty.setStyleSheet(f"color: {COLOR_INK}; padding: 28px;")
            self._list_lay.addWidget(empty)
            clear_btn = ChunkyButton("Clear search", self._list_host, is_small=True)
            clear_btn.clicked.connect(self._clear_filters)
            self._list_lay.addWidget(clear_btn, 0, Qt.AlignmentFlag.AlignCenter)
        self._list_lay.addStretch(1)

    def _add_section_header(self, title: str) -> None:
        lbl = QLabel(title, self._list_host)
        lbl.setFixedHeight(32)
        lbl.setFont(body_font(11, QFont.Weight.Bold))
        lbl.setStyleSheet(
            f"color: {COLOR_MUTED}; background: {COLOR_CREAM}; padding-left: 16px; border-bottom: 1.5px solid rgba(6, 22, 42, 0.06);"
        )
        self._list_lay.addWidget(lbl)

    def _add_row(self, entry: RegistryEntry) -> None:
        row = ModelSelectRow(
            entry,
            is_selected=(entry.id in self._selected_ids),
            parent=self._list_host,
        )
        row.toggled.connect(self._toggle_model)
        row.details_requested.connect(self._open_drawer)
        self._list_lay.addWidget(row)
        self._row_widgets[entry.id] = row

    def _clear_filters(self) -> None:
        self._filter = "all"
        self._search_text = ""
        self.search_input.setText("")
        self._refresh()

    def _open_drawer(self, model_id: str) -> None:
        entry = self._by_id.get(model_id)
        if entry is not None:
            self.drawer.open_for(entry, is_selected=(model_id in self._selected_ids))

    def _on_download_clicked(self) -> None:
        if not self._selected_entries():
            self.skip_requested.emit()
            return
        if self._indic_codes() and DEFAULT_IN_MODEL not in self._selected_ids:
            names = [language_name(code) for code in self._indic_codes()]
            self.hima_modal.show_for_languages(names)
            return
        self._proceed_after_hima_check()

    def _on_hima_added(self) -> None:
        self._selected_ids.add(DEFAULT_IN_MODEL)
        self.hima_modal.hide()
        self._refresh()
        self._proceed_after_hima_check()

    def _on_hima_skipped(self) -> None:
        self._languages = [code for code in self._languages if code == "en"]
        self.hima_modal.hide()
        if not self._languages:
            self.back_requested.emit()
            return
        self._refresh()
        self._proceed_after_hima_check()

    def _proceed_after_hima_check(self) -> None:
        if self._has_english():
            self.fmt_modal.show()
            self.fmt_modal.raise_()
            return
        self._finish_selection(is_fmt=False)

    def _finish_selection(self, *, is_fmt: bool) -> None:
        self.fmt_modal.hide()
        entries = [*self._selected_entries(), *self._default_component_entries()]
        if is_fmt:
            s1 = self._by_id.get("s1-mini")
            if s1 is not None:
                entries.append(s1)
        self.proceed_requested.emit(entries, self._languages, self._models_dir, is_fmt)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            if self.hima_modal.isVisible():
                self.hima_modal.hide()
                event.accept()
                return
            if self.fmt_modal.isVisible():
                self.fmt_modal.hide()
                event.accept()
                return
            if self.drawer.is_open():
                self.drawer.close_drawer()
                event.accept()
                return
        super().keyPressEvent(event)
