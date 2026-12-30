"""Unit tests for Labs Keep models loaded pinning, sync, and UI card."""

import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from constants.settings import settings
from core.keep_models import (
    active_pipeline_slots,
    effective_kept_slots,
    slot_model_label,
)
from core.pipeline import Pipeline
from models.lazy import OnDemand
from models.transcriber import Transcriber
from ui.labs.page import LabsPage

_APP = QApplication.instance() or QApplication([])


class _DummyModel:
    def __init__(self, label: str, unloaded: list[str]) -> None:
        self.label = label
        self._unloaded = unloaded

    def unload(self) -> None:
        self._unloaded.append(self.label)


def _make_handle(name: str, unloaded: list[str]) -> OnDemand:
    return OnDemand(name, lambda: _DummyModel(name, unloaded), keep=False)


class OnDemandKeepTests(unittest.TestCase):
    def test_set_keep_keeps_loaded_and_unloads_when_disabled(self) -> None:
        unloaded: list[str] = []
        handle = _make_handle("detector", unloaded)

        handle.set_keep(True)
        handle.acquire()
        handle.release()
        self.assertTrue(handle.is_loaded)
        self.assertEqual(unloaded, [])

        # Disabling keep while unpinned reclaims memory immediately.
        handle.set_keep(False)
        self.assertFalse(handle.is_loaded)
        self.assertEqual(unloaded, ["detector"])

    def test_set_keep_false_defers_unload_while_pinned(self) -> None:
        unloaded: list[str] = []
        handle = _make_handle("whisper", unloaded)
        handle.set_keep(True)
        handle.acquire()
        handle.set_keep(False)
        self.assertTrue(handle.is_loaded)
        self.assertEqual(unloaded, [])
        handle.release()
        self.assertFalse(handle.is_loaded)
        self.assertEqual(unloaded, ["whisper"])


class KeepModelsHelperTests(unittest.TestCase):
    def test_active_slots_and_effective_kept(self) -> None:
        data = {
            "engines": {
                "whisper_enabled": True,
                "hima_enabled": False,
                "english_engine": "whisper",
            },
            "pipeline": {
                "cleaner_enabled": False,
                "formatter_enabled": True,
            },
            "roles": {"english": "parakeet-tdt-0.6b-v2", "indian": ""},
        }
        active = active_pipeline_slots(data)
        self.assertEqual(
            active,
            {
                "cleaner": False,
                "detector": False,
                "english": True,
                "indian": False,
                "formatter": True,
            },
        )
        kept = effective_kept_slots(
            enabled=True,
            selected_slots=["cleaner", "detector", "english", "indian", "formatter"],
            active_slots=active,
        )
        self.assertEqual(kept, frozenset({"english", "formatter"}))
        self.assertEqual(slot_model_label("english", data), "parakeet-tdt-0.6b-v2")


class PipelineKeepModelsSyncTests(unittest.TestCase):
    def test_switching_english_model_unpins_old_and_pins_new(self) -> None:
        unloaded: list[str] = []
        cleaner = _make_handle("cleaner", unloaded)
        detector = _make_handle("detector", unloaded)
        formatter = _make_handle("formatter", unloaded)
        whisper = _make_handle("whisper", unloaded)
        parakeet = _make_handle("parakeet", unloaded)
        hima = _make_handle("hima", unloaded)

        current_english = {"handle": whisper}
        transcriber = Transcriber(
            {"en": whisper},
            fallback=hima,
            role_engine_fn=lambda lang: (
                current_english["handle"] if lang == "en" else hima
            ),
            all_handles_fn=lambda: [whisper, parakeet, hima],
        )
        pipeline = Pipeline(cleaner, detector, transcriber, formatter)

        snap = settings.snapshot()
        snap["engines"] = {
            "whisper_enabled": True,
            "hima_enabled": True,
            "english_engine": "whisper",
        }
        snap["pipeline"] = {"cleaner_enabled": True, "formatter_enabled": True}
        snap["labs"]["keep_models_enabled"] = True
        snap["labs"]["keep_models_slots"] = ["english", "detector"]

        with (
            patch.object(settings, "snapshot", return_value=snap),
            patch.object(
                type(settings),
                "keep_models_enabled",
                new_callable=lambda: property(lambda _s: True),
            ),
            patch.object(
                type(settings),
                "keep_models_slots",
                new_callable=lambda: property(lambda _s: ("english", "detector")),
            ),
        ):
            pipeline.sync_keep_models()
            self.assertTrue(whisper.keep)
            self.assertTrue(detector.keep)
            self.assertFalse(parakeet.keep)
            self.assertFalse(cleaner.keep)
            self.assertFalse(hima.keep)

            # Simulate running whisper once, then switching English role to parakeet.
            whisper.acquire()
            whisper.release()
            self.assertTrue(whisper.is_loaded)

            current_english["handle"] = parakeet
            pipeline.sync_keep_models()
            self.assertFalse(whisper.keep)
            self.assertFalse(whisper.is_loaded)
            self.assertIn("whisper", unloaded)
            self.assertTrue(parakeet.keep)


class KeepModelsUiTests(unittest.TestCase):
    def test_keep_models_card_syncs_pipeline_and_preserves_siblings(self) -> None:
        page = LabsPage()
        draft: dict[str, Any] = {
            "engines": {
                "whisper_enabled": True,
                "hima_enabled": True,
                "english_engine": "whisper",
            },
            "pipeline": {"cleaner_enabled": True, "formatter_enabled": True},
            "roles": {"english": "whisper-small.en", "indian": "hima-asr-onnx-int8"},
            "labs": {
                "signature_enabled": True,
                "signature_text": "~ BakBak",
                "signature_place": "new_line",
                "keep_models_enabled": True,
                "keep_models_slots": ["cleaner", "english"],
            },
        }
        page.sync_from_draft(draft)
        card = page.keep_models_row
        self.assertTrue(card.toggle.isChecked())
        self.assertTrue(card._checkboxes["cleaner"].isChecked())
        self.assertTrue(card._checkboxes["english"].isChecked())
        self.assertEqual(card._model_labels["english"].text(), "whisper-small.en")

        # Turn off Speech cleaner and switch English model to Parakeet.
        draft["pipeline"]["cleaner_enabled"] = False
        draft["roles"]["english"] = "parakeet-tdt-0.6b-v2"
        page.refresh_pipeline_context(draft)

        self.assertFalse(card._checkboxes["cleaner"].isEnabled())
        self.assertFalse(card._checkboxes["cleaner"].isChecked())
        self.assertEqual(card._model_labels["cleaner"].text(), "Off in Pipeline")
        self.assertEqual(card._model_labels["english"].text(), "parakeet-tdt-0.6b-v2")

        # Select all only checks currently active pipeline slots.
        card.select_all_btn.click()
        self.assertFalse(card._checkboxes["cleaner"].isChecked())
        self.assertTrue(card._checkboxes["detector"].isChecked())
        self.assertTrue(card._checkboxes["english"].isChecked())
        self.assertTrue(card._checkboxes["indian"].isChecked())
        self.assertTrue(card._checkboxes["formatter"].isChecked())

        page.write_to_draft(draft)
        self.assertEqual(draft["labs"]["signature_text"], "~ BakBak")
        self.assertEqual(
            draft["labs"]["keep_models_slots"],
            ["detector", "english", "indian", "formatter"],
        )


if __name__ == "__main__":
    unittest.main()
