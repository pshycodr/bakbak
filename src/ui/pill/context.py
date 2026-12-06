from collections.abc import Callable
from dataclasses import dataclass

from ui.pill.theme import PillTheme


@dataclass(frozen=True)
class RenderContext:
    theme: PillTheme
    show_label: bool
    with_background: bool
    level_at: Callable[[float], float]
    progress: float | None = None
    label_override: str | None = None
