import json
import os
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from constants import config
from constants.validation import ConfigValidation, validate_config
from models.catalog import any_model_installed
from system.paths import user_config_dir, user_models_dir

STYLING_OPTIONS = ("casual", "semi-casual", "semi-formal", "formal")
STRUCTURE_OPTIONS = ("prose", "lists")
CONTEXT_OPTIONS = ("general", "email")
THEME_OPTIONS = ("system", "dark", "light")
ENGLISH_ENGINE_OPTIONS = ("whisper", "hima")
HANDS_FREE_MODES = ("double_full", "double_last_key", "dedicated_hotkey", "off")
HANDS_FREE_CANCEL_MODES = ("double_esc", "single_esc")
TRANSLITERATION_ENGINES = ("indic_onnx",)
SIGNATURE_PLACE_OPTIONS = ("new_line", "same_line")
DEFAULT_SIGNATURE_TEXT = "Transcribed from BakBak"
CONFIRM_CANCEL_SECONDS_OPTIONS = (10, 30, 60, 300)
CONFIRM_CANCEL_ASK_OPTIONS = ("pill", "dialog")
KEEP_MODEL_SLOTS = ("cleaner", "detector", "english", "indian", "formatter")
DEFAULT_KEEP_MODEL_SLOTS = ("english", "indian")

_ENV_OVERRIDES = {
    "hotkey": "BAKBAK_HOTKEY",
    "settings_hotkey": "BAKBAK_SETTINGS_HOTKEY",
    "hands_free_hotkey": "BAKBAK_HANDS_FREE_HOTKEY",
    "enabled_languages": "BAKBAK_LANGUAGES",
}


def default_config_path() -> Path:
    return user_config_dir() / "config.json"


def default_models_dir() -> str:
    return str(user_models_dir())


def _default_paste_modifiers() -> tuple[str, ...]:
    if sys.platform == "darwin":
        return ("super",)
    return config.PASTE_MODIFIERS


def _defaults() -> dict[str, Any]:
    return {
        "hotkey": "ctrl+alt+space",
        "settings_hotkey": "ctrl+alt+s",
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
        "engines": {
            "whisper_enabled": True,
            "hima_enabled": True,
            "english_engine": "whisper",
        },
        "pipeline": {
            "cleaner_enabled": True,
            "formatter_enabled": config.ENABLE_FORMATTER,
        },
        "models": {
            "dir": default_models_dir(),
        },
        "ui": {
            "theme": "system",
            "reduce_motion": False,
        },
        "roles": {
            "english": "whisper-small.en",
            "indian": "hima-asr-onnx-int8",
            "other": "",
        },
        "pill": {
            "show_label": True,
        },
        "hands_free": {
            "mode": "double_full",
            "hotkey": "ctrl+alt+h",
            "cancel_mode": "double_esc",
            "double_tap_ms": 400,
            "max_minutes": 10,
        },
        "setup": {
            "completed": False,
        },
        "updates": {
            "last_checked_date": "",
        },
        "post_process": {
            "enabled": False,
            "command": "",
            "timeout_ms": 3000,
            "fallback_on_empty": True,
        },
        "transliteration": {
            "enabled": False,
            "engine": "indic_onnx",
            "onnx_beam_size": 2,
        },
        "labs": {
            "signature_enabled": False,
            "signature_text": DEFAULT_SIGNATURE_TEXT,
            "signature_place": "new_line",
            "confirm_cancel_enabled": False,
            "confirm_cancel_seconds": 30,
            "confirm_cancel_ask": "pill",
            "keep_models_enabled": False,
            "keep_models_slots": list(DEFAULT_KEEP_MODEL_SLOTS),
        },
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


def _sanitize(
    data: dict[str, Any], detect_existing_setup: bool = False
) -> dict[str, Any]:
    out = _defaults()
    if isinstance(data.get("hotkey"), str) and data["hotkey"].strip():
        out["hotkey"] = data["hotkey"].strip()
    if isinstance(data.get("settings_hotkey"), str) and data["settings_hotkey"].strip():
        out["settings_hotkey"] = data["settings_hotkey"].strip()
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

    engines = data.get("engines")
    if isinstance(engines, dict):
        if isinstance(engines.get("whisper_enabled"), bool):
            out["engines"]["whisper_enabled"] = engines["whisper_enabled"]
        if isinstance(engines.get("hima_enabled"), bool):
            out["engines"]["hima_enabled"] = engines["hima_enabled"]
        if engines.get("english_engine") in ENGLISH_ENGINE_OPTIONS:
            out["engines"]["english_engine"] = engines["english_engine"]

    pipeline = data.get("pipeline")
    if isinstance(pipeline, dict):
        if isinstance(pipeline.get("cleaner_enabled"), bool):
            out["pipeline"]["cleaner_enabled"] = pipeline["cleaner_enabled"]
        if isinstance(pipeline.get("formatter_enabled"), bool):
            out["pipeline"]["formatter_enabled"] = pipeline["formatter_enabled"]
            out["enable_formatter"] = pipeline["formatter_enabled"]
    else:
        out["pipeline"]["formatter_enabled"] = out["enable_formatter"]

    models = data.get("models")
    if isinstance(models, dict) and isinstance(models.get("dir"), str):
        raw_dir = models["dir"].strip()
        if raw_dir:
            out["models"]["dir"] = raw_dir

    ui = data.get("ui")
    if isinstance(ui, dict):
        if ui.get("theme") in THEME_OPTIONS:
            out["ui"]["theme"] = ui["theme"]
        if isinstance(ui.get("reduce_motion"), bool):
            out["ui"]["reduce_motion"] = ui["reduce_motion"]

    from core.roles import migrate_roles

    out["roles"] = migrate_roles(
        {
            **data,
            "whisper_model": out["whisper_model"],
            "engines": out["engines"],
        }
    )

    pill = data.get("pill")
    if isinstance(pill, dict) and isinstance(pill.get("show_label"), bool):
        out["pill"]["show_label"] = pill["show_label"]

    hands_free = data.get("hands_free")
    if isinstance(hands_free, dict):
        if hands_free.get("mode") in HANDS_FREE_MODES:
            out["hands_free"]["mode"] = hands_free["mode"]
        if isinstance(hands_free.get("hotkey"), str) and hands_free["hotkey"].strip():
            out["hands_free"]["hotkey"] = hands_free["hotkey"].strip()
        if hands_free.get("cancel_mode") in HANDS_FREE_CANCEL_MODES:
            out["hands_free"]["cancel_mode"] = hands_free["cancel_mode"]
        tap_ms = hands_free.get("double_tap_ms")
        if (
            isinstance(tap_ms, int)
            and not isinstance(tap_ms, bool)
            and 150 <= tap_ms <= 1000
        ):
            out["hands_free"]["double_tap_ms"] = tap_ms
        max_min = hands_free.get("max_minutes")
        if (
            isinstance(max_min, int)
            and not isinstance(max_min, bool)
            and 1 <= max_min <= 60
        ):
            out["hands_free"]["max_minutes"] = max_min

    setup = data.get("setup")
    if isinstance(setup, dict) and isinstance(setup.get("completed"), bool):
        out["setup"]["completed"] = setup["completed"]
    elif detect_existing_setup:
        out["setup"]["completed"] = any_model_installed(
            Path(out["models"]["dir"]).expanduser(),
            out["whisper_model"],
            out["clear_file"],
        )

    updates = data.get("updates")
    if isinstance(updates, dict) and isinstance(updates.get("last_checked_date"), str):
        out["updates"]["last_checked_date"] = updates["last_checked_date"].strip()

    post_process = data.get("post_process")
    if isinstance(post_process, dict):
        if isinstance(post_process.get("enabled"), bool):
            out["post_process"]["enabled"] = post_process["enabled"]
        if isinstance(post_process.get("command"), str):
            out["post_process"]["command"] = post_process["command"].strip()
        timeout_ms = post_process.get("timeout_ms")
        if (
            isinstance(timeout_ms, int)
            and not isinstance(timeout_ms, bool)
            and 100 <= timeout_ms <= 60_000
        ):
            out["post_process"]["timeout_ms"] = timeout_ms
        if isinstance(post_process.get("fallback_on_empty"), bool):
            out["post_process"]["fallback_on_empty"] = post_process["fallback_on_empty"]

    transliteration = data.get("transliteration")
    if isinstance(transliteration, dict):
        if isinstance(transliteration.get("enabled"), bool):
            out["transliteration"]["enabled"] = transliteration["enabled"]
        if transliteration.get("engine") in TRANSLITERATION_ENGINES:
            out["transliteration"]["engine"] = transliteration["engine"]
        beam_size = transliteration.get("onnx_beam_size")
        if (
            isinstance(beam_size, int)
            and not isinstance(beam_size, bool)
            and 1 <= beam_size <= 8
        ):
            out["transliteration"]["onnx_beam_size"] = beam_size

    labs = data.get("labs")
    if isinstance(labs, dict):
        if isinstance(labs.get("signature_enabled"), bool):
            out["labs"]["signature_enabled"] = labs["signature_enabled"]
        if isinstance(labs.get("signature_text"), str):
            out["labs"]["signature_text"] = labs["signature_text"].strip()
        if labs.get("signature_place") in SIGNATURE_PLACE_OPTIONS:
            out["labs"]["signature_place"] = labs["signature_place"]
        if isinstance(labs.get("confirm_cancel_enabled"), bool):
            out["labs"]["confirm_cancel_enabled"] = labs["confirm_cancel_enabled"]
        cancel_seconds = labs.get("confirm_cancel_seconds")
        if (
            isinstance(cancel_seconds, int)
            and not isinstance(cancel_seconds, bool)
            and cancel_seconds in CONFIRM_CANCEL_SECONDS_OPTIONS
        ):
            out["labs"]["confirm_cancel_seconds"] = cancel_seconds
        if labs.get("confirm_cancel_ask") in CONFIRM_CANCEL_ASK_OPTIONS:
            out["labs"]["confirm_cancel_ask"] = labs["confirm_cancel_ask"]
        if isinstance(labs.get("keep_models_enabled"), bool):
            out["labs"]["keep_models_enabled"] = labs["keep_models_enabled"]
        raw_slots = labs.get("keep_models_slots")
        if isinstance(raw_slots, (list, tuple)):
            allowed = set(KEEP_MODEL_SLOTS)
            cleaned = [s for s in raw_slots if isinstance(s, str) and s in allowed]
            out["labs"]["keep_models_slots"] = list(dict.fromkeys(cleaned))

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
            self._data = _sanitize({}, detect_existing_setup=True)
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise TypeError("config root must be a JSON object")
            self._data = _sanitize(raw, detect_existing_setup=True)
        except (OSError, ValueError, TypeError):
            self._backup_invalid()
            self._data = _sanitize({}, detect_existing_setup=True)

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

    def snapshot(self) -> dict[str, Any]:
        return json.loads(json.dumps(self._data))

    def apply_snapshot(self, raw: dict[str, Any]) -> set[str]:
        sanitized = _sanitize(raw)
        changed = self._diff_keys(self._data, sanitized)
        if not changed:
            return set()
        self._data = sanitized
        self.save()
        for listener in list(self._listeners):
            listener(changed)
        return changed

    def _diff_keys(self, old: dict[str, Any], new: dict[str, Any]) -> set[str]:
        changed: set[str] = set()
        for k, v in new.items():
            if isinstance(v, dict) and isinstance(old.get(k), dict):
                for sk, sv in v.items():
                    if old[k].get(sk) != sv:
                        changed.add(f"{k}.{sk}")
            elif old.get(k) != v:
                changed.add(k)
        return changed

    def update(self, **changes: Any) -> set[str]:
        merged = self.snapshot()
        for key, value in changes.items():
            if key == "whisper_enabled":
                merged["engines"]["whisper_enabled"] = value
            elif key == "hima_enabled":
                merged["engines"]["hima_enabled"] = value
            elif key == "english_engine":
                merged["engines"]["english_engine"] = value
            elif key == "cleaner_enabled":
                merged["pipeline"]["cleaner_enabled"] = value
            elif key in ("formatter_enabled", "enable_formatter"):
                merged["pipeline"]["formatter_enabled"] = value
                merged["enable_formatter"] = value
            elif key == "models_dir":
                merged["models"]["dir"] = value
            elif key == "theme":
                merged["ui"]["theme"] = value
            elif key == "pill_show_label":
                merged["pill"]["show_label"] = value
            elif key == "hands_free_mode":
                merged["hands_free"]["mode"] = value
            elif key == "hands_free_hotkey":
                merged["hands_free"]["hotkey"] = value
            elif key == "hands_free_cancel_mode":
                merged["hands_free"]["cancel_mode"] = value
            elif key == "hands_free_double_tap_ms":
                merged["hands_free"]["double_tap_ms"] = value
            elif key == "hands_free_max_minutes":
                merged["hands_free"]["max_minutes"] = value
            elif key == "setup_completed":
                merged["setup"]["completed"] = value
            else:
                merged[key] = value
        return self.apply_snapshot(merged)

    def reset_to_defaults(self) -> set[str]:
        fresh = _defaults()
        fresh["setup"]["completed"] = self.setup_completed
        changed = self._diff_keys(self._data, fresh)
        self._data = fresh
        self.save()
        if changed:
            for listener in list(self._listeners):
                listener(changed)
        return changed

    def validation(self) -> ConfigValidation:
        return validate_config(
            whisper_enabled=self.whisper_enabled,
            hima_enabled=self.hima_enabled,
            english_engine=self.english_engine,
            cleaner_enabled=self.cleaner_enabled,
            formatter_enabled=self.formatter_enabled,
        )

    @property
    def hotkey(self) -> str:
        env = os.environ.get("BAKBAK_HOTKEY", "").strip()
        return env or str(self._data["hotkey"])

    @property
    def settings_hotkey(self) -> str:
        env = os.environ.get("BAKBAK_SETTINGS_HOTKEY", "").strip()
        return env or str(self._data["settings_hotkey"])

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
        return bool(self._data["pipeline"]["formatter_enabled"])

    @property
    def formatter_enabled(self) -> bool:
        return bool(self._data["pipeline"]["formatter_enabled"])

    @property
    def cleaner_enabled(self) -> bool:
        return bool(self._data["pipeline"]["cleaner_enabled"])

    @property
    def whisper_enabled(self) -> bool:
        return bool(self._data["engines"]["whisper_enabled"])

    @property
    def hima_enabled(self) -> bool:
        return bool(self._data["engines"]["hima_enabled"])

    @property
    def english_engine(self) -> str:
        return str(self._data["engines"]["english_engine"])

    @property
    def models_dir(self) -> Path:
        return Path(str(self._data["models"]["dir"])).expanduser()

    @property
    def theme(self) -> str:
        return str(self._data["ui"]["theme"])

    @property
    def reduce_motion(self) -> bool:
        return bool(self._data["ui"].get("reduce_motion", False))

    @property
    def roles(self) -> dict[str, str]:
        raw = self._data.get("roles", {})
        return {
            "english": str(raw.get("english", "")),
            "indian": str(raw.get("indian", "")),
            "other": str(raw.get("other", "")),
        }

    @property
    def pill_show_label(self) -> bool:
        return bool(self._data["pill"]["show_label"])

    @property
    def hands_free_mode(self) -> str:
        return str(self._data["hands_free"]["mode"])

    @property
    def hands_free_hotkey(self) -> str:
        env = os.environ.get("BAKBAK_HANDS_FREE_HOTKEY", "").strip()
        return env or str(self._data["hands_free"]["hotkey"])

    @property
    def hands_free_cancel_mode(self) -> str:
        return str(self._data["hands_free"]["cancel_mode"])

    @property
    def hands_free_double_tap_ms(self) -> int:
        return int(self._data["hands_free"]["double_tap_ms"])

    @property
    def hands_free_max_minutes(self) -> int:
        return int(self._data["hands_free"]["max_minutes"])

    @property
    def setup_completed(self) -> bool:
        return bool(self._data["setup"]["completed"])

    @property
    def last_update_check_date(self) -> str:
        raw = self._data.get("updates", {})
        if not isinstance(raw, dict):
            return ""
        return str(raw.get("last_checked_date", "")).strip()

    def record_update_check_date(self, iso_date: str) -> None:
        cleaned = iso_date.strip()
        if self.last_update_check_date == cleaned:
            return
        updates = self._data.setdefault("updates", {})
        if isinstance(updates, dict):
            updates["last_checked_date"] = cleaned
            self.save()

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

    @property
    def post_process_enabled(self) -> bool:
        return bool(self._data["post_process"]["enabled"])

    @property
    def post_process_command(self) -> str:
        return str(self._data["post_process"]["command"])

    @property
    def post_process_timeout_ms(self) -> int:
        return int(self._data["post_process"]["timeout_ms"])

    @property
    def post_process_fallback_on_empty(self) -> bool:
        return bool(self._data["post_process"]["fallback_on_empty"])

    @property
    def transliteration_enabled(self) -> bool:
        return bool(self._data["transliteration"]["enabled"])

    @property
    def transliteration_engine(self) -> str:
        return str(self._data["transliteration"]["engine"])

    @property
    def indic_onnx_beam_size(self) -> int:
        return int(self._data["transliteration"]["onnx_beam_size"])

    @property
    def signature_enabled(self) -> bool:
        return bool(self._data["labs"]["signature_enabled"])

    @property
    def signature_text(self) -> str:
        return str(self._data["labs"]["signature_text"])

    @property
    def signature_place(self) -> str:
        return str(self._data["labs"]["signature_place"])

    @property
    def confirm_cancel_enabled(self) -> bool:
        return bool(self._data["labs"]["confirm_cancel_enabled"])

    @property
    def confirm_cancel_seconds(self) -> int:
        return int(self._data["labs"]["confirm_cancel_seconds"])

    @property
    def confirm_cancel_ask(self) -> str:
        return str(self._data["labs"]["confirm_cancel_ask"])

    @property
    def keep_models_enabled(self) -> bool:
        return bool(self._data["labs"]["keep_models_enabled"])

    @property
    def keep_models_slots(self) -> tuple[str, ...]:
        return tuple(self._data["labs"]["keep_models_slots"])


settings = Settings()
