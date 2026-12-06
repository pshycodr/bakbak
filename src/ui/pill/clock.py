from PySide6.QtCore import QElapsedTimer


class AnimationClock:
    def __init__(self) -> None:
        self._timer = QElapsedTimer()
        self._timer.start()

    def restart(self) -> float:
        now = self.now()
        return now

    def now(self) -> float:
        if not self._timer.isValid():
            self._timer.start()
        return self._timer.elapsed() / 1000.0

    def reset(self) -> None:
        self._timer.restart()
