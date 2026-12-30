"""Unit tests for the Labs Signature helper and UI row."""

import sys
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from constants.settings import DEFAULT_SIGNATURE_TEXT
from core.signature import append_signature
from ui.labs.page import LabsPage

_APP = QApplication.instance() or QApplication([])


class SignatureTests(unittest.TestCase):
    def test_disabled_returns_unchanged_text(self) -> None:
        self.assertEqual(
            append_signature(
                "Hello world",
                enabled=False,
                signature="Transcribed from BakBak",
                place="new_line",
            ),
            "Hello world",
        )

    def test_empty_transcript_or_signature_returns_unchanged(self) -> None:
        self.assertEqual(
            append_signature(
                "",
                enabled=True,
                signature="Transcribed from BakBak",
                place="new_line",
            ),
            "",
        )
        self.assertEqual(
            append_signature(
                "   ",
                enabled=True,
                signature="Transcribed from BakBak",
                place="new_line",
            ),
            "   ",
        )
        self.assertEqual(
            append_signature(
                "Hello world",
                enabled=True,
                signature="   ",
                place="new_line",
            ),
            "Hello world",
        )

    def test_appends_on_new_line(self) -> None:
        result = append_signature(
            "Hello world   ",
            enabled=True,
            signature="  Transcribed from BakBak  ",
            place="new_line",
        )
        self.assertEqual(result, "Hello world\nTranscribed from BakBak")

    def test_appends_on_same_line(self) -> None:
        result = append_signature(
            "Hello world  ",
            enabled=True,
            signature="Transcribed from BakBak",
            place="same_line",
        )
        self.assertEqual(result, "Hello world Transcribed from BakBak")

    def test_signature_row_sync_and_write_round_trip(self) -> None:
        page = LabsPage()
        draft = {
            "labs": {
                "signature_enabled": False,
                "signature_text": DEFAULT_SIGNATURE_TEXT,
                "signature_place": "new_line",
                "other_key": "keep-me",
            }
        }
        page.sync_from_draft(draft)
        self.assertFalse(page.signature_row.toggle.isChecked())
        self.assertEqual(page.signature_row.text_input.text(), DEFAULT_SIGNATURE_TEXT)
        self.assertFalse(page.signature_row.details.is_expanded())

        changes = 0
        page.draft_changed.connect(lambda: _bump())

        def _bump() -> None:
            nonlocal changes
            changes += 1

        page.signature_row.toggle.setChecked(True)
        page.signature_row.text_input.setText("  Sent via BakBak  ")
        page.signature_row._place_buttons["same_line"].click()
        self.assertTrue(page.signature_row.details.is_expanded())
        self.assertGreaterEqual(changes, 3)

        page.write_to_draft(draft)
        self.assertEqual(draft["labs"]["signature_enabled"], True)
        self.assertEqual(draft["labs"]["signature_text"], "Sent via BakBak")
        self.assertEqual(draft["labs"]["signature_place"], "same_line")
        self.assertEqual(draft["labs"]["other_key"], "keep-me")

    def test_signature_row_shows_empty_hint_only_when_enabled_and_blank(self) -> None:
        page = LabsPage()
        page.sync_from_draft(
            {
                "labs": {
                    "signature_enabled": True,
                    "signature_text": "",
                    "signature_place": "new_line",
                }
            }
        )
        self.assertFalse(page.signature_row.hint_label.isHidden())
        page.signature_row.text_input.setText("— BakBak")
        self.assertTrue(page.signature_row.hint_label.isHidden())


if __name__ == "__main__":
    unittest.main()
