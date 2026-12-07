import math
import time
from collections import deque

from ui.pill.easing import clamp

MIN_RMS = 1e-6
DB_FLOOR = -55.0
DB_SPAN = 45.0
ATTACK_TAU = 0.03
RELEASE_TAU = 0.12
HISTORY_SECONDS = 0.5
DEFAULT_DT = 0.016


def rms_to_level(rms: float) -> float:
    db = 20.0 * math.log10(max(rms, MIN_RMS))
    return clamp((db - DB_FLOOR) / DB_SPAN)


class AudioLevelTracker:
    def __init__(self) -> None:
        self._level = 0.0
        self._last_ts: float | None = None
        self._history: deque[tuple[float, float]] = deque()

    def reset(self) -> None:
        self._level = 0.0
        self._last_ts = None
        self._history.clear()

    def push_rms(self, rms: float, timestamp: float | None = None) -> float:
        now = time.monotonic() if timestamp is None else timestamp
        target = rms_to_level(rms)
        dt = DEFAULT_DT if self._last_ts is None else max(0.0, now - self._last_ts)
        self._last_ts = now

        tau = ATTACK_TAU if target > self._level else RELEASE_TAU
        alpha = 1.0 - math.exp(-dt / tau) if dt > 0.0 else 0.0
        self._level += (target - self._level) * alpha
        self._history.append((now, self._level))

        cutoff = now - HISTORY_SECONDS
        while len(self._history) > 1 and self._history[0][0] < cutoff:
            self._history.popleft()
        return self._level

    def level_at(self, delay_seconds: float, now: float | None = None) -> float:
        if not self._history:
            return 0.0
        ref = self._history[-1][0] if now is None else now
        target_ts = ref - max(0.0, delay_seconds)
        nearest = min(self._history, key=lambda item: abs(item[0] - target_ts))
        return nearest[1]
