import glob
import os
import selectors
import sys
import threading
import time
from typing import Any

if sys.platform.startswith("linux"):
    import grp
    import pwd

    import evdev
    from evdev import ecodes
else:
    grp = None
    pwd = None
    evdev = None
    ecodes = None
from PySide6.QtCore import QThread, Signal

from constants.settings import settings

_GROUPS = {
    "ctrl": ("KEY_LEFTCTRL", "KEY_RIGHTCTRL"),
    "control": ("KEY_LEFTCTRL", "KEY_RIGHTCTRL"),
    "shift": ("KEY_LEFTSHIFT", "KEY_RIGHTSHIFT"),
    "alt": ("KEY_LEFTALT", "KEY_RIGHTALT"),
    "super": ("KEY_LEFTMETA", "KEY_RIGHTMETA"),
    "meta": ("KEY_LEFTMETA", "KEY_RIGHTMETA"),
    "win": ("KEY_LEFTMETA", "KEY_RIGHTMETA"),
}


def parse_chord(spec: str) -> list[frozenset[int]]:
    if ecodes is None:
        return []
    groups: list[frozenset[int]] = []
    for part in spec.lower().replace(" ", "").split("+"):
        names = _GROUPS.get(part, ("KEY_" + part.upper(),))
        codes = {ecodes.ecodes[name] for name in names if name in ecodes.ecodes}
        if not codes:
            raise ValueError(f"Unknown key {part!r} in hotkey {spec!r}")
        groups.append(frozenset(codes))
    return groups


def _group_status() -> str:
    if grp is None or pwd is None:
        return "evdev input groups are Linux-only"
    try:
        info = grp.getgrnam("input")
    except KeyError:
        return "group 'input' does not exist on this system"
    user = pwd.getpwuid(os.getuid()).pw_name
    if info.gr_gid in os.getgroups():
        return "this session HAS the 'input' group"
    if user in info.gr_mem:
        return (
            "you are in the 'input' group in /etc/group, but this login session "
            "does not have it yet -> log out and back in"
        )
    return f"you are NOT in the 'input' group -> sudo usermod -aG input {user}"


class HotkeyListener(QThread):
    """Monitors Linux input devices for push-to-talk and settings key chords."""

    pressed = Signal()
    released = Signal()
    settings_triggered = Signal()
    failed = Signal(str)

    def __init__(
        self, spec: str | None = None, settings_spec: str | None = None
    ) -> None:
        super().__init__()
        self._groups = parse_chord(spec or settings.hotkey)
        self._settings_groups = parse_chord(settings_spec or settings.settings_hotkey)
        self._stop_event = threading.Event()
        self._selector = selectors.DefaultSelector()
        self._devices: dict[str, Any] = {}
        self._held: set[int] = set()
        self._active = False
        self._settings_active = False
        self._report: list[str] = []

    @staticmethod
    def _is_keyboard(device: Any) -> bool:
        assert ecodes is not None
        keys = device.capabilities().get(ecodes.EV_KEY, [])
        return ecodes.KEY_A in keys or ecodes.KEY_SPACE in keys

    @staticmethod
    def _candidate_paths() -> list[str]:
        assert evdev is not None
        paths = set(evdev.list_devices())
        paths.update(glob.glob("/dev/input/event*"))
        return sorted(paths)

    def _scan(self) -> tuple[int, bool]:
        if evdev is None:
            raise RuntimeError("Linux evdev hotkey listener is unavailable on this OS")
        found, denied = 0, False
        report: list[str] = []
        paths = self._candidate_paths()
        if not paths:
            report.append("no /dev/input/event* nodes exist")
        for path in paths:
            if path in self._devices:
                continue
            try:
                device = evdev.InputDevice(path)
            except PermissionError:
                denied = True
                report.append(f"{path}: permission denied")
                continue
            except OSError as exc:
                report.append(f"{path}: cannot open ({exc})")
                continue
            try:
                is_kb = self._is_keyboard(device)
            except OSError as exc:
                report.append(f"{path} '{device.name}': capabilities failed ({exc})")
                device.close()
                continue
            if not is_kb:
                device.close()
                continue
            self._devices[path] = device
            self._selector.register(device, selectors.EVENT_READ, path)
            report.append(f"{path} '{device.name}': OK")
            found += 1
        self._report = report
        return found, denied

    def open(self) -> None:
        found, denied = self._scan()
        if found:
            return
        details = "\n".join(f"  {line}" for line in self._report)
        status = _group_status()
        if denied:
            raise PermissionError(
                f"Cannot read /dev/input/event*.\n  {status}\n  Devices:\n{details}"
            )
        raise RuntimeError(
            f"No keyboard found under /dev/input.\n  {status}\n  Devices:\n{details}"
        )

    def _drop(self, path: str) -> None:
        device = self._devices.pop(path, None)
        if device is None:
            return
        try:
            self._selector.unregister(device)
            device.close()
        except (KeyError, ValueError, OSError):
            pass
        self._held.clear()
        self._update()

    def _update(self) -> None:
        active = all(group & self._held for group in self._groups)
        if active and not self._active:
            self._active = True
            self.pressed.emit()
        elif not active and self._active:
            self._active = False
            self.released.emit()

        settings_active = all(group & self._held for group in self._settings_groups)
        if settings_active and not self._settings_active:
            self._settings_active = True
            self.settings_triggered.emit()
        elif not settings_active and self._settings_active:
            self._settings_active = False

    def _on_key_event(self, event: Any) -> None:
        assert ecodes is not None
        if event.type != ecodes.EV_KEY or event.value == 2:
            return
        if event.value == 1:
            self._held.add(event.code)
        else:
            self._held.discard(event.code)
        self._update()

    def stop(self) -> None:
        self._stop_event.set()
        self.wait(1000)

    def run(self) -> None:
        if not self._devices:
            try:
                self.open()
            except (PermissionError, RuntimeError) as exc:
                self.failed.emit(str(exc))
                return

        last_scan = time.monotonic()
        try:
            while not self._stop_event.is_set():
                for key, _ in self._selector.select(timeout=0.2):
                    dev = key.fileobj
                    assert evdev is not None and isinstance(dev, evdev.InputDevice)
                    try:
                        for event in dev.read():
                            self._on_key_event(event)
                    except OSError:
                        self._drop(key.data)
                if time.monotonic() - last_scan > 5:
                    self._scan()
                    last_scan = time.monotonic()
        finally:
            self._selector.close()
            for dev in list(self._devices.values()):
                try:
                    dev.close()
                except OSError:
                    pass
            self._devices.clear()
