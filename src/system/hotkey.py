import glob
import logging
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

from constants.config import HOTKEY, SETTINGS_HOTKEY
from constants.settings import settings
from system.hotkey_state import (
    ChordConfig,
    ChordTracker,
    HotkeyCallbacks,
    HotkeyEvent,
    emit_hotkey_events,
)

LOGGER = logging.getLogger(__name__)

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


def _safe_parse_chord(spec: str, fallback: str = "") -> list[frozenset[int]]:
    try:
        return parse_chord(spec)
    except ValueError as error:
        LOGGER.warning(
            "Invalid hotkey %r (%s); using fallback %r", spec, error, fallback
        )
        if not fallback or fallback == spec:
            return []
        try:
            return parse_chord(fallback)
        except ValueError as fallback_error:
            LOGGER.warning("Invalid fallback hotkey %r (%s)", fallback, fallback_error)
            return []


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
    pressed = Signal()
    released = Signal()
    released_with_mods = Signal(bool)
    hands_free_toggled = Signal()
    hands_free_last_key_double = Signal()
    escape_pressed = Signal()
    settings_triggered = Signal()
    failed = Signal(str)

    def __init__(
        self,
        spec: str | None = None,
        settings_spec: str | None = None,
        hands_free_spec: str | None = None,
        hands_free_mode: str | None = None,
        double_tap_ms: int | None = None,
        now_fn: Any = None,
    ) -> None:
        super().__init__()
        hf_mode = (
            settings.hands_free_mode if hands_free_mode is None else hands_free_mode
        )
        raw_hf_spec = (
            settings.hands_free_hotkey if hands_free_spec is None else hands_free_spec
        )
        tap_ms = (
            settings.hands_free_double_tap_ms
            if double_tap_ms is None
            else double_tap_ms
        )
        config = ChordConfig(
            groups=_safe_parse_chord(spec or settings.hotkey, HOTKEY),
            settings_groups=_safe_parse_chord(
                settings_spec or settings.settings_hotkey, SETTINGS_HOTKEY
            ),
            hands_free_groups=(
                _safe_parse_chord(raw_hf_spec)
                if hf_mode == "dedicated_hotkey" and raw_hf_spec
                else []
            ),
            hands_free_mode=hf_mode,
            double_tap_seconds=tap_ms / 1000.0,
        )
        self._tracker = ChordTracker(config)
        self._callbacks = HotkeyCallbacks(
            on_pressed=self.pressed.emit,
            on_released=self.released.emit,
            on_released_with_mods=self.released_with_mods.emit,
            on_hands_free_toggled=self.hands_free_toggled.emit,
            on_hands_free_last_key_double=self.hands_free_last_key_double.emit,
            on_settings_triggered=self.settings_triggered.emit,
        )
        self._now_fn = now_fn or time.monotonic
        self._stop_event = threading.Event()
        self._selector = selectors.DefaultSelector()
        self._devices: dict[str, Any] = {}
        self._report: list[str] = []

    @property
    def _groups(self) -> list[frozenset[int]]:
        return self._tracker.groups

    @_groups.setter
    def _groups(self, value: list[frozenset[int]]) -> None:
        self._tracker.groups = value

    @property
    def _settings_groups(self) -> list[frozenset[int]]:
        return self._tracker.settings_groups

    @_settings_groups.setter
    def _settings_groups(self, value: list[frozenset[int]]) -> None:
        self._tracker.settings_groups = value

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

    def _emit_events(self, events: list[HotkeyEvent]) -> None:
        emit_hotkey_events(self._callbacks, events)

    def _drop(self, path: str) -> None:
        device = self._devices.pop(path, None)
        if device is None:
            return
        try:
            self._selector.unregister(device)
            device.close()
        except (KeyError, ValueError, OSError):
            pass
        self._emit_events(self._tracker.clear_held(self._now_fn()))

    def modifiers_held(self) -> bool:
        return self._tracker.modifiers_held()

    def _on_key_event(self, event: Any) -> None:
        assert ecodes is not None
        if event.type != ecodes.EV_KEY or event.value == 2:
            return
        is_down = event.value == 1
        if is_down:
            self._tracker.held.add(event.code)
            if event.code == ecodes.KEY_ESC:
                self.escape_pressed.emit()
        else:
            self._tracker.held.discard(event.code)
        events = self._tracker.update(
            now=self._now_fn(), trigger_code=event.code, is_down=is_down
        )
        self._emit_events(events)

    def stop(self) -> None:
        self._stop_event.set()
        self.wait(3000)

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
                    except BlockingIOError:
                        continue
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
