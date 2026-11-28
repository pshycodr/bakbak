import selectors
import threading

import evdev
from evdev import ecodes
from PySide6.QtCore import QThread, Signal

from constants.config import HOTKEY_CODES


def _find_keyboards() -> list[evdev.InputDevice]:
    keyboards: list[evdev.InputDevice] = []
    for path in evdev.list_devices():
        try:
            dev = evdev.InputDevice(path)
        except OSError:
            continue
        caps = dev.capabilities()
        keys = caps.get(ecodes.EV_KEY, [])
        if ecodes.KEY_A in keys:
            keyboards.append(dev)
        else:
            dev.close()
    return keyboards


class HotkeyListener(QThread):
    """Monitors Linux input devices for a push-to-talk key combination."""

    pressed = Signal()
    released = Signal()
    failed = Signal(str)

    def __init__(self, key_names: tuple[str, ...] = HOTKEY_CODES) -> None:
        super().__init__()
        self._target = {ecodes.ecodes[name] for name in key_names}
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()
        self.wait(1000)

    def run(self) -> None:
        devices = _find_keyboards()
        if not devices:
            self.failed.emit("No readable keyboard devices (check input group)")
            return

        selector = selectors.DefaultSelector()
        for dev in devices:
            selector.register(dev, selectors.EVENT_READ)

        held: set[int] = set()
        active = False

        try:
            while not self._stop_event.is_set():
                for key, _ in selector.select(timeout=0.2):
                    dev = key.fileobj
                    assert isinstance(dev, evdev.InputDevice)
                    try:
                        events = list(dev.read())
                    except OSError:
                        selector.unregister(dev)
                        dev.close()
                        continue

                    for event in events:
                        if event.type != ecodes.EV_KEY or event.value == 2:
                            continue
                        if event.value == 1:
                            held.add(event.code)
                        elif event.value == 0:
                            held.discard(event.code)

                        combo_down = self._target.issubset(held)
                        if combo_down and not active:
                            active = True
                            self.pressed.emit()
                        elif not combo_down and active:
                            active = False
                            self.released.emit()
        finally:
            selector.close()
            for dev in devices:
                try:
                    dev.close()
                except OSError:
                    pass
