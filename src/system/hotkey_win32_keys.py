import logging

LOGGER = logging.getLogger(__name__)

VK_ESCAPE = 0x1B

WIN32_MODIFIER_GROUPS: dict[str, tuple[int, ...]] = {
    "ctrl": (0xA2, 0xA3, 0x11),
    "control": (0xA2, 0xA3, 0x11),
    "shift": (0xA0, 0xA1, 0x10),
    "alt": (0xA4, 0xA5, 0x12),
    "super": (0x5B, 0x5C),
    "meta": (0x5B, 0x5C),
    "win": (0x5B, 0x5C),
}

WIN32_SPECIAL_KEYS: dict[str, int] = {
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "backspace": 0x08,
    "capslock": 0x14,
    "esc": VK_ESCAPE,
    "escape": VK_ESCAPE,
    "minus": 0xBD,
    "equal": 0xBB,
    "comma": 0xBC,
    "dot": 0xBE,
    "slash": 0xBF,
    "semicolon": 0xBA,
    "apostrophe": 0xDE,
    "leftbrace": 0xDB,
    "rightbrace": 0xDD,
    "backslash": 0xDC,
    "grave": 0xC0,
}


def _single_vk_code(name: str) -> int | None:
    if name in WIN32_SPECIAL_KEYS:
        return WIN32_SPECIAL_KEYS[name]
    if len(name) == 1 and "a" <= name <= "z":
        return ord(name.upper())
    if len(name) == 1 and "0" <= name <= "9":
        return ord(name)
    if name.startswith("f") and name[1:].isdigit():
        function_index = int(name[1:])
        if 1 <= function_index <= 12:
            return 0x70 + function_index - 1
    return None


def parse_win32_chord(spec: str) -> list[frozenset[int]]:
    groups: list[frozenset[int]] = []
    for part in spec.lower().replace(" ", "").split("+"):
        if part in WIN32_MODIFIER_GROUPS:
            groups.append(frozenset(WIN32_MODIFIER_GROUPS[part]))
            continue
        code = _single_vk_code(part)
        if code is None:
            raise ValueError(f"Unknown key {part!r} in hotkey {spec!r}")
        groups.append(frozenset((code,)))
    return groups


def safe_parse_win32_chord(spec: str, fallback: str = "") -> list[frozenset[int]]:
    try:
        return parse_win32_chord(spec)
    except ValueError as error:
        LOGGER.warning(
            "Invalid hotkey %r (%s); using fallback %r", spec, error, fallback
        )
        if not fallback or fallback == spec:
            return []
        try:
            return parse_win32_chord(fallback)
        except ValueError as fallback_error:
            LOGGER.warning("Invalid fallback hotkey %r (%s)", fallback, fallback_error)
            return []
