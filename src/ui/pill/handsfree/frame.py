from dataclasses import dataclass

from ui.pill.easing import clamp, in_out, out
from ui.pill.handsfree.constants import (
    ARMED_FADE_IN_SECONDS,
    ARMED_FADE_OUT_SECONDS,
    ARMED_WINDOW_SECONDS,
    ENTER_SECONDS,
    EXIT_SECONDS,
)


@dataclass(frozen=True)
class HandsFreeFrame:
    enter_seconds: float | None = None
    exit_seconds: float | None = None
    armed_seconds: float | None = None
    cancel_seconds: float | None = None


def hands_free_amount(
    enter_seconds: float | None,
    exit_seconds: float | None,
) -> float:
    if enter_seconds is None:
        return 0.0
    if exit_seconds is not None:
        return 1.0 - in_out(clamp(exit_seconds / EXIT_SECONDS))
    return out(clamp(enter_seconds / ENTER_SECONDS))


def armed_amount(armed_seconds: float) -> float:
    if armed_seconds < ARMED_WINDOW_SECONDS:
        return out(clamp(armed_seconds / ARMED_FADE_IN_SECONDS))
    return 1.0 - in_out(
        clamp((armed_seconds - ARMED_WINDOW_SECONDS) / ARMED_FADE_OUT_SECONDS)
    )


def armed_countdown(armed_seconds: float) -> float:
    return clamp(armed_seconds / ARMED_WINDOW_SECONDS)
