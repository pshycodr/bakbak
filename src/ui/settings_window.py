import json
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEasingCurve, QEvent, QPropertyAnimation, QRect, Qt, QTimer
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QCursor,
    QGuiApplication,
    QPalette,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from constants.settings import settings
from constants.validation import ConfigValidation, validate_config
from models.catalog import format_bytes, move_models
from models.download import DownloadManager, remove_model_files, resolve_model_dir
from models.registry import load_registry, resolve_registry_entry
from schemas.models import RegistryEntry
from system.update_checker import UpdateChecker
from ui.about_page import AboutPage
from ui.general_page import GeneralPage
from ui.labs import LabsPage
from ui.languages_page import LanguagesPage
from ui.models import ModelsPage
from ui.pipeline_page import PipelinePage
from ui.setup_wizard import SetupWizard
from ui.theme import app_icon, build_stylesheet, get_theme, logo_pixmap, svg_icon
from ui.update_banner import UpdateBanner
from ui.widgets import AnimatedStackedWidget


class SettingsWindow(QMainWindow):
    """Multi-page settings window and first-run wizard for BakBak."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("BakBak Settings")
        self.setWindowIcon(app_icon())
        self.setWindowFlags(Qt.WindowType.Window)
        self.resize(960, 680)
        self.setMinimumSize(780, 560)
        self._centered = False
        self._quit_requested = False

        self._downloader = DownloadManager(self)
        self._downloader.set_models_dir(settings.models_dir)
        self._draft: dict[str, Any] = settings.snapshot()
        self._theme_mode: str = settings.theme
        self._nav_buttons: list[tuple[str, QPushButton]] = []
        self._pending_folder_move: tuple[Path, Path] | None = None
        self._saved_note_active = False

        self._outer_stack = QStackedWidget()
        self.setCentralWidget(self._outer_stack)

        self._wizard = SetupWizard(self._downloader)
        self._wizard.completed.connect(self._on_wizard_completed)

        self._main_root = QWidget()
        self._main_root.setObjectName("SettingsRoot")
        main_layout = QHBoxLayout(self._main_root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.update_banner = UpdateBanner()
        self._sidebar = self._build_sidebar()
        main_layout.addWidget(self._sidebar)

        right = QWidget()
        right_col = QVBoxLayout(right)
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        self._update_checker = UpdateChecker(self)
        self._update_checker.update_available.connect(self.update_banner.show_update)

        self._pages = AnimatedStackedWidget()
        self.general_page = GeneralPage()
        self.languages_page = LanguagesPage()
        self.models_page = ModelsPage(self._downloader)
        self.pipeline_page = PipelinePage()
        self.labs_page = LabsPage()
        self.about_page = AboutPage()

        self._pages.addWidget(self._wrap_scroll(self.general_page))
        self._pages.addWidget(self._wrap_scroll(self.languages_page))
        self._pages.addWidget(self._wrap_scroll(self.models_page))
        self._pages.addWidget(self._wrap_scroll(self.pipeline_page))
        self._pages.addWidget(self._wrap_scroll(self.labs_page))
        self._pages.addWidget(self._wrap_scroll(self.about_page))
        right_col.addWidget(self._pages, 1)

        right_col.addWidget(self._build_footer())
        main_layout.addWidget(right, 1)

        self._outer_stack.addWidget(self._main_root)
        self._outer_stack.addWidget(self._wizard)

        self._use_top_bar = sys.platform.startswith("linux")
        self._top_bar_height = 38
        self._top_bar_visible = False
        self._top_bar: QFrame | None = None
        self._top_close_btn: QPushButton | None = None
        self._top_anim: QPropertyAnimation | None = None
        self._top_hide_timer: QTimer | None = None
        if self._use_top_bar:
            self._top_bar = self._build_top_bar()
            self._top_bar.setGeometry(
                0, -self._top_bar_height, self.width(), self._top_bar_height
            )
            self._top_anim = QPropertyAnimation(self._top_bar, b"geometry", self)
            self._top_anim.setDuration(140)
            self._top_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._top_hide_timer = QTimer(self)
            self._top_hide_timer.setSingleShot(True)
            self._top_hide_timer.setInterval(220)
            self._top_hide_timer.timeout.connect(self._hide_top_bar)
            app = QGuiApplication.instance()
            if app is not None:
                app.installEventFilter(self)

        self._connect_signals()
        self._select_page(0)
        self.apply_theme(self._theme_mode)
        self.sync_from_settings()

    def _connect_signals(self) -> None:
        self.general_page.draft_changed.connect(lambda: self._on_page_edited("general"))
        self.general_page.theme_changed.connect(self.apply_theme)
        self.general_page.reset_requested.connect(self._reset_defaults)
        self.general_page.setup_wizard_requested.connect(self._open_setup_wizard)
        self.languages_page.draft_changed.connect(
            lambda: self._on_page_edited("languages")
        )
        self.models_page.draft_changed.connect(lambda: self._on_page_edited("models"))
        self.pipeline_page.draft_changed.connect(
            lambda: self._on_page_edited("pipeline")
        )
        self.labs_page.draft_changed.connect(lambda: self._on_page_edited("labs"))

        self.models_page.folder_change_requested.connect(self._on_folder_requested)
        self.models_page.remove_model_requested.connect(self._on_remove_model)
        self.models_page.retry_model_requested.connect(self._on_retry_model)

        self._downloader.progress.connect(self.models_page.on_download_progress)
        self._downloader.state_changed.connect(self._on_download_state)
        self._downloader.overall_progress.connect(self.models_page.on_overall_progress)
        self._downloader.finished.connect(self._on_downloads_finished)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(236)
        col = QVBoxLayout(sidebar)
        col.setContentsMargins(16, 20, 16, 20)
        col.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(10)
        logo = QLabel()
        pix = logo_pixmap(36)
        if not pix.isNull():
            logo.setPixmap(pix)
        logo.setFixedSize(36, 36)
        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        brand = QLabel("BakBak")
        brand.setObjectName("AppTitle")
        sub = QLabel("Voice dictation")
        sub.setObjectName("AppSubtitle")
        brand_col.addWidget(brand)
        brand_col.addWidget(sub)
        head.addWidget(logo)
        head.addLayout(brand_col, 1)
        col.addLayout(head)
        col.addSpacing(12)

        for idx, (icon_name, label) in enumerate(
            [
                ("general", "General"),
                ("languages", "Languages"),
                ("models", "Models"),
                ("pipeline", "Pipeline"),
                ("labs", "Labs"),
                ("about", "About"),
            ]
        ):
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, i=idx: self._select_page(i))
            col.addWidget(btn)
            self._nav_buttons.append((icon_name, btn))

        col.addStretch(1)
        col.addWidget(self.update_banner)
        return sidebar

    def _build_top_bar(self) -> QFrame:
        bar = QFrame(self)
        bar.setObjectName("TopCloseBar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(16, 4, 12, 4)
        row.setSpacing(8)

        title = QLabel("BakBak Settings")
        title.setObjectName("MutedNote")
        row.addWidget(title)
        row.addStretch(1)

        self._top_close_btn = QPushButton("Close")
        self._top_close_btn.setObjectName("TopCloseButton")
        self._top_close_btn.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._top_close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._top_close_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._top_close_btn.clicked.connect(self.close)
        row.addWidget(self._top_close_btn)
        bar.raise_()
        return bar

    def _show_top_bar(self) -> None:
        if (
            self._top_bar is None
            or self._top_anim is None
            or self._top_hide_timer is None
        ):
            return
        self._top_hide_timer.stop()
        if self._top_bar_visible:
            return
        self._top_bar_visible = True
        self._top_bar.raise_()
        self._top_anim.stop()
        self._top_anim.setStartValue(self._top_bar.geometry())
        self._top_anim.setEndValue(QRect(0, 0, self.width(), self._top_bar_height))
        self._top_anim.start()

    def _hide_top_bar(self) -> None:
        if self._top_bar is None or self._top_anim is None:
            return
        if not self._top_bar_visible:
            return
        self._top_bar_visible = False
        self._top_anim.stop()
        self._top_anim.setStartValue(self._top_bar.geometry())
        self._top_anim.setEndValue(
            QRect(0, -self._top_bar_height, self.width(), self._top_bar_height)
        )
        self._top_anim.start()

    def eventFilter(self, obj, event) -> bool:
        if not self._use_top_bar or self._top_hide_timer is None or event is None:
            return super().eventFilter(obj, event)
        if self.isVisible() and event.type() in (
            QEvent.Type.MouseMove,
            QEvent.Type.HoverMove,
        ):
            pos = self.mapFromGlobal(QCursor.pos())
            inside_x = 0 <= pos.x() <= self.width()
            if inside_x and 0 <= pos.y() <= 18:
                self._show_top_bar()
            elif self._top_bar_visible and (
                not inside_x or pos.y() < 0 or pos.y() > self._top_bar_height + 8
            ):
                if not self._top_hide_timer.isActive():
                    self._top_hide_timer.start()
            elif (
                self._top_bar_visible
                and inside_x
                and 0 <= pos.y() <= self._top_bar_height + 8
            ):
                self._top_hide_timer.stop()
        elif (
            event.type() == QEvent.Type.Leave
            and obj is self
            and self._top_bar_visible
            and not self._top_hide_timer.isActive()
        ):
            self._top_hide_timer.start()
        return super().eventFilter(obj, event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._top_bar is not None:
            y = 0 if self._top_bar_visible else -self._top_bar_height
            self._top_bar.setGeometry(0, y, self.width(), self._top_bar_height)

    def _build_footer(self) -> QFrame:
        footer = QFrame()
        footer.setObjectName("FooterBar")
        row = QHBoxLayout(footer)
        row.setContentsMargins(24, 12, 24, 12)
        row.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(2)
        self.footer_status = QLabel()
        self.footer_status.setObjectName("MutedNote")
        self.footer_download = QLabel()
        self.footer_download.setObjectName("StatusNote")
        self.footer_download.hide()
        left.addWidget(self.footer_status)
        left.addWidget(self.footer_download)

        self.discard_btn = QPushButton("Discard")
        self.discard_btn.setObjectName("ControlButton")
        self.discard_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.discard_btn.clicked.connect(self._discard_changes)

        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.save_btn.clicked.connect(self._save_changes)

        row.addLayout(left, 1)
        row.addWidget(self.discard_btn)
        row.addWidget(self.save_btn)
        return footer

    @staticmethod
    def _wrap_scroll(page: QWidget) -> QScrollArea:
        page.setObjectName("PageScrollContent")
        page.setAutoFillBackground(True)
        scroll = QScrollArea()
        scroll.setObjectName("PageScroll")
        scroll.viewport().setObjectName("PageScrollViewport")
        scroll.viewport().setAutoFillBackground(True)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        return scroll

    def allow_close(self) -> None:
        self._quit_requested = True

    def open_models_page(self) -> None:
        if settings.setup_completed:
            self._outer_stack.setCurrentIndex(0)
            self._select_page(2)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._centered:
            self._centered = True
            screen = QGuiApplication.screenAt(QCursor.pos())
            if screen is None:
                screen = QGuiApplication.primaryScreen()
            if screen is not None:
                geo = screen.availableGeometry()
                self.move(
                    geo.center().x() - self.width() // 2,
                    geo.center().y() - self.height() // 2,
                )
        self._update_checker.check_if_due()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._quit_requested:
            self._downloader.cancel_all()
            self._downloader.wait(2000)
            super().closeEvent(event)
            return
        if not settings.setup_completed:
            self._downloader.cancel_all()
            self._downloader.wait(1000)
        event.ignore()
        self.hide()

    def apply_theme(self, mode: str | None = None) -> None:
        self._theme_mode = mode or settings.theme
        theme = get_theme(self._theme_mode)
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.Window, QColor(theme["bg"]))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(theme["text"]))
        pal.setColor(QPalette.ColorRole.Link, QColor(theme["accent"]))
        self.setPalette(pal)
        app = QGuiApplication.instance()
        if isinstance(app, QGuiApplication):
            app.setPalette(pal)
        self.setStyleSheet(build_stylesheet(theme))
        if self._top_close_btn is not None:
            self._top_close_btn.setIcon(svg_icon("close", theme["text"], 15))
        for icon_name, btn in self._nav_buttons:
            active = bool(btn.property("active"))
            btn.setIcon(
                svg_icon(icon_name, theme["accent"] if active else theme["muted"], 20)
            )
        self.models_page.set_theme(theme)
        self.pipeline_page.set_theme(theme)
        self.labs_page.set_theme(theme)
        self.general_page.set_theme(theme)
        self.about_page.set_theme(theme)
        self.update_banner.set_theme(theme)
        self._wizard.set_theme(theme)

    def _select_page(self, index: int) -> None:
        if index == 4:
            self.labs_page.refresh_pipeline_context(self._draft)
        self._pages.setCurrentIndex(index)
        theme = get_theme(self._theme_mode)
        for idx, (icon_name, btn) in enumerate(self._nav_buttons):
            active = idx == index
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.setIcon(
                svg_icon(icon_name, theme["accent"] if active else theme["muted"], 20)
            )

    def sync_from_settings(self) -> None:
        self._draft = settings.snapshot()
        self._pending_folder_move = None
        self._saved_note_active = False
        if not settings.setup_completed:
            self._outer_stack.setCurrentIndex(1)
        else:
            self._outer_stack.setCurrentIndex(0)
        self.apply_theme(self._draft["ui"]["theme"])
        self._refresh_all_pages()

    def _open_setup_wizard(self) -> None:
        self._wizard.start_rerun()
        self._outer_stack.setCurrentIndex(1)

    def _on_wizard_completed(self) -> None:
        self._outer_stack.setCurrentIndex(0)
        self.sync_from_settings()

    def _validate_draft(self) -> ConfigValidation:
        eng = self._draft["engines"]
        pipe = self._draft["pipeline"]
        return validate_config(
            whisper_enabled=bool(eng["whisper_enabled"]),
            hima_enabled=bool(eng["hima_enabled"]),
            english_engine=str(eng["english_engine"]),
            cleaner_enabled=bool(pipe["cleaner_enabled"]),
            formatter_enabled=bool(pipe["formatter_enabled"]),
        )

    def _on_page_edited(self, source: str) -> None:
        self._saved_note_active = False
        if source == "general":
            self.general_page.write_to_draft(self._draft)
        elif source == "languages":
            self.languages_page.write_to_draft(self._draft)
        elif source == "models":
            self.models_page.write_to_draft(self._draft)
        elif source == "pipeline":
            self.pipeline_page.write_to_draft(self._draft)
        elif source == "labs":
            self.labs_page.write_to_draft(self._draft)
        self._refresh_all_pages()

    def _refresh_all_pages(self) -> None:
        val = self._validate_draft()
        self.general_page.sync_from_draft(self._draft)
        self.languages_page.sync_from_draft(self._draft, val)
        folder_ok, folder_err, needed_bytes = self.models_page.sync_from_draft(
            self._draft, val
        )
        self.pipeline_page.sync_from_draft(self._draft, val)
        self.labs_page.sync_from_draft(self._draft)

        dirty = json.dumps(self._draft, sort_keys=True) != json.dumps(
            settings.snapshot(), sort_keys=True
        )
        can_save = dirty and val.valid and folder_ok
        self.discard_btn.setEnabled(dirty)
        self.save_btn.setEnabled(can_save)

        if not val.valid:
            self.footer_status.setObjectName("InlineError")
            self.footer_status.setText(val.errors[0])
        elif not folder_ok:
            self.footer_status.setObjectName("InlineError")
            self.footer_status.setText(folder_err)
        elif dirty:
            self.footer_status.setObjectName("MutedNote")
            self.footer_status.setText("Unsaved changes")
        elif self._saved_note_active:
            self.footer_status.setObjectName("StatusNote")
            self.footer_status.setText("Saved. Applies on next dictation.")
        else:
            self.footer_status.setObjectName("MutedNote")
            self.footer_status.setText("All changes saved")
        self.footer_status.style().unpolish(self.footer_status)
        self.footer_status.style().polish(self.footer_status)

        if needed_bytes > 0 and val.valid:
            self.footer_download.setText(f"Will download {format_bytes(needed_bytes)}")
            self.footer_download.show()
        else:
            self.footer_download.hide()

    def _on_folder_requested(self, new_path: str) -> None:
        old_path = self._draft["models"]["dir"]
        if not new_path or new_path == old_path:
            return
        box = QMessageBox(self)
        box.setWindowTitle("Change model folder")
        box.setText("How should BakBak handle models in the previous folder?")
        move_btn = box.addButton(
            "Move existing models", QMessageBox.ButtonRole.AcceptRole
        )
        dl_btn = box.addButton("Download again", QMessageBox.ButtonRole.ActionRole)
        use_btn = box.addButton(
            "Use folder as it is", QMessageBox.ButtonRole.ActionRole
        )
        cancel_btn = box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()

        clicked = box.clickedButton()
        if clicked == cancel_btn:
            return
        if clicked == move_btn:
            self._pending_folder_move = (
                Path(old_path).expanduser(),
                Path(new_path).expanduser(),
            )
        elif clicked in (dl_btn, use_btn):
            self._pending_folder_move = None
        self._draft["models"]["dir"] = new_path
        self._saved_note_active = False
        self._refresh_all_pages()

    def _save_changes(self) -> None:
        if self._pending_folder_move is not None:
            src_dir, dst_dir = self._pending_folder_move
            try:
                move_models(src_dir, dst_dir)
            except OSError as exc:
                QMessageBox.warning(
                    self,
                    "Could not move models",
                    f"Failed to move models to {dst_dir}:\n{exc}",
                )
                return
            self._pending_folder_move = None

        val = self._validate_draft()
        self._draft["engines"]["english_engine"] = val.effective_english_engine
        changed = settings.apply_snapshot(self._draft)
        self._draft = settings.snapshot()
        self._saved_note_active = bool(changed)
        self._refresh_all_pages()

        entries = load_registry()
        english_role_id = settings.roles.get("english", "")
        to_download = []
        for model_id in val.required_models:
            lookup_id = (
                english_role_id
                if model_id == "whisper" and english_role_id
                else model_id
            )
            entry = resolve_registry_entry(
                entries,
                lookup_id,
                whisper_model=settings.whisper_model,
                clear_file=settings.clear_file,
            )
            if (
                entry is not None
                and resolve_model_dir(settings.models_dir, entry) is None
            ):
                to_download.append(entry)
        if to_download:
            self._downloader.start(to_download, settings.models_dir)

    def _discard_changes(self) -> None:
        self.sync_from_settings()

    def _reset_defaults(self) -> None:
        settings.reset_to_defaults()
        self.sync_from_settings()

    def _resolve_draft_entry(self, model_id: str) -> RegistryEntry | None:
        return resolve_registry_entry(
            load_registry(),
            model_id,
            whisper_model=str(self._draft["whisper_model"]),
            clear_file=str(self._draft["clear_file"]),
        )

    def _on_remove_model(self, model_id: str) -> None:
        entry = self._resolve_draft_entry(model_id)
        if entry is not None:
            remove_model_files(
                Path(self._draft["models"]["dir"]).expanduser(),
                entry,
                set(),
            )
            self._refresh_all_pages()

    def _on_retry_model(self, model_id: str) -> None:
        entry = self._resolve_draft_entry(model_id)
        if entry is not None:
            self._downloader.start(
                [entry], Path(self._draft["models"]["dir"]).expanduser()
            )

    def _on_download_state(self, model_id: str, state: str, message: str) -> None:
        self.models_page.on_download_state(model_id, state, message)
        self._refresh_all_pages()

    def _on_downloads_finished(self, _all_ok: bool) -> None:
        self._refresh_all_pages()
