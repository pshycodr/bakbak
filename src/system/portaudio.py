import ctypes
import ctypes.util
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import sounddevice as sd
else:
    sd = None

_BUNDLED_LIBRARY_NAME = "libportaudio.so.2"
_BUNDLED_ALSA_NAME = "libasound.so.2"
_loaded_handles: list[Any] = []
_sounddevice: Any = None


def _bundled_library(name: str) -> Path | None:
    if not sys.platform.startswith("linux"):
        return None
    candidate = Path(sys.executable).resolve().parent / "lib" / name
    return candidate if candidate.is_file() else None


def bundled_portaudio_path() -> Path | None:
    return _bundled_library(_BUNDLED_LIBRARY_NAME)


def mapped_portaudio_paths() -> list[str]:
    if not sys.platform.startswith("linux"):
        return []
    try:
        maps = Path("/proc/self/maps").read_text(encoding="utf-8")
    except OSError:
        return []
    paths: set[str] = set()
    for line in maps.splitlines():
        parts = line.split()
        if len(parts) >= 6 and "libportaudio" in parts[-1]:
            paths.add(parts[-1].removesuffix(" (deleted)"))
    return sorted(paths)


def _preload_bundled_portaudio(bundled: Path) -> None:
    bundled_alsa = _bundled_library(_BUNDLED_ALSA_NAME)
    if bundled_alsa is not None and ctypes.util.find_library("asound") is None:
        _loaded_handles.append(ctypes.CDLL(str(bundled_alsa), mode=os.RTLD_GLOBAL))
    _loaded_handles.append(ctypes.CDLL(str(bundled), mode=os.RTLD_GLOBAL))


def load_sounddevice() -> Any:
    global _sounddevice
    if _sounddevice is not None:
        return _sounddevice

    bundled = bundled_portaudio_path()
    if bundled is None:
        import sounddevice

        _sounddevice = sounddevice
        return sounddevice

    _preload_bundled_portaudio(bundled)
    original_find_library = ctypes.util.find_library

    def find_library(name: str) -> str | None:
        if name == "portaudio":
            return str(bundled)
        return original_find_library(name)

    ctypes.util.find_library = find_library
    try:
        import sounddevice
    finally:
        ctypes.util.find_library = original_find_library

    _sounddevice = sounddevice
    return sounddevice


if not TYPE_CHECKING:
    sd = load_sounddevice()
