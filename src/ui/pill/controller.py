from collections import deque
from dataclasses import dataclass, replace

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QPainter

from ui.pill.constants import TRANSITION_SECONDS
from ui.pill.context import RenderContext
from ui.pill.handsfree.constants import ARMED_TOTAL_SECONDS, EXIT_DWELL_SECONDS
from ui.pill.handsfree.frame import HandsFreeFrame
from ui.pill.states.base import PillState, StateId
from ui.pill.states.cancelled import CancelledState
from ui.pill.states.cleaning import CleaningState
from ui.pill.states.done import DoneState
from ui.pill.states.error import ErrorState
from ui.pill.states.formatting import FormattingState
from ui.pill.states.invocation import InvocationState
from ui.pill.states.listening import ListeningState
from ui.pill.states.loading import LoadingState
from ui.pill.states.no_speech import NoSpeechState
from ui.pill.states.transcribing import TranscribingState
from ui.pill.transition import SlideTransition

DWELL_SECONDS = 0.3
SETTLE_PAD = 0.1
CANCEL_FROM_PENDING_OFFSET = 0.6
TERMINAL_STATES = frozenset(
    {StateId.DONE, StateId.ERROR, StateId.NO_SPEECH, StateId.CANCELLED}
)

_STATE_FACTORIES: dict[StateId, type] = {
    StateId.INVOCATION: InvocationState,
    StateId.LOADING: LoadingState,
    StateId.LISTENING: ListeningState,
    StateId.CLEANING: CleaningState,
    StateId.TRANSCRIBING: TranscribingState,
    StateId.FORMATTING: FormattingState,
    StateId.DONE: DoneState,
    StateId.ERROR: ErrorState,
    StateId.NO_SPEECH: NoSpeechState,
    StateId.CANCELLED: CancelledState,
}


@dataclass
class _Request:
    state_id: StateId
    progress: float | None = None
    label: str | None = None


class PillController(QObject):
    frame_needed = Signal()
    settled = Signal()

    def __init__(self, now_fn=None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._now_fn = now_fn
        self._transition = SlideTransition()
        self._queue: deque[_Request] = deque()
        self._current: PillState = InvocationState()
        self._current_started = 0.0
        self._progress: float | None = None
        self._label: str | None = None
        self._incoming: PillState | None = None
        self._incoming_started = 0.0
        self._incoming_progress: float | None = None
        self._incoming_label: str | None = None
        self._trans_started = 0.0
        self._dwell_until = 0.0
        self._settled_emitted = False
        self._enter_at: float | None = None
        self._exit_at: float | None = None
        self._armed_at: float | None = None
        self._cancel_at: float | None = None
        self._pending_enter = False

    def _reset_hands_free(self) -> None:
        self._enter_at = None
        self._exit_at = None
        self._armed_at = None
        self._cancel_at = None
        self._pending_enter = False

    def _activate_pending_on_listening(self, now: float) -> None:
        if self._pending_enter:
            self._enter_at = now
            self._exit_at = None
            self._pending_enter = False
        if self._armed_at is not None and now - self._armed_at >= ARMED_TOTAL_SECONDS:
            self._armed_at = None

    def _build_hands_free_frame(self, now: float) -> HandsFreeFrame | None:
        if self._armed_at is not None and now - self._armed_at >= ARMED_TOTAL_SECONDS:
            self._armed_at = None
        if (
            self._enter_at is None
            and self._exit_at is None
            and self._armed_at is None
            and self._cancel_at is None
        ):
            return None
        return HandsFreeFrame(
            enter_seconds=None if self._enter_at is None else now - self._enter_at,
            exit_seconds=None if self._exit_at is None else now - self._exit_at,
            armed_seconds=None if self._armed_at is None else now - self._armed_at,
            cancel_seconds=None if self._cancel_at is None else now - self._cancel_at,
        )

    def enter_hands_free(self, *, immediate: bool = False) -> None:
        now = self._now()
        if immediate:
            self._queue.clear()
            self._incoming = None
            self._current = _STATE_FACTORIES[StateId.LISTENING]()
            self._current_started = now
            self._progress = None
            self._label = None
            self._dwell_until = 0.0
            self._settled_emitted = False
            self._pending_enter = False
            self._enter_at = now
            self._exit_at = None
            self.frame_needed.emit()
            return
        if self._current.state_id == StateId.INVOCATION:
            self._pending_enter = True
        elif self._current.state_id == StateId.LISTENING:
            self._enter_at = now
            self._exit_at = None
            self.frame_needed.emit()

    def exit_hands_free(self) -> None:
        now = self._now()
        if self._current.state_id == StateId.INVOCATION:
            self._pending_enter = False
            return
        if self._enter_at is not None and self._exit_at is None:
            self._exit_at = now
            self._dwell_until = max(self._dwell_until, now + EXIT_DWELL_SECONDS)
            self.frame_needed.emit()

    def arm_cancel(self) -> None:
        self._armed_at = self._now()
        self.frame_needed.emit()

    def disarm_cancel(self) -> None:
        return None

    def cancel_transcript(self) -> None:
        now = self._now()
        if self._pending_enter:
            self._enter_at = now - CANCEL_FROM_PENDING_OFFSET
            self._pending_enter = False
        self._armed_at = None
        self._cancel_at = now
        self._queue.clear()
        self._incoming = None
        self._current = _STATE_FACTORIES[StateId.CANCELLED]()
        self._current_started = now
        self._dwell_until = 0.0
        self._settled_emitted = False
        self.frame_needed.emit()

    def _now(self) -> float:
        return self._now_fn() if self._now_fn is not None else 0.0

    @property
    def current_state_id(self) -> StateId:
        return self._current.state_id

    @property
    def is_transitioning(self) -> bool:
        return self._incoming is not None

    def show(
        self,
        state_id: StateId,
        progress: float | None = None,
        label: str | None = None,
    ) -> None:
        now = self._now()
        if state_id == StateId.INVOCATION:
            self._cut_to(_Request(state_id, progress, label), now)
            return

        if (
            self._incoming is None
            and not self._queue
            and state_id == self._current.state_id
            and self._current.loops
        ):
            self._progress = progress
            if label is not None:
                self._label = label
            self.frame_needed.emit()
            return

        self._enqueue(_Request(state_id, progress, label))
        self.advance(now)
        self.frame_needed.emit()

    def hide_now(self) -> None:
        self._queue.clear()
        self._incoming = None
        self._settled_emitted = False
        self._reset_hands_free()

    def _cut_to(self, req: _Request, now: float) -> None:
        self._queue.clear()
        self._incoming = None
        self._reset_hands_free()
        self._current = _STATE_FACTORIES[req.state_id]()
        self._current_started = now
        self._progress = req.progress
        self._label = req.label
        self._dwell_until = 0.0
        self._settled_emitted = False
        self.frame_needed.emit()

    def _enqueue(self, req: _Request) -> None:
        if self._queue and self._queue[-1].state_id == req.state_id:
            self._queue[-1] = req
            return
        self._queue.append(req)
        if len(self._queue) > 1:
            self._coalesce_queue()

    def _coalesce_queue(self) -> None:
        last_loop_idx = -1
        items = list(self._queue)
        for idx, item in enumerate(items):
            if item.state_id not in TERMINAL_STATES:
                last_loop_idx = idx
        kept = [
            item
            for idx, item in enumerate(items)
            if item.state_id in TERMINAL_STATES or idx == last_loop_idx
        ]
        self._queue = deque(kept)

    def _finish_transition(self, now: float) -> None:
        if self._incoming is None:
            return
        self._current = self._incoming
        self._current_started = self._incoming_started
        self._progress = self._incoming_progress
        self._label = self._incoming_label
        self._incoming = None
        self._settled_emitted = False
        exempt = self._current.state_id == StateId.LISTENING
        if self._current.state_id == StateId.LISTENING:
            self._activate_pending_on_listening(now)
        self._dwell_until = (
            0.0 if (exempt or not self._current.loops) else now + DWELL_SECONDS
        )

    def advance(self, now: float) -> bool:
        if self._incoming is not None:
            if now - self._trans_started >= TRANSITION_SECONDS:
                self._finish_transition(now)
            else:
                return True

        while self._queue and self._incoming is None:
            exit_holding = (
                self._current.state_id == StateId.LISTENING
                and self._exit_at is not None
                and now < self._dwell_until
            )
            if exit_holding or (
                self._current.loops
                and self._current.state_id != StateId.LISTENING
                and now < self._dwell_until
            ):
                return True
            req = self._queue.popleft()
            if req.state_id == self._current.state_id and self._current.loops:
                self._progress = req.progress
                continue
            if (
                self._current.state_id == StateId.INVOCATION
                or req.state_id == StateId.INVOCATION
            ):
                self._current = _STATE_FACTORIES[req.state_id]()
                self._current_started = now
                self._progress = req.progress
                self._label = req.label
                self._settled_emitted = False
                self._dwell_until = 0.0
                if req.state_id == StateId.LISTENING:
                    self._activate_pending_on_listening(now)
            else:
                self._incoming = _STATE_FACTORIES[req.state_id]()
                self._incoming_started = now
                self._incoming_progress = req.progress
                self._incoming_label = req.label
                self._trans_started = now
                return True

        if not self._current.loops:
            u = now - self._current_started
            if u >= self._current.settle_seconds + SETTLE_PAD:
                if not self._settled_emitted:
                    self._settled_emitted = True
                    self.settled.emit()
                return False
        return True

    def paint(
        self,
        painter: QPainter,
        now: float,
        base_ctx: RenderContext,
        dpr: float = 1.0,
    ) -> None:
        hf_frame = self._build_hands_free_frame(now)
        if self._incoming is not None:
            p = (now - self._trans_started) / TRANSITION_SECONDS
            old_ctx = replace(
                base_ctx,
                progress=self._progress,
                label_override=self._label,
                clock_seconds=now,
                hands_free=hf_frame,
            )
            new_ctx = replace(
                base_ctx,
                progress=self._incoming_progress,
                label_override=self._incoming_label,
                clock_seconds=now,
                hands_free=hf_frame,
            )
            self._transition.paint(
                painter,
                self._current,
                now - self._current_started,
                old_ctx,
                self._incoming,
                now - self._incoming_started,
                new_ctx,
                p,
                dpr=dpr,
            )
            return

        ctx = replace(
            base_ctx,
            progress=self._progress,
            label_override=self._label,
            clock_seconds=now,
            hands_free=hf_frame,
        )
        self._current.paint(painter, now - self._current_started, ctx)
