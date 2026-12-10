import math

CATCHUP_DIVISOR = 25


def _common_prefix_len(a: str, b: str) -> int:
    limit = min(len(a), len(b))
    for i in range(limit):
        if a[i] != b[i]:
            return i
    return limit


class TypewriterBuffer:
    def __init__(self) -> None:
        self._target = ""
        self._revealed = 0

    @property
    def visible(self) -> str:
        return self._target[: self._revealed]

    @property
    def target(self) -> str:
        return self._target

    def reset(self) -> None:
        self._target = ""
        self._revealed = 0

    def set_target(self, text: str) -> bool:
        cleaned = text.strip()
        prefix = _common_prefix_len(self.visible, cleaned)
        self._target = cleaned
        self._revealed = prefix
        return self._revealed < len(self._target)

    def step(self) -> bool:
        remaining = len(self._target) - self._revealed
        if remaining <= 0:
            return False
        count = max(1, math.ceil(remaining / CATCHUP_DIVISOR))
        self._revealed = min(len(self._target), self._revealed + count)
        return self._revealed < len(self._target)
