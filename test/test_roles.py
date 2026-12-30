import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from constants.settings import Settings, settings
from core.pipeline import Pipeline
from core.roles import (
    NoModelInstalledError,
    migrate_roles,
    resolve_model_for_language,
    role_for_language,
    validate_role_assignment,
)
from models.download.storage import detect_hf_cache
from models.registry import index_registry, load_registry


class _FakeFormatter:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def format(self, text: str) -> str:
        self.calls.append(text)
        return f"formatted:{text}"


class _FakeCleaner:
    def clean(self, path: str) -> str:
        return path


class _FakeEngine:
    def __init__(self, text: str) -> None:
        self._text = text

    def transcribe(self, path: str, language: str) -> str:
        del path, language
        return self._text


class _FakeTranscriber:
    def __init__(self, text: str) -> None:
        self._engine = _FakeEngine(text)

    def engine_for(self, language: str) -> _FakeEngine:
        del language
        return self._engine

    def transcribe(self, path: str, language: str) -> str:
        del path, language
        return self._engine._text


class RolesAndRoutingTests(unittest.TestCase):
    def test_role_for_language(self) -> None:
        self.assertEqual(role_for_language("en"), "english")
        self.assertEqual(role_for_language("hi"), "indian")
        self.assertEqual(role_for_language("bn"), "indian")
        self.assertEqual(role_for_language("fr"), "other")

    def test_routing_matrix_with_fallback_and_missing_error(self) -> None:
        entries = load_registry()
        roles = {
            "english": "whisper-small.en",
            "indian": "hima-asr-onnx-int8",
            "other": "",
        }
        installed = {"hima-asr-onnx-int8"}

        en_pick = resolve_model_for_language(
            "en", roles, entries, lambda e: e.id in installed
        )
        self.assertEqual(en_pick.id, "hima-asr-onnx-int8")

        hi_pick = resolve_model_for_language(
            "hi", roles, entries, lambda e: e.id in installed
        )
        self.assertEqual(hi_pick.id, "hima-asr-onnx-int8")

        with self.assertRaises(NoModelInstalledError) as ctx:
            resolve_model_for_language(
                "ja", roles, entries, lambda e: e.id in installed
            )
        self.assertEqual(str(ctx.exception), "No model installed for ja")

    def test_validate_role_assignment_checks_enabled_languages(self) -> None:
        by_id = index_registry(load_registry())
        ok, err = validate_role_assignment(
            "indian", by_id["whisper-small.en"], ["en", "hi", "bn"]
        )
        self.assertFalse(ok)
        self.assertIn("hi", err or "")

        ok2, err2 = validate_role_assignment(
            "indian", by_id["hima-asr-onnx-int8"], ["en", "hi", "bn"]
        )
        self.assertTrue(ok2)
        self.assertIsNone(err2)

        ok3, _ = validate_role_assignment(
            "other", by_id["whisper-small.en"], ["en", "hi", "bn"]
        )
        self.assertFalse(ok3)
        ok4, _ = validate_role_assignment(
            "other", by_id["whisper-base"], ["en", "hi", "bn"]
        )
        self.assertTrue(ok4)

    def test_migrate_old_config_and_settings_persistence(self) -> None:
        roles = migrate_roles(
            {
                "whisper_model": "base.en",
                "engines": {
                    "whisper_enabled": True,
                    "hima_enabled": True,
                    "english_engine": "whisper",
                },
            }
        )
        self.assertEqual(
            roles,
            {
                "english": "whisper-base.en",
                "indian": "hima-asr-onnx-int8",
                "other": "",
            },
        )
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            cfg.write_text(
                json.dumps(
                    {
                        "whisper_model": "small.en",
                        "engines": {
                            "whisper_enabled": True,
                            "hima_enabled": True,
                            "english_engine": "hima",
                        },
                    }
                ),
                encoding="utf-8",
            )
            loaded = Settings(cfg)
            self.assertEqual(loaded.roles["english"], "hima-asr-onnx-int8")
            self.assertEqual(loaded.roles["indian"], "hima-asr-onnx-int8")

    def test_detect_hf_cache_finds_local_dir(self) -> None:
        by_id = index_registry(load_registry())
        entry = by_id["whisper-small.en"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local_dir = root / "local" / "Systran--faster-whisper-small.en"
            local_dir.mkdir(parents=True)
            for mf in entry.files:
                fp = local_dir / mf.path
                fp.parent.mkdir(parents=True, exist_ok=True)
                with fp.open("wb") as handle:
                    handle.truncate(mf.size)
            found = detect_hf_cache(entry, [root])
            self.assertEqual(found, local_dir)

    def test_formatter_runs_on_all_english_even_via_hima_and_never_on_indic(
        self,
    ) -> None:
        fmt = _FakeFormatter()
        pipe = Pipeline(_FakeCleaner(), None, _FakeTranscriber("hello world"), fmt)
        with patch.object(settings, "save"):
            snap = settings.snapshot()
            try:
                settings.update(
                    engines={
                        "whisper_enabled": True,
                        "hima_enabled": True,
                        "english_engine": "hima",
                    },
                    pipeline={"cleaner_enabled": False, "formatter_enabled": True},
                )
                res_en = pipe.run("dummy.wav", language="en")
                res_hi = pipe.run("dummy.wav", language="hi")
                self.assertEqual(res_en.text, "formatted:hello world")
                self.assertEqual(res_hi.text, "hello world")
                self.assertEqual(fmt.calls, ["hello world"])
            finally:
                settings.apply_snapshot(snap)

    def test_hima_only_auto_language_routes_to_indian_engine(self) -> None:
        recorded_calls: list[tuple[str, str | None]] = []

        class _RecordingEngine:
            def __init__(self, label: str) -> None:
                self._label = label

            def transcribe(self, _path: str, language: str | None) -> str:
                recorded_calls.append((self._label, language))
                return f"{self._label}:{language}"

        class _RecordingTranscriber:
            def engine_for(self, language: str | None) -> _RecordingEngine:
                label = "hima" if language == "hi" else "whisper"
                return _RecordingEngine(label)

            def transcribe(self, path: str, language: str | None) -> str:
                return self.engine_for(language).transcribe(path, language)

        pipe = Pipeline(_FakeCleaner(), None, _RecordingTranscriber(), _FakeFormatter())
        with patch.object(settings, "save"):
            snapshot = settings.snapshot()
            try:
                settings.update(
                    enabled_languages=["hi", "bn"],
                    engines={
                        "whisper_enabled": False,
                        "hima_enabled": True,
                        "english_engine": "hima",
                    },
                    pipeline={"cleaner_enabled": False, "formatter_enabled": False},
                )
                result = pipe.run("dummy.wav", language=None)
                self.assertEqual(recorded_calls, [("hima", None)])
                self.assertEqual(result.text, "hima:None")
            finally:
                settings.apply_snapshot(snapshot)

    def test_formatter_skips_english_text_with_outside_characters(self) -> None:
        from core.pipeline import should_format_english

        self.assertTrue(should_format_english("Hello, world! It's 2026."))
        self.assertFalse(should_format_english("hello नमस्ते"))
        self.assertFalse(should_format_english("café"))
        self.assertFalse(should_format_english("   "))

        formatter = _FakeFormatter()
        pipe = Pipeline(_FakeCleaner(), None, _FakeTranscriber("hello नमस्ते"), formatter)
        with patch.object(settings, "save"):
            snapshot = settings.snapshot()
            try:
                settings.update(
                    engines={
                        "whisper_enabled": True,
                        "hima_enabled": True,
                        "english_engine": "hima",
                    },
                    pipeline={"cleaner_enabled": False, "formatter_enabled": True},
                )
                result = pipe.run("dummy.wav", language="en")
                self.assertEqual(result.text, "hello नमस्ते")
                self.assertEqual(formatter.calls, [])
            finally:
                settings.apply_snapshot(snapshot)

    def test_describe_routing_includes_formatter_for_hima_english(self) -> None:
        from ui.pipeline_page import describe_routing

        lines = describe_routing(
            whisper_enabled=True,
            hima_enabled=True,
            english_engine="hima",
            cleaner_enabled=False,
            formatter_enabled=True,
        )
        self.assertIn("S1-mini", lines[0])

    def test_pipeline_runs_post_process_after_formatter_for_any_language(self) -> None:
        import sys

        command = (
            f"{sys.executable} -c "
            '"import os, sys; '
            "sys.stdout.write(os.environ['BAKBAK_LANGUAGE'] + '|' + sys.stdin.read())\""
        )
        formatter = _FakeFormatter()
        pipe = Pipeline(
            _FakeCleaner(), None, _FakeTranscriber("hello world"), formatter
        )
        with patch.object(settings, "save"):
            snapshot = settings.snapshot()
            try:
                settings.update(
                    engines={
                        "whisper_enabled": True,
                        "hima_enabled": True,
                        "english_engine": "whisper",
                    },
                    pipeline={"cleaner_enabled": False, "formatter_enabled": True},
                    post_process={
                        "enabled": True,
                        "command": command,
                        "timeout_ms": 2000,
                    },
                )
                english_result = pipe.run("dummy.wav", language="en")
                bengali_result = pipe.run("dummy.wav", language="bn")
                self.assertEqual(english_result.text, "en|formatted:hello world")
                self.assertEqual(bengali_result.text, "bn|hello world")
            finally:
                settings.apply_snapshot(snapshot)
