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
    """Monitors Linux input devices for push-to-talk, hands-free, and settings chords."""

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
        self._groups = _safe_parse_chord(spec or settings.hotkey, HOTKEY)
        self._settings_groups = _safe_parse_chord(
            settings_spec or settings.settings_hotkey, SETTINGS_HOTKEY
        )
        hf_mode = (
            hands_free_mode if hands_free_mode is not None else settings.hands_free_mode
        )
        self._hands_free_mode = hf_mode
        raw_hf_spec = (
            hands_free_spec
            if hands_free_spec is not None
            else settings.hands_free_hotkey
        )
        self._hands_free_groups = (
            _safe_parse_chord(raw_hf_spec)
            if hf_mode == "dedicated_hotkey" and raw_hf_spec
            else []
        )
        tap_ms = (
            double_tap_ms
            if double_tap_ms is not None
            else settings.hands_free_double_tap_ms
        )
        self._double_tap_seconds = tap_ms / 1000.0
        self._now_fn = now_fn or time.monotonic
        self._stop_event = threading.Event()
        self._selector = selectors.DefaultSelector()
        self._devices: dict[str, Any] = {}
        self._held: set[int] = set()
        self._active = False
        self._settings_active = False
        self._hands_free_active = False
        self._last_key_released_at: float | None = None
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
        self._last_key_released_at = None
        self._update()

    def modifiers_held(self) -> bool:
        return len(self._groups) > 1 and all(
            group & self._held for group in self._groups[:-1]
        )

    def _update(self, trigger_code: int | None = None, is_down: bool = False) -> None:
        now = self._now_fn()
        active = bool(self._groups) and all(
            group & self._held for group in self._groups
        )
        mods_held = self.modifiers_held()
        last_group = self._groups[-1] if self._groups else frozenset()

        if active and not self._active:
            self._active = True
            self.pressed.emit()
            if (
                self._hands_free_mode == "double_last_key"
                and mods_held
                and trigger_code in last_group
                and is_down
                and self._last_key_released_at is not None
                and now - self._last_key_released_at <= self._double_tap_seconds
            ):
                self._last_key_released_at = None
                self.hands_free_last_key_double.emit()
        elif not active and self._active:
            self._active = False
            only_last_key = mods_held and trigger_code in last_group and not is_down
            if self._hands_free_mode == "double_last_key" and only_last_key:
                self._last_key_released_at = now
            else:
                self._last_key_released_at = None
            self.released_with_mods.emit(only_last_key)
            self.released.emit()
        elif not mods_held:
            self._last_key_released_at = None

        if self._hands_free_groups:
            hf_active = all(group & self._held for group in self._hands_free_groups)
            if hf_active and not self._hands_free_active:
                self._hands_free_active = True
                self.hands_free_toggled.emit()
            elif not hf_active and self._hands_free_active:
                self._hands_free_active = False

        settings_active = bool(self._settings_groups) and all(
            group & self._held for group in self._settings_groups
        )
        if settings_active and not self._settings_active:
            self._settings_active = True
            self.settings_triggered.emit()
        elif not settings_active and self._settings_active:
            self._settings_active = False

    def _on_key_event(self, event: Any) -> None:
        assert ecodes is not None
        if event.type != ecodes.EV_KEY or event.value == 2:
            return
        is_down = event.value == 1
        if is_down:
            self._held.add(event.code)
            if event.code == ecodes.KEY_ESC:
                self.escape_pressed.emit()
        else:
            self._held.discard(event.code)
        self._update(trigger_code=event.code, is_down=is_down)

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
