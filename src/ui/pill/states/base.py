from enum import Enum
from typing import Protocol

from PySide6.QtGui import QPainter

from ui.pill.context import RenderContext


class StateId(Enum):
    INVOCATION = "invocation"
    LOADING = "loading"
    LISTENING = "listening"
    HANDS_FREE = "hands_free"
    CLEANING = "cleaning"
    TRANSCRIBING = "transcribing"
    FORMATTING = "formatting"
    DONE = "done"
    ERROR = "error"
    NO_SPEECH = "no_speech"


class PillState(Protocol):
    state_id: StateId
    loops: bool
    settle_seconds: float

    def paint(self, painter: QPainter, u: float, ctx: RenderContext) -> None: ...
