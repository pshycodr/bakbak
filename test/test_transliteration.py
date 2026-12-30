import json
import sys
import tempfile
import unittest
from pathlib import Path

from constants.settings import Settings
from models.transliterator import (
    indic_onnx_cache_dir,
    is_indic_onnx_installed,
    transliterate_indic_onnx,
)
from system.paths import repo_root


class TransliterationSettingsAndCacheTests(unittest.TestCase):
    def test_settings_defaults_and_sanitization(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "transliteration": {
                            "enabled": True,
                            "engine": "invalid_engine",
                            "onnx_beam_size": 99,
                        }
                    }
                ),
                encoding="utf-8",
            )
            loaded = Settings(config_path)
            self.assertTrue(loaded.transliteration_enabled)
            self.assertEqual(loaded.transliteration_engine, "indic_onnx")
            self.assertEqual(loaded.indic_onnx_beam_size, 2)

            loaded.update(
                transliteration={
                    "onnx_beam_size": 4,
                }
            )
            reloaded = Settings(config_path)
            self.assertEqual(reloaded.transliteration_engine, "indic_onnx")
            self.assertEqual(reloaded.indic_onnx_beam_size, 4)

    def test_cache_dir_lives_inside_project_cache(self) -> None:
        expected = repo_root() / ".cache" / "indic_transliterate"
        self.assertEqual(indic_onnx_cache_dir(), expected)


class TransliterationBackendTests(unittest.TestCase):
    def test_indic_onnx_when_cached(self) -> None:
        if not is_indic_onnx_installed():
            self.skipTest("Indic ONNX model not downloaded into .cache/")
        output = transliterate_indic_onnx("कल सुबह की meeting ग्यारह बजे", "hi")
        self.assertIn("meeting", output)
        self.assertIn("kal", output)
        self.assertIn("gyarah", output)
        self.assertNotIn("torch", sys.modules)


class LabsUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from PySide6.QtWidgets import QApplication

        QApplication.instance() or QApplication([])

    def test_labs_page_smooth_reveal_and_draft_round_trip(self) -> None:
        from ui.labs import LabsPage

        page = LabsPage()
        self.addCleanup(page.deleteLater)

        draft: dict[str, object] = {
            "ui": {"reduce_motion": True},
            "transliteration": {
                "enabled": False,
                "engine": "indic_onnx",
                "onnx_beam_size": 2,
            },
            "post_process": {
                "enabled": False,
                "command": "/usr/bin/cat",
                "timeout_ms": 3000,
                "fallback_on_empty": True,
            },
        }
        page.sync_from_draft(draft)
        self.assertFalse(page.transliteration_row.details.is_expanded())
        self.assertFalse(page.custom_processor_row.details.is_expanded())

        page.transliteration_row.toggle.setChecked(True)
        self.assertTrue(page.transliteration_row.details.is_expanded())
        page.transliteration_row.beam_combo.setCurrentIndex(2)

        page.custom_processor_row.toggle.setChecked(True)
        self.assertTrue(page.custom_processor_row.details.is_expanded())
        page.custom_processor_row.command_input.setText(
            "  /usr/bin/python3 /tmp/hook.py  "
        )
        page.custom_processor_row.timeout_combo.setCurrentIndex(2)
        page.custom_processor_row.fallback_toggle.setChecked(False)
        page.write_to_draft(draft)

        transliteration = draft["transliteration"]
        assert isinstance(transliteration, dict)
        self.assertTrue(transliteration["enabled"])
        self.assertEqual(transliteration["engine"], "indic_onnx")
        self.assertEqual(transliteration["onnx_beam_size"], 4)
        self.assertEqual(
            draft["post_process"],
            {
                "enabled": True,
                "command": "/usr/bin/python3 /tmp/hook.py",
                "timeout_ms": 10000,
                "fallback_on_empty": False,
            },
        )


if __name__ == "__main__":
    unittest.main()
