import ctypes
import time
from typing import Any

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
CLIPBOARD_RETRY_COUNT = 5
CLIPBOARD_RETRY_DELAY_SECONDS = 0.02

VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LWIN = 0x5B
VK_V = 0x56

_MODIFIER_VK_CODES: dict[str, int] = {
    "ctrl": VK_CONTROL,
    "control": VK_CONTROL,
    "shift": VK_SHIFT,
    "alt": VK_MENU,
    "super": VK_LWIN,
    "meta": VK_LWIN,
    "win": VK_LWIN,
}

_ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_int32),
        ("dy", ctypes.c_int32),
        ("mouseData", ctypes.c_uint32),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _KeyboardInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_uint16),
        ("wScan", ctypes.c_uint16),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _HardwareInput(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_uint32),
        ("wParamL", ctypes.c_uint16),
        ("wParamH", ctypes.c_uint16),
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [
        ("mi", _MouseInput),
        ("ki", _KeyboardInput),
        ("hi", _HardwareInput),
    ]


class _Input(ctypes.Structure):
    _anonymous_ = ("union",)
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("union", _InputUnion),
    ]


def map_paste_vk_codes(modifiers: list[str]) -> list[int]:
    codes: list[int] = []
    for modifier in modifiers:
        vk_code = _MODIFIER_VK_CODES.get(modifier.lower())
        if vk_code is not None:
            codes.append(vk_code)
    return codes


def build_paste_key_events(modifiers: list[str]) -> list[tuple[int, bool]]:
    mod_codes = map_paste_vk_codes(modifiers)
    events: list[tuple[int, bool]] = [(code, False) for code in mod_codes]
    events.append((VK_V, False))
    events.append((VK_V, True))
    events.extend((code, True) for code in reversed(mod_codes))
    return events


def _open_clipboard(user32: Any) -> bool:
    for attempt in range(CLIPBOARD_RETRY_COUNT):
        if user32.OpenClipboard(None):
            return True
        if attempt + 1 < CLIPBOARD_RETRY_COUNT:
            time.sleep(CLIPBOARD_RETRY_DELAY_SECONDS)
    return False


def _configure_clipboard_api(user32: Any, kernel32: Any) -> None:
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_int
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = ctypes.c_int
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = ctypes.c_int

    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_int
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.restype = ctypes.c_void_p


def copy_to_clipboard_win32(text: str) -> bool:
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return False
    user32 = windll.user32
    kernel32 = windll.kernel32
    _configure_clipboard_api(user32, kernel32)
    if not _open_clipboard(user32):
        return False

    encoded = text.encode("utf-16-le") + b"\x00\x00"
    handle = None
    try:
        if not user32.EmptyClipboard():
            return False
        handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        if not handle:
            return False
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return False
        ctypes.memmove(pointer, encoded, len(encoded))
        kernel32.GlobalUnlock(handle)
        if not user32.SetClipboardData(CF_UNICODETEXT, handle):
            return False
        handle = None
        return True
    finally:
        if handle:
            kernel32.GlobalFree(handle)
        user32.CloseClipboard()


def paste_win32(modifiers: list[str]) -> bool:
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return False
    events = build_paste_key_events(modifiers)
    input_array = (_Input * len(events))()
    for index, (vk_code, is_key_up) in enumerate(events):
        flags = KEYEVENTF_KEYUP if is_key_up else 0
        input_array[index].type = INPUT_KEYBOARD
        input_array[index].ki = _KeyboardInput(
            wVk=vk_code, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0
        )
    send_input = windll.user32.SendInput
    send_input.argtypes = [ctypes.c_uint, ctypes.c_void_p, ctypes.c_int]
    send_input.restype = ctypes.c_uint
    sent = int(send_input(len(events), input_array, ctypes.sizeof(_Input)))
    return sent == len(events)
