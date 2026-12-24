import math

from ui.onboarding.constants.tokens import STALL_TIMEOUT_S
from ui.onboarding.types.models import ProgressSnapshot

_EMA_PREV = 0.8
_EMA_CURR = 0.2
_LONG_ETA_THRESHOLD_S = 90.0


class ProgressTracker:
    def __init__(self, totals_by_id: dict[str, int]) -> None:
        self._totals: dict[str, int] = dict(totals_by_id)
        self._done: dict[str, int] = {key: 0 for key in totals_by_id}
        self._max_percent = 0
        self._smoothed_speed = 0.0
        self._last_sample_done = 0
        self._last_sample_time: float | None = None
        self._last_byte_time: float | None = None
        self._has_sample = False
        self._network_error = False
        self._finished = False

    def reset(self, totals_by_id: dict[str, int]) -> None:
        self.__init__(totals_by_id)

    def mark_started(self, now: float) -> None:
        self._last_sample_time = now
        self._last_byte_time = now
        self._last_sample_done = self.total_done()

    def set_model_done(
        self, model_id: str, done_bytes: int, total_bytes: int, now: float
    ) -> None:
        if model_id not in self._totals:
            return
        self._totals[model_id] = max(self._totals[model_id], total_bytes)
        clamped = max(
            self._done.get(model_id, 0), min(done_bytes, self._totals[model_id])
        )
        if clamped > self._done.get(model_id, 0):
            self._last_byte_time = now
            self._network_error = False
        self._done[model_id] = clamped

    def mark_model_installed(self, model_id: str, now: float) -> None:
        if model_id not in self._totals:
            return
        total = self._totals[model_id]
        if total > self._done.get(model_id, 0):
            self._last_byte_time = now
        self._done[model_id] = total
        self._network_error = False

    def set_network_error(self, *, is_error: bool) -> None:
        self._network_error = is_error

    def mark_finished(self) -> None:
        self._finished = True
        self._network_error = False
        for model_id, total in self._totals.items():
            self._done[model_id] = total
        self._max_percent = 100

    def total_done(self) -> int:
        return sum(self._done.values())

    def total_bytes(self) -> int:
        return sum(self._totals.values())

    def model_done(self, model_id: str) -> int:
        return self._done.get(model_id, 0)

    def model_total(self, model_id: str) -> int:
        return self._totals.get(model_id, 0)

    def sample(self, now: float) -> ProgressSnapshot:
        done = self.total_done()
        if self._last_sample_time is None:
            self._last_sample_time = now
            self._last_byte_time = now
            self._last_sample_done = done
        elapsed = now - self._last_sample_time
        if elapsed > 0.0:
            delta = max(0, done - self._last_sample_done)
            inst_speed = delta / elapsed
            if not self._has_sample and inst_speed > 0.0:
                self._smoothed_speed = inst_speed
                self._has_sample = True
            elif self._has_sample:
                self._smoothed_speed = (
                    _EMA_PREV * self._smoothed_speed + _EMA_CURR * inst_speed
                )
            self._last_sample_time = now
            self._last_sample_done = done
            if delta > 0:
                self._last_byte_time = now
                self._network_error = False
        return self.snapshot(now)

    def snapshot(self, now: float) -> ProgressSnapshot:
        done = self.total_done()
        total = self.total_bytes()
        raw_pct = 100 if total <= 0 else math.floor((done / total) * 100.0)
        raw_pct = max(0, min(100, raw_pct))
        self._max_percent = max(self._max_percent, raw_pct)
        is_stalled = self._compute_stalled(now)
        eta_text = self._format_eta(total - done, is_stalled=is_stalled)
        speed = 0.0 if (is_stalled or self._finished) else self._smoothed_speed
        return ProgressSnapshot(
            done_bytes=done,
            total_bytes=total,
            percent=self._max_percent,
            speed_bps=speed,
            eta_text=eta_text,
            is_stalled=is_stalled,
            is_finished=self._finished,
        )

    def _compute_stalled(self, now: float) -> bool:
        if self._finished:
            return False
        if self._network_error:
            return True
        if self._last_byte_time is None:
            return False
        return (now - self._last_byte_time) >= STALL_TIMEOUT_S

    def _format_eta(self, remaining: int, *, is_stalled: bool) -> str:
        if self._finished:
            return "All models installed"
        if is_stalled:
            return "Connection lost. Resuming from where it stopped"
        if not self._has_sample or self._smoothed_speed <= 1.0:
            return "Starting..."
        seconds = max(0.0, remaining / self._smoothed_speed)
        if seconds > _LONG_ETA_THRESHOLD_S:
            return f"About {round(seconds / 60.0)} min left"
        return f"About {round(seconds)} s left"
