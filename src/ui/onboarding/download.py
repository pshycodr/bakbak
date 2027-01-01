import re
import time
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QPropertyAnimation,
    QRect,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from constants.settings import settings
from schemas.models import RegistryEntry
from ui.onboarding.constants.game import GAME_HEIGHT, GAME_WIDTH
from ui.onboarding.constants.languages import (
    MODEL_DISPLAY_BY_SHORT_ID,
    REGISTRY_TO_SHORT_ID,
)
from ui.onboarding.constants.tokens import (
    CANVAS_HEIGHT,
    CANVAS_WIDTH,
    COLOR_INK,
    GAME_START_DELAY_MS,
    PANEL_FULL_HEIGHT,
    PANEL_FULL_TOP,
    PANEL_LEFT,
    PANEL_MINI_HEIGHT,
    PANEL_MINI_TOP,
    PANEL_SWAP_MS,
    PANEL_TRANSITION_MS,
    PANEL_WIDTH,
    POPUP_DELAY_MS,
    SPEED_SAMPLE_MS,
)
from ui.onboarding.download_full import FullProgressPanel
from ui.onboarding.download_mini import MiniProgressPanel
from ui.onboarding.download_overlays import PopupOverlay, ReadyCard
from ui.onboarding.models_modals import CancelDownloadModal
from ui.onboarding.progress import ProgressTracker
from ui.onboarding.runner_view import RunnerView
from ui.onboarding.types.models import ProgressSnapshot, RowSnapshot, RowState
from ui.onboarding.utils.fonts import display_font
from ui.onboarding.utils.formatting import (
    contract_home_path,
    format_hotkey_label,
    is_model_in_dir,
)
from ui.onboarding.widgets.chunky_button import ChunkyButton

_HARD_ERROR_KEYWORDS = (
    "disk",
    "permission",
    "sha-256",
    "size mismatch",
    "untrusted",
)


_HTTP_CLIENT_ERROR_RE = re.compile(r"\bhttp\s+4\d{2}\b")


def _is_network_failure(message: str) -> bool:
    lower = message.lower()
    if _HTTP_CLIENT_ERROR_RE.search(lower):
        return False
    return not any(word in lower for word in _HARD_ERROR_KEYWORDS)


class DownloadPage(QWidget):
    cancel_requested = Signal()
    skip_requested = Signal()
    back_requested = Signal()
    retry_requested = Signal()
    finish_requested = Signal()
    hard_failure_occurred = Signal()

    def __init__(
        self,
        *,
        reduce_motion: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(CANVAS_WIDTH, CANVAS_HEIGHT)
        self._reduce_motion = reduce_motion
        self._tracker = ProgressTracker({})
        self._rows: dict[str, RowSnapshot] = {}
        self._popup_shown = False
        self._is_playing = False
        self._is_finished = False
        self._best_score = 0
        self._runner: RunnerView | None = None

        self.title = QLabel("Downloading your models", self)
        self.title.setFont(display_font(28, QFont.Weight.ExtraBold))
        self.title.setStyleSheet(f"color: {COLOR_INK};")
        self.title.setGeometry(32, 24, 620, 38)

        self._build_game_area()
        self.panel = QWidget(self)
        self.panel.setGeometry(
            PANEL_LEFT, PANEL_FULL_TOP, PANEL_WIDTH, PANEL_FULL_HEIGHT
        )

        self.full_view = FullProgressPanel(self.panel)
        self.full_view.cancel_clicked.connect(self._on_cancel_clicked)
        self.full_view.back_clicked.connect(self.back_requested.emit)
        self.full_view.play_clicked.connect(self._enter_game_mode)
        self.full_view.retry_clicked.connect(self.retry_requested.emit)
        self.full_view.start_clicked.connect(self.finish_requested.emit)

        self.mini_panel = MiniProgressPanel(self.panel)
        self.mini_panel.setGeometry(0, 0, PANEL_WIDTH, PANEL_MINI_HEIGHT)
        self.mini_panel.show_details_clicked.connect(self._exit_game_mode)
        self.mini_panel.hide()

        self.popup = PopupOverlay(reduce_motion=reduce_motion, parent=self)
        self.popup.just_show_clicked.connect(self.popup.hide)
        self.popup.play_clicked.connect(self._enter_game_mode)
        self.popup.hide()

        self.ready_card = ReadyCard(format_hotkey_label(settings.hotkey), self)
        self.ready_card.keep_playing_clicked.connect(self._resume_game_from_ready)
        self.ready_card.start_clicked.connect(self.finish_requested.emit)
        self.ready_card.hide()

        self.cancel_modal = CancelDownloadModal(self)
        self.cancel_modal.dismissed.connect(self.cancel_modal.hide)
        self.cancel_modal.keep_clicked.connect(self.cancel_modal.hide)
        self.cancel_modal.confirm_clicked.connect(self._on_cancel_confirmed)
        self.cancel_modal.skip_clicked.connect(self._on_skip_confirmed)

        self._sample_timer = QTimer(self)
        self._sample_timer.setInterval(SPEED_SAMPLE_MS)
        self._sample_timer.timeout.connect(self._on_sample_tick)

        self._popup_timer = QTimer(self)
        self._popup_timer.setSingleShot(True)
        self._popup_timer.timeout.connect(self._show_popup_if_needed)

        self._game_start_timer = QTimer(self)
        self._game_start_timer.setSingleShot(True)
        self._game_start_timer.timeout.connect(self._spawn_and_start_game)

        self._panel_swap_timer = QTimer(self)
        self._panel_swap_timer.setSingleShot(True)
        self._panel_swap_timer.timeout.connect(self._swap_panel_content)

        self._panel_anim = QPropertyAnimation(self.panel, b"geometry", self)
        self._panel_anim.setDuration(PANEL_TRANSITION_MS)
        curve = QEasingCurve(QEasingCurve.Type.BezierSpline)
        curve.addCubicBezierSegment(
            QPointF(0.65, 0.0), QPointF(0.25, 1.0), QPointF(1.0, 1.0)
        )
        self._panel_anim.setEasingCurve(curve)

    def _build_game_area(self) -> None:
        self.game_card = QFrame(self)
        self.game_card.setGeometry(32, 70, GAME_WIDTH, GAME_HEIGHT)
        self.game_card.setStyleSheet(
            "QFrame { background: transparent; border: none; }"
        )
        self.game_card.hide()
        self.game_layout = QVBoxLayout(self.game_card)
        self.game_layout.setContentsMargins(0, 0, 0, 0)

        self.controls_row = QWidget(self)
        self.controls_row.setGeometry(32, 462, GAME_WIDTH, 42)
        self.controls_row.hide()
        ctrl = QHBoxLayout(self.controls_row)
        ctrl.setContentsMargins(0, 0, 0, 0)
        ctrl.setSpacing(14)
        ctrl.addStretch(1)
        self.jump_btn = ChunkyButton(
            "Jump \u00b7 Space (twice for double)", self.controls_row, is_small=True
        )
        self.jump_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.jump_btn.pressed.connect(self._on_jump_pressed)
        self.duck_btn = ChunkyButton(
            "Duck \u00b7 hold \u2193", self.controls_row, is_small=True
        )
        self.duck_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.duck_btn.pressed.connect(lambda: self._set_game_duck(is_down=True))
        self.duck_btn.released.connect(lambda: self._set_game_duck(is_down=False))
        ctrl.addWidget(self.jump_btn)
        ctrl.addWidget(self.duck_btn)
        ctrl.addStretch(1)

    def set_reduce_motion(self, *, reduce_motion: bool) -> None:
        self._reduce_motion = reduce_motion
        self.popup.mascot.set_reduce_motion(reduce_motion=reduce_motion)

    def start_session(
        self,
        required_entries: list[RegistryEntry],
        models_dir: Path,
        *,
        already_done: bool = False,
    ) -> None:
        self._stop_all_timers()
        self._destroy_game()
        self._is_playing = False
        self._is_finished = already_done
        self._popup_shown = already_done
        self.title.setText("Downloading your models")
        self.panel.setGeometry(
            PANEL_LEFT, PANEL_FULL_TOP, PANEL_WIDTH, PANEL_FULL_HEIGHT
        )
        self.full_view.show()
        self.mini_panel.hide()
        self.game_card.hide()
        self.controls_row.hide()
        self.popup.hide()
        self.ready_card.hide()
        self.cancel_modal.hide()
        self.full_view.set_session_mode(
            already_done=already_done,
            savedir_text=f"Saving to {contract_home_path(models_dir)}",
        )
        self.ready_card.set_hotkey_label(format_hotkey_label(settings.hotkey))

        self._rows.clear()
        totals: dict[str, int] = {}
        ordered_rows: list[RowSnapshot] = []
        for idx, entry in enumerate(required_entries, start=1):
            short_id = REGISTRY_TO_SHORT_ID.get(entry.id, entry.id)
            display = MODEL_DISPLAY_BY_SHORT_ID.get(short_id)
            installed = already_done or is_model_in_dir(models_dir, entry)
            state: RowState = "installed" if installed else "queued"
            snap = RowSnapshot(
                model_id=short_id,
                registry_id=entry.id,
                index=idx,
                title=display.title if display else entry.name,
                description=display.description if display else entry.description,
                total_bytes=entry.total_bytes,
                done_bytes=entry.total_bytes if installed else 0,
                state=state,
            )
            self._rows[entry.id] = snap
            totals[entry.id] = entry.total_bytes
            ordered_rows.append(snap)

        self.full_view.set_rows(ordered_rows)
        self.mini_panel.set_rows(ordered_rows)
        self._tracker.reset(totals)
        now = time.monotonic()
        self._tracker.mark_started(now)
        for snap in ordered_rows:
            if snap.state == "installed":
                self._tracker.mark_model_installed(snap.registry_id, now)
        if already_done:
            self._tracker.mark_finished()
        else:
            self._sample_timer.start()
            self._popup_timer.start(POPUP_DELAY_MS)
        self._apply_overall(self._tracker.snapshot(now))

    def on_progress(self, registry_id: str, done: int, total: int) -> None:
        if registry_id not in self._rows:
            return
        now = time.monotonic()
        self._tracker.set_model_done(registry_id, done, total, now)
        row = self._rows[registry_id]
        self._set_row(
            RowSnapshot(
                model_id=row.model_id,
                registry_id=row.registry_id,
                index=row.index,
                title=row.title,
                description=row.description,
                total_bytes=max(row.total_bytes, total),
                done_bytes=self._tracker.model_done(registry_id),
                state="downloading" if row.state == "queued" else row.state,
                error=row.error,
            )
        )
        self._apply_overall(self._tracker.snapshot(now))

    def on_state_changed(self, registry_id: str, state: str, message: str) -> None:
        if registry_id not in self._rows:
            return
        now = time.monotonic()
        row = self._rows[registry_id]
        mapped: RowState = "queued"
        if state == "installed":
            mapped = "installed"
            self._tracker.mark_model_installed(registry_id, now)
        elif state in ("verifying", "downloading"):
            mapped = state
        elif state == "failed":
            mapped = "failed"
            if _is_network_failure(message):
                self._tracker.set_network_error(is_error=True)
                self.full_view.show_network_error(message)
            else:
                self._show_hard_failure(message)
        self._set_row(
            RowSnapshot(
                model_id=row.model_id,
                registry_id=row.registry_id,
                index=row.index,
                title=row.title,
                description=row.description,
                total_bytes=row.total_bytes,
                done_bytes=max(row.done_bytes, self._tracker.model_done(registry_id)),
                state=mapped,
                error=message,
            )
        )
        self._apply_overall(self._tracker.snapshot(now))

    def mark_all_finished(self) -> None:
        self._is_finished = True
        self._sample_timer.stop()
        self._popup_timer.stop()
        self.popup.hide()
        self._tracker.mark_finished()
        self._apply_overall(self._tracker.snapshot(time.monotonic()))
        self.full_view.show_finished()
        if self._is_playing:
            if self._runner is not None:
                self._runner.set_paused(is_paused=True)
            self.ready_card.show()
            self.ready_card.raise_()

    def _set_row(self, row: RowSnapshot) -> None:
        self._rows[row.registry_id] = row
        self.full_view.update_row(row)
        self.mini_panel.update_row(row)

    def _on_sample_tick(self) -> None:
        self._apply_overall(self._tracker.sample(time.monotonic()))

    def _apply_overall(self, snap: ProgressSnapshot) -> None:
        self.full_view.update_overall(snap)
        self.mini_panel.update_overall(snap)

    def _show_hard_failure(self, message: str) -> None:
        if self._is_playing:
            self._exit_game_mode()
        self.popup.hide()
        self.full_view.show_error(message)
        self.hard_failure_occurred.emit()

    def _show_popup_if_needed(self) -> None:
        if self._popup_shown or self._is_finished or self._is_playing:
            return
        self._popup_shown = True
        self.popup.show()
        self.popup.raise_()

    def _enter_game_mode(self) -> None:
        if self._is_playing:
            return
        self._popup_shown = True
        self._is_playing = True
        self.popup.hide()
        self.title.setText("Run while it downloads")
        target = QRect(PANEL_LEFT, PANEL_MINI_TOP, PANEL_WIDTH, PANEL_MINI_HEIGHT)
        self._panel_anim.stop()
        self._panel_swap_timer.stop()
        self._game_start_timer.stop()
        if self._reduce_motion:
            self.panel.setGeometry(target)
            self._swap_panel_content()
            self._spawn_and_start_game()
            return
        self._panel_anim.setStartValue(self.panel.geometry())
        self._panel_anim.setEndValue(target)
        self._panel_anim.start()
        self._panel_swap_timer.start(PANEL_SWAP_MS)
        self._game_start_timer.start(GAME_START_DELAY_MS)

    def _swap_panel_content(self) -> None:
        self.full_view.setVisible(not self._is_playing)
        self.mini_panel.setVisible(self._is_playing)

    def _spawn_and_start_game(self) -> None:
        if not self._is_playing:
            return
        self._destroy_game()
        self._runner = RunnerView(self.game_card, best_score=self._best_score)
        self.game_layout.addWidget(self._runner)
        self.game_card.show()
        self.controls_row.show()
        self._runner.start()

    def _exit_game_mode(self) -> None:
        self._is_playing = False
        self._game_start_timer.stop()
        self._panel_swap_timer.stop()
        self._panel_anim.stop()
        self._destroy_game()
        self.game_card.hide()
        self.controls_row.hide()
        self.ready_card.hide()
        self.title.setText("Downloading your models")
        target = QRect(PANEL_LEFT, PANEL_FULL_TOP, PANEL_WIDTH, PANEL_FULL_HEIGHT)
        self.mini_panel.hide()
        self.full_view.show()
        if self._reduce_motion:
            self.panel.setGeometry(target)
            return
        self._panel_anim.setStartValue(self.panel.geometry())
        self._panel_anim.setEndValue(target)
        self._panel_anim.start()

    def _resume_game_from_ready(self) -> None:
        self.ready_card.hide()
        if self._runner is not None:
            self._runner.set_paused(is_paused=False)
            self._runner.setFocus(Qt.FocusReason.OtherFocusReason)

    def _on_jump_pressed(self) -> None:
        if self._runner is not None:
            self._runner.game.down("Space")
            self._runner.update()

    def _set_game_duck(self, *, is_down: bool) -> None:
        if self._runner is not None:
            if is_down:
                self._runner.game.down("ArrowDown")
            else:
                self._runner.game.up("ArrowDown")
            self._runner.update()

    def _destroy_game(self) -> None:
        if self._runner is not None:
            self._best_score = max(self._best_score, self._runner.best_score())
            self._runner.stop()
            self.game_layout.removeWidget(self._runner)
            self._runner.deleteLater()
            self._runner = None

    def _stop_all_timers(self) -> None:
        self._sample_timer.stop()
        self._popup_timer.stop()
        self._game_start_timer.stop()
        self._panel_swap_timer.stop()
        self._panel_anim.stop()

    def _on_cancel_clicked(self) -> None:
        if self._is_finished:
            self.cancel_requested.emit()
            return
        self.cancel_modal.show_for_bytes(self._tracker.total_done())

    def _on_cancel_confirmed(self) -> None:
        self.cancel_modal.hide()
        self.cancel_requested.emit()

    def _on_skip_confirmed(self) -> None:
        self.cancel_modal.hide()
        self.skip_requested.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape and self.cancel_modal.isVisible():
            self.cancel_modal.hide()
            event.accept()
            return
        super().keyPressEvent(event)

    def shutdown(self) -> None:
        self._stop_all_timers()
        self._destroy_game()
