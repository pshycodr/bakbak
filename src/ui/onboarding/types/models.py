from dataclasses import dataclass
from typing import Literal

RowState = Literal["queued", "downloading", "verifying", "installed", "failed"]
ObstacleKind = Literal["low", "fly", "tall"]


@dataclass(frozen=True)
class LanguageOption:
    code: str
    label: str
    word: str
    english_name: str
    font_key: str


@dataclass(frozen=True)
class ModelDisplayInfo:
    short_id: str
    registry_id: str
    title: str
    description: str


@dataclass(frozen=True)
class RowSnapshot:
    model_id: str
    registry_id: str
    index: int
    title: str
    description: str
    total_bytes: int
    done_bytes: int
    state: RowState
    error: str = ""


@dataclass(frozen=True)
class ProgressSnapshot:
    done_bytes: int
    total_bytes: int
    percent: int
    speed_bps: float
    eta_text: str
    is_stalled: bool
    is_finished: bool


@dataclass(frozen=True)
class GameLevel:
    name: str
    words: tuple[str, ...]
    tile_fill: str


@dataclass
class Obstacle:
    x: float
    kind: ObstacleKind
    word: str
    width: float
    passed: bool = False


@dataclass
class Gem:
    x: float
    height: float
