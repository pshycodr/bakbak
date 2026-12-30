import ctypes
import queue
import threading
import time
from collections.abc import Callable
from typing import Any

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
from system.hotkey_win32_keys import VK_ESCAPE, safe_parse_win32_chord

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_QUIT = 0x0012
LLKHF_INJECTED = 0x10

_IS_64BIT = ctypes.sizeof(ctypes.c_void_p) == 8
_ULONG_PTR = ctypes.c_uint64 if _IS_64BIT else ctypes.c_uint32
_LRESULT = ctypes.c_int64 if _IS_64BIT else ctypes.c_int32


class _KbdLlHookStruct(ctypes.Structure):
    _fields_ = [
        ("vkCode", ctypes.c_uint32),
        ("scanCode", ctypes.c_uint32),
        ("flags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_int32), ("y", ctypes.c_int32)]


class _Msg(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", ctypes.c_uint32),
        ("wParam", _ULONG_PTR),
        ("lParam", _LRESULT),
        ("time", ctypes.c_uint32),
        ("pt", _Point),
    ]


def _configure_hook_api(user32: Any, kernel32: Any, callback_type: Any) -> None:
    user32.SetWindowsHookExW.argtypes = [
        ctypes.c_int,
        callback_type,
        ctypes.c_void_p,
        ctypes.c_uint32,
    ]
    user32.SetWindowsHookExW.restype = ctypes.c_void_p
    user32.CallNextHookEx.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        _ULONG_PTR,
        ctypes.c_void_p,
    ]
    user32.CallNextHookEx.restype = _LRESULT
    user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
    user32.UnhookWindowsHookEx.restype = ctypes.c_int
    user32.GetMessageW.argtypes = [
        ctypes.POINTER(_Msg),
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_uint,
    ]
    user32.GetMessageW.restype = ctypes.c_int
    user32.PostThreadMessageW.argtypes = [
        ctypes.c_uint32,
        ctypes.c_uint,
        _ULONG_PTR,
        _LRESULT,
    ]
    user32.PostThreadMessageW.restype = ctypes.c_int
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = ctypes.c_uint32


class WindowsHotkeyListener(QThread):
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
        *,
        hands_free_spec: str | None = None,
        hands_free_mode: str | None = None,
        double_tap_ms: int | None = None,
        now_fn: Callable[[], float] | None = None,
    ) -> None:
        super().__init__()
        mode = (
            hands_free_mode if hands_free_mode is not None else settings.hands_free_mode
        )
        raw_hf = (
            hands_free_spec
            if hands_free_spec is not None
            else settings.hands_free_hotkey
        )
        tap_ms = (
            double_tap_ms
            if double_tap_ms is not None
            else settings.hands_free_double_tap_ms
        )
        config = ChordConfig(
            groups=safe_parse_win32_chord(spec or settings.hotkey, HOTKEY),
            settings_groups=safe_parse_win32_chord(
                settings_spec or settings.settings_hotkey, SETTINGS_HOTKEY
            ),
            hands_free_groups=(
                safe_parse_win32_chord(raw_hf)
                if mode == "dedicated_hotkey" and raw_hf
                else []
            ),
            hands_free_mode=mode,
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
        self._event_queue: queue.SimpleQueue[tuple[int, bool] | None] = (
            queue.SimpleQueue()
        )
        self._stop_event = threading.Event()
        self._hook_thread_id: int | None = None
        self._hook_handle: object = None
        self._hook_callback: object = None

    def _emit_events(self, events: list[HotkeyEvent]) -> None:
        emit_hotkey_events(self._callbacks, events)

    def _consume_events(self) -> None:
        while True:
            item = self._event_queue.get()
            if item is None:
                return
            vk_code, is_down = item
            if is_down:
                self._tracker.held.add(vk_code)
                if vk_code == VK_ESCAPE:
                    self.escape_pressed.emit()
            else:
                self._tracker.held.discard(vk_code)
            events = self._tracker.update(
                now=self._now_fn(), trigger_code=vk_code, is_down=is_down
            )
            self._emit_events(events)

    def stop(self) -> None:
        self._stop_event.set()
        windll = getattr(ctypes, "windll", None)
        if windll is not None and self._hook_thread_id is not None:
            windll.user32.PostThreadMessageW(self._hook_thread_id, WM_QUIT, 0, 0)
        self.wait(3000)

    def run(self) -> None:
        windll = getattr(ctypes, "windll", None)
        winfunctype = getattr(ctypes, "WINFUNCTYPE", None)
        if windll is None or winfunctype is None:
            self.failed.emit(
                "Windows low-level keyboard hook is unavailable on this OS"
            )
            return

        callback_type = winfunctype(
            _LRESULT, ctypes.c_int, _ULONG_PTR, ctypes.POINTER(_KbdLlHookStruct)
        )
        user32 = windll.user32
        kernel32 = windll.kernel32
        _configure_hook_api(user32, kernel32, callback_type)

        def hook_proc(code: int, message: int, info_ptr: Any) -> int:
            if code >= 0 and message in (
                WM_KEYDOWN,
                WM_SYSKEYDOWN,
                WM_KEYUP,
                WM_SYSKEYUP,
            ):
                info = info_ptr.contents
                if not (info.flags & LLKHF_INJECTED):
                    is_down = message in (WM_KEYDOWN, WM_SYSKEYDOWN)
                    self._event_queue.put((int(info.vkCode), is_down))
            return int(
                user32.CallNextHookEx(self._hook_handle, code, message, info_ptr)
            )

        self._hook_callback = callback_type(hook_proc)
        self._hook_thread_id = int(kernel32.GetCurrentThreadId())
        hook_handle = user32.SetWindowsHookExW(
            WH_KEYBOARD_LL, self._hook_callback, None, 0
        )
        if not hook_handle:
            self.failed.emit("Failed to register Windows keyboard hook")
            return

        self._hook_handle = hook_handle
        consumer = threading.Thread(target=self._consume_events, daemon=True)
        consumer.start()
        try:
            message = _Msg()
            while not self._stop_event.is_set():
                result = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
                if result in (0, -1):
                    break
        finally:
            user32.UnhookWindowsHookEx(hook_handle)
            self._hook_handle = None
            self._hook_callback = None
            self._event_queue.put(None)
            consumer.join(timeout=2.0)
