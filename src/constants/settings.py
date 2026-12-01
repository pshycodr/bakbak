import json
import os
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from constants import config

STYLING_OPTIONS = ("casual", "semi-casual", "semi-formal", "formal")
STRUCTURE_OPTIONS = ("prose", "lists")
CONTEXT_OPTIONS = ("general", "email")

_ENV_OVERRIDES = {
    "hotkey": "BAKBAK_HOTKEY",
    "enabled_languages": "BAKBAK_LANGUAGES",
}


def default_config_path() -> Path:
    base = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
    )
    if base.name != "bakbak":
        base = base / "bakbak"
    return base / "config.json"


def _default_paste_modifiers() -> tuple[str, ...]:
    if sys.platform == "darwin":
        return ("super",)
    return config.PASTE_MODIFIERS


def _defaults() -> dict[str, Any]:
    return {
        "hotkey": "ctrl+alt+space",
        "auto_paste": config.AUTO_PASTE,
        "paste_modifiers": list(_default_paste_modifiers()),
        "start_at_login": config.START_AT_LOGIN,
        "input_device": config.INPUT_DEVICE,
        "enabled_languages": list(config.DEFAULT_ENABLED_LANGUAGES),
        "fallback_language": config.FALLBACK_LANGUAGE,
        "enable_formatter": config.ENABLE_FORMATTER,
        "s1_default_styling": config.S1_DEFAULT_STYLING,
        "s1_styling": config.S1_STYLING,
        "s1_structure": config.S1_STRUCTURE,
        "s1_context": config.S1_CONTEXT,
        "clear_file": config.CLEAR_FILE,
        "show_live_transcript": config.SHOW_LIVE_TRANSCRIPT,
        "bubble_bottom_margin": config.BUBBLE_BOTTOM_MARGIN,
        "whisper_model": config.WISPER_MODEL_TRANSCRIPTION,
    }


def _sanitize_languages(raw: Any) -> list[str]:
    if not isinstance(raw, (list, tuple, set, frozenset)):
        return list(config.DEFAULT_ENABLED_LANGUAGES)
    allowed = set(config.SUPPORTED_LANGUAGES)
    cleaned = [lang for lang in raw if isinstance(lang, str) and lang in allowed]
    ordered = list(dict.fromkeys(cleaned))
    return ordered or list(config.DEFAULT_ENABLED_LANGUAGES)


def _sanitize_modifiers(raw: Any) -> list[str]:
    if not isinstance(raw, (list, tuple)):
        return list(_default_paste_modifiers())
    mods = tuple(
        m for m in raw if isinstance(m, str) and m in ("ctrl", "shift", "super")
    )
    if mods in (("ctrl",), ("ctrl", "shift"), ("super",)):
        return list(mods)
    return list(_default_paste_modifiers())


def _sanitize(data: dict[str, Any]) -> dict[str, Any]:
    out = _defaults()
    if isinstance(data.get("hotkey"), str) and data["hotkey"].strip():
        out["hotkey"] = data["hotkey"].strip()
    if isinstance(data.get("auto_paste"), bool):
        out["auto_paste"] = data["auto_paste"]
    out["paste_modifiers"] = _sanitize_modifiers(data.get("paste_modifiers"))
    if isinstance(data.get("start_at_login"), bool):
        out["start_at_login"] = data["start_at_login"]
    dev = data.get("input_device")
    if dev is None or (isinstance(dev, str) and dev.strip()):
        out["input_device"] = dev.strip() if isinstance(dev, str) else None

    langs = _sanitize_languages(data.get("enabled_languages"))
    out["enabled_languages"] = langs
    fallback = data.get("fallback_language")
    if isinstance(fallback, str) and fallback in langs:
        out["fallback_language"] = fallback
    elif config.FALLBACK_LANGUAGE in langs:
        out["fallback_language"] = config.FALLBACK_LANGUAGE
    else:
        out["fallback_language"] = langs[0]

    if isinstance(data.get("enable_formatter"), bool):
        out["enable_formatter"] = data["enable_formatter"]
    if data.get("s1_default_styling") in STYLING_OPTIONS:
        out["s1_default_styling"] = data["s1_default_styling"]
    if data.get("s1_styling") in ("auto", *STYLING_OPTIONS):
        out["s1_styling"] = data["s1_styling"]
    if data.get("s1_structure") in ("auto", *STRUCTURE_OPTIONS):
        out["s1_structure"] = data["s1_structure"]
    if data.get("s1_context") in ("auto", *CONTEXT_OPTIONS):
        out["s1_context"] = data["s1_context"]
    if data.get("clear_file") in config.CLEAR_FILES:
        out["clear_file"] = data["clear_file"]
    if isinstance(data.get("show_live_transcript"), bool):
        out["show_live_transcript"] = data["show_live_transcript"]
    margin = data.get("bubble_bottom_margin")
    if isinstance(margin, int) and not isinstance(margin, bool) and 8 <= margin <= 300:
        out["bubble_bottom_margin"] = margin
    if data.get("whisper_model") in config.WHISPER_ENGLISH_MODELS:
        out["whisper_model"] = data["whisper_model"]
    return out


class Settings:
    """Single source of truth for BakBak configuration with atomic JSON persistence."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_config_path()
        self._data: dict[str, Any] = _defaults()
        self._listeners: list[Callable[[set[str]], None]] = []
        self.reload()

    @property
    def path(self) -> Path:
        return self._path

    def subscribe(self, callback: Callable[[set[str]], None]) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def env_override(self, key: str) -> str | None:
        env_name = _ENV_OVERRIDES.get(key)
        if env_name and os.environ.get(env_name, "").strip():
            return env_name
        return None

    def reload(self) -> None:
        if not self._path.exists():
            self._data = _defaults()
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise TypeError("config root must be a JSON object")
            self._data = _sanitize(raw)
        except (OSError, ValueError, TypeError):
            self._backup_invalid()
            self._data = _defaults()

    def _backup_invalid(self) -> None:
        if not self._path.exists():
            return
        stamp = time.strftime("%Y%m%d_%H%M%S")
        backup = self._path.with_name(f"config.invalid.{stamp}.json")
        try:
            shutil.copy2(self._path, backup)
        except OSError:
            pass

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=self._path.parent, prefix=".config_", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self._data, handle, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self._path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def update(self, **changes: Any) -> set[str]:
        merged = {**self._data, **changes}
        sanitized = _sanitize(merged)
        changed = {k for k, v in sanitized.items() if self._data.get(k) != v}
        if not changed:
            return set()
        self._data = sanitized
        self.save()
        for listener in list(self._listeners):
            listener(changed)
        return changed

    def reset_to_defaults(self) -> set[str]:
        fresh = _defaults()
        changed = {k for k, v in fresh.items() if self._data.get(k) != v}
        self._data = fresh
        self.save()
        if changed:
            for listener in list(self._listeners):
                listener(changed)
        return changed

    @property
    def hotkey(self) -> str:
        env = os.environ.get("BAKBAK_HOTKEY", "").strip()
        return env or str(self._data["hotkey"])

    @property
    def auto_paste(self) -> bool:
        return bool(self._data["auto_paste"])

    @property
    def paste_modifiers(self) -> tuple[str, ...]:
        return tuple(self._data["paste_modifiers"])

    @property
    def start_at_login(self) -> bool:
        return bool(self._data["start_at_login"])

    @property
    def input_device(self) -> str | None:
        return self._data["input_device"]

    @property
    def enabled_languages(self) -> frozenset[str]:
        env = os.environ.get("BAKBAK_LANGUAGES", "").strip()
        if env:
            parsed = _sanitize_languages([p.strip() for p in env.split(",")])
            return frozenset(parsed)
        return frozenset(self._data["enabled_languages"])

    @property
    def enabled_languages_list(self) -> list[str]:
        env = os.environ.get("BAKBAK_LANGUAGES", "").strip()
        if env:
            return _sanitize_languages([p.strip() for p in env.split(",")])
        return list(self._data["enabled_languages"])

    @property
    def fallback_language(self) -> str:
        enabled = self.enabled_languages_list
        fb = str(self._data["fallback_language"])
        if fb in enabled:
            return fb
        return "en" if "en" in enabled else enabled[0]

    @property
    def enable_formatter(self) -> bool:
        return bool(self._data["enable_formatter"])

    @property
    def s1_default_styling(self) -> str:
        return str(self._data["s1_default_styling"])

    @property
    def s1_styling(self) -> str:
        return str(self._data["s1_styling"])

    @property
    def s1_structure(self) -> str:
        return str(self._data["s1_structure"])

    @property
    def s1_context(self) -> str:
        return str(self._data["s1_context"])

    @property
    def clear_file(self) -> str:
        return str(self._data["clear_file"])

    @property
    def show_live_transcript(self) -> bool:
        return bool(self._data["show_live_transcript"])

    @property
    def bubble_bottom_margin(self) -> int:
        return int(self._data["bubble_bottom_margin"])

    @property
    def whisper_model(self) -> str:
        return str(self._data["whisper_model"])


settings = Settings()
