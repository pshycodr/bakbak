import os
import shutil
import subprocess
import sys
import time

from constants.settings import settings
from system.output_win32 import copy_to_clipboard_win32, paste_win32

_KEYCODES = {
    "ctrl": 29,
    "shift": 42,
    "alt": 56,
    "super": 125,
    "meta": 125,
    "win": 125,
}
_KEY_V = 47


def _is_wayland() -> bool:
    return bool(os.environ.get("WAYLAND_DISPLAY"))


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("LD_LIBRARY_PATH", None)
    return env


def _run(cmd: list[str], text: str | None = None) -> bool:
    if shutil.which(cmd[0]) is None:
        return False
    try:
        subprocess.run(
            cmd,
            input=text.encode() if text is not None else None,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=True,
            env=_subprocess_env(),
        )
        return True
    except (subprocess.SubprocessError, OSError):
        return False


def copy_to_clipboard(text: str) -> bool:
    if sys.platform == "win32":
        return copy_to_clipboard_win32(text)
    commands: list[list[str]] = []
    if _is_wayland():
        commands.append(["wl-copy"])
    commands.extend(
        [["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    )
    return any(_run(cmd, text) for cmd in commands)


def _paste_commands() -> list[list[str]]:
    mods = list(settings.paste_modifiers)
    wtype = ["wtype"]
    for mod in mods:
        wtype.extend(["-M", mod])
    wtype.append("v")
    for mod in reversed(mods):
        wtype.extend(["-m", mod])

    xdotool = ["xdotool", "key", "+".join([*mods, "v"])]
    commands = [wtype, xdotool]
    if all(mod in _KEYCODES for mod in mods):
        keys = [f"{_KEYCODES[mod]}:1" for mod in mods] + [
            f"{_KEY_V}:1",
            f"{_KEY_V}:0",
        ]
        keys.extend(f"{_KEYCODES[mod]}:0" for mod in reversed(mods))
        ydotool = ["ydotool", "key", *keys]
        commands = (
            [wtype, ydotool, xdotool] if _is_wayland() else [xdotool, ydotool, wtype]
        )
    elif not _is_wayland():
        commands = [xdotool, wtype]
    return commands


def paste() -> bool:
    time.sleep(0.12)
    if sys.platform == "win32":
        return paste_win32(list(settings.paste_modifiers))
    return any(_run(cmd) for cmd in _paste_commands())


def deliver(text: str) -> bool:
    """Copy text to the clipboard and optionally paste into the focused window."""
    copied = copy_to_clipboard(text)
    if copied and settings.auto_paste:
        return paste()
    return copied
