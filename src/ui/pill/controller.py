from collections import deque
from dataclasses import dataclass, replace

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QPainter

from ui.pill.constants import TRANSITION_SECONDS
from ui.pill.context import RenderContext
from ui.pill.states.base import PillState, StateId
from ui.pill.states.cleaning import CleaningState
from ui.pill.states.done import DoneState
from ui.pill.states.error import ErrorState
from ui.pill.states.formatting import FormattingState
from ui.pill.states.hands_free import HandsFreeState
from ui.pill.states.invocation import InvocationState
from ui.pill.states.listening import ListeningState
from ui.pill.states.loading import LoadingState
from ui.pill.states.no_speech import NoSpeechState
from ui.pill.states.transcribing import TranscribingState
from ui.pill.transition import SlideTransition

DWELL_SECONDS = 0.3
SETTLE_PAD = 0.1
TERMINAL_STATES = frozenset({StateId.DONE, StateId.ERROR, StateId.NO_SPEECH})

_STATE_FACTORIES: dict[StateId, type] = {
    StateId.INVOCATION: InvocationState,
    StateId.LOADING: LoadingState,
    StateId.LISTENING: ListeningState,
    StateId.HANDS_FREE: HandsFreeState,
    StateId.CLEANING: CleaningState,
    StateId.TRANSCRIBING: TranscribingState,
    StateId.FORMATTING: FormattingState,
    StateId.DONE: DoneState,
    StateId.ERROR: ErrorState,
    StateId.NO_SPEECH: NoSpeechState,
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

    def _cut_to(self, req: _Request, now: float) -> None:
        self._queue.clear()
        self._incoming = None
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
        exempt = self._current.state_id in (StateId.LISTENING, StateId.HANDS_FREE)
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
            if (
                self._current.loops
                and self._current.state_id
                not in (StateId.LISTENING, StateId.HANDS_FREE)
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
        if self._incoming is not None:
            p = (now - self._trans_started) / TRANSITION_SECONDS
            old_ctx = replace(
                base_ctx, progress=self._progress, label_override=self._label
            )
            new_ctx = replace(
                base_ctx,
                progress=self._incoming_progress,
                label_override=self._incoming_label,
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

        ctx = replace(base_ctx, progress=self._progress, label_override=self._label)
        self._current.paint(painter, now - self._current_started, ctx)
