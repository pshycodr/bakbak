import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from constants.settings import Settings
from models.lazy import OnDemand

_APP = QCoreApplication.instance() or QCoreApplication([])


class SettingsTests(unittest.TestCase):
    def test_save_and_reload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            s1 = Settings(cfg)
            self.assertEqual(s1.hotkey, "ctrl+alt+space")
            self.assertEqual(s1.enabled_languages_list, ["en", "hi", "bn"])

            s1.update(
                hotkey="ctrl+shift+space",
                auto_paste=False,
                enabled_languages=["hi", "bn"],
                fallback_language="hi",
                clear_file="clear-natural.onnx",
                whisper_model="medium.en",
                bubble_bottom_margin=96,
            )

            s2 = Settings(cfg)
            self.assertEqual(s2.hotkey, "ctrl+shift+space")
            self.assertFalse(s2.auto_paste)
            self.assertEqual(s2.enabled_languages_list, ["hi", "bn"])
            self.assertEqual(s2.fallback_language, "hi")
            self.assertEqual(s2.clear_file, "clear-natural.onnx")
            self.assertEqual(s2.whisper_model, "medium.en")
            self.assertEqual(s2.bubble_bottom_margin, 96)

    def test_invalid_json_keeps_backup_and_uses_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            cfg.write_text("{not valid json", encoding="utf-8")

            s = Settings(cfg)
            self.assertEqual(s.hotkey, "ctrl+alt+space")
            self.assertEqual(s.whisper_model, "small.en")
            backups = list(Path(tmp).glob("config.invalid.*.json"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "{not valid json")

    def test_env_overrides_take_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            s = Settings(cfg)
            s.update(hotkey="ctrl+alt+a", enabled_languages=["en"])

            with patch.dict(
                os.environ,
                {"BAKBAK_HOTKEY": "super+space", "BAKBAK_LANGUAGES": "hi,ta"},
            ):
                self.assertEqual(s.hotkey, "super+space")
                self.assertEqual(s.env_override("hotkey"), "BAKBAK_HOTKEY")
                self.assertEqual(s.enabled_languages, frozenset({"hi", "ta"}))
                self.assertEqual(
                    s.env_override("enabled_languages"), "BAKBAK_LANGUAGES"
                )
                self.assertEqual(s.fallback_language, "hi")

    def test_mark_stale_defers_while_pinned(self) -> None:
        loads = 0
        unloads = 0

        class Dummy:
            def unload(self) -> None:
                nonlocal unloads
                unloads += 1

        def load() -> Dummy:
            nonlocal loads
            loads += 1
            return Dummy()

        od = OnDemand("dummy", load, keep=True)
        od.acquire()
        self.assertEqual(loads, 1)
        od.mark_stale()
        self.assertEqual(unloads, 0)
        od.release()
        self.assertEqual(unloads, 1)
        od.acquire()
        self.assertEqual(loads, 2)

    def test_mark_stale_defers_while_call_is_running(self) -> None:
        events: list[str] = []

        class Dummy:
            def format(self, text: str) -> str:
                events.append("format_start")
                od.mark_stale()
                events.append("format_end")
                return text.upper()

            def unload(self) -> None:
                events.append("unload")

        od = OnDemand("dummy", Dummy, keep=True)
        result = od.format("hello")
        self.assertEqual(result, "HELLO")
        self.assertEqual(events, ["format_start", "format_end", "unload"])

    def test_nested_acquire_keeps_model_pinned_until_last_release(self) -> None:
        unloads = 0

        class Dummy:
            def unload(self) -> None:
                nonlocal unloads
                unloads += 1

        od = OnDemand("dummy", Dummy, keep=True)
        od.acquire()
        od.acquire()
        od.mark_stale()
        od.release()
        self.assertEqual(unloads, 0)
        od.release()
        self.assertEqual(unloads, 1)

    def test_old_config_gets_new_defaults_and_migrates_formatter(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            cfg.write_text(
                json.dumps(
                    {
                        "hotkey": "ctrl+alt+x",
                        "enable_formatter": False,
                        "whisper_model": "base.en",
                    }
                ),
                encoding="utf-8",
            )
            s = Settings(cfg)
            self.assertEqual(s.hotkey, "ctrl+alt+x")
            self.assertEqual(s.whisper_model, "base.en")
            self.assertTrue(s.whisper_enabled)
            self.assertTrue(s.hima_enabled)
            self.assertEqual(s.english_engine, "whisper")
            self.assertTrue(s.cleaner_enabled)
            self.assertFalse(s.formatter_enabled)
            self.assertEqual(s.theme, "system")
            self.assertFalse(s.post_process_enabled)
            self.assertEqual(s.post_process_command, "")
            self.assertEqual(s.post_process_timeout_ms, 3000)
            self.assertTrue(s.post_process_fallback_on_empty)

    def test_post_process_sanitization_and_persistence(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "post_process": {
                            "enabled": True,
                            "command": "  /usr/bin/cat  ",
                            "timeout_ms": 50,
                            "fallback_on_empty": False,
                        }
                    }
                ),
                encoding="utf-8",
            )
            loaded = Settings(config_path)
            self.assertTrue(loaded.post_process_enabled)
            self.assertEqual(loaded.post_process_command, "/usr/bin/cat")
            self.assertEqual(loaded.post_process_timeout_ms, 3000)
            self.assertFalse(loaded.post_process_fallback_on_empty)

            loaded.update(post_process={"timeout_ms": 5000})
            reloaded = Settings(config_path)
            self.assertEqual(reloaded.post_process_timeout_ms, 5000)

    def test_signature_sanitization_and_persistence(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            defaults = Settings(config_path)
            self.assertFalse(defaults.signature_enabled)
            self.assertEqual(defaults.signature_text, "Transcribed from BakBak")
            self.assertEqual(defaults.signature_place, "new_line")

            config_path.write_text(
                json.dumps(
                    {
                        "labs": {
                            "signature_enabled": True,
                            "signature_text": "  — My Signature  ",
                            "signature_place": "invalid_value",
                        }
                    }
                ),
                encoding="utf-8",
            )
            loaded = Settings(config_path)
            self.assertTrue(loaded.signature_enabled)
            self.assertEqual(loaded.signature_text, "— My Signature")
            self.assertEqual(loaded.signature_place, "new_line")

            loaded.update(
                labs={
                    "signature_enabled": True,
                    "signature_text": "Dictated with BakBak",
                    "signature_place": "same_line",
                }
            )
            reloaded = Settings(config_path)
            self.assertEqual(reloaded.signature_text, "Dictated with BakBak")
            self.assertEqual(reloaded.signature_place, "same_line")

    def test_confirm_cancel_sanitization_and_persistence(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            defaults = Settings(config_path)
            self.assertFalse(defaults.confirm_cancel_enabled)
            self.assertEqual(defaults.confirm_cancel_seconds, 30)
            self.assertEqual(defaults.confirm_cancel_ask, "pill")

            config_path.write_text(
                json.dumps(
                    {
                        "labs": {
                            "confirm_cancel_enabled": True,
                            "confirm_cancel_seconds": 999,
                            "confirm_cancel_ask": "toast",
                        }
                    }
                ),
                encoding="utf-8",
            )
            loaded = Settings(config_path)
            self.assertTrue(loaded.confirm_cancel_enabled)
            self.assertEqual(loaded.confirm_cancel_seconds, 30)
            self.assertEqual(loaded.confirm_cancel_ask, "pill")

            loaded.update(
                labs={
                    "confirm_cancel_enabled": True,
                    "confirm_cancel_seconds": 300,
                    "confirm_cancel_ask": "dialog",
                }
            )
            reloaded = Settings(config_path)
            self.assertEqual(reloaded.confirm_cancel_seconds, 300)
            self.assertEqual(reloaded.confirm_cancel_ask, "dialog")

    def test_keep_models_sanitization_and_persistence(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            defaults = Settings(config_path)
            self.assertFalse(defaults.keep_models_enabled)
            self.assertEqual(defaults.keep_models_slots, ("english", "indian"))

            config_path.write_text(
                json.dumps(
                    {
                        "labs": {
                            "keep_models_enabled": True,
                            "keep_models_slots": [
                                "detector",
                                "invalid",
                                "english",
                                "detector",
                            ],
                        }
                    }
                ),
                encoding="utf-8",
            )
            loaded = Settings(config_path)
            self.assertTrue(loaded.keep_models_enabled)
            self.assertEqual(loaded.keep_models_slots, ("detector", "english"))

            loaded.update(
                labs={
                    "keep_models_enabled": True,
                    "keep_models_slots": [],
                }
            )
            reloaded = Settings(config_path)
            self.assertEqual(reloaded.keep_models_slots, ())


if __name__ == "__main__":
    unittest.main()
