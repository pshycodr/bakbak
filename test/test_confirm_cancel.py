"""Unit tests for Labs Confirm long cancels behavior and UI row."""

import sys
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, PropertyMock, patch

from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import LiveApp
from constants.settings import settings
from ui.labs.page import LabsPage

_APP = QApplication.instance() or QApplication([])


def _make_stub_live_app(elapsed_seconds: float) -> tuple[LiveApp, MagicMock, MagicMock]:
    app = LiveApp.__new__(LiveApp)
    session = MagicMock()
    session.isRunning.return_value = True
    bubble = MagicMock()
    app._session = session
    app._bubble = bubble
    app._session_started_at = time.monotonic() - elapsed_seconds
    app._last_esc_at = None
    app._confirming_cancel = False
    app._cancel_hands_free = MagicMock()  # type: ignore[method-assign]
    return app, bubble, app._cancel_hands_free  # type: ignore[return-value]


class ConfirmCancelBehaviorTests(unittest.TestCase):
    def test_single_esc_cancels_immediately_when_disabled(self) -> None:
        app, bubble, cancel = _make_stub_live_app(elapsed_seconds=45.0)
        with (
            patch.object(
                type(settings),
                "confirm_cancel_enabled",
                new_callable=PropertyMock,
                return_value=False,
            ),
            patch.object(
                type(settings),
                "hands_free_cancel_mode",
                new_callable=PropertyMock,
                return_value="single_esc",
            ),
        ):
            app._on_escape_pressed()
        cancel.assert_called_once()
        bubble.arm_cancel.assert_not_called()

    def test_single_esc_cancels_immediately_when_shorter_than_threshold(self) -> None:
        app, bubble, cancel = _make_stub_live_app(elapsed_seconds=12.0)
        with (
            patch.object(
                type(settings),
                "confirm_cancel_enabled",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_seconds",
                new_callable=PropertyMock,
                return_value=30,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_ask",
                new_callable=PropertyMock,
                return_value="pill",
            ),
            patch.object(
                type(settings),
                "hands_free_cancel_mode",
                new_callable=PropertyMock,
                return_value="single_esc",
            ),
        ):
            app._on_escape_pressed()
        cancel.assert_called_once()
        bubble.arm_cancel.assert_not_called()

    def test_pill_confirm_arms_then_cancels_long_recording_in_single_esc_mode(
        self,
    ) -> None:
        app, bubble, cancel = _make_stub_live_app(elapsed_seconds=45.0)
        with (
            patch.object(
                type(settings),
                "confirm_cancel_enabled",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_seconds",
                new_callable=PropertyMock,
                return_value=30,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_ask",
                new_callable=PropertyMock,
                return_value="pill",
            ),
            patch.object(
                type(settings),
                "hands_free_cancel_mode",
                new_callable=PropertyMock,
                return_value="single_esc",
            ),
        ):
            app._on_escape_pressed()
            cancel.assert_not_called()
            bubble.arm_cancel.assert_called_once()

            app._on_escape_pressed()
            cancel.assert_called_once()

    def test_dialog_confirm_respects_user_choice(self) -> None:
        app, bubble, cancel = _make_stub_live_app(elapsed_seconds=45.0)
        with (
            patch.object(
                type(settings),
                "confirm_cancel_enabled",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_seconds",
                new_callable=PropertyMock,
                return_value=30,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_ask",
                new_callable=PropertyMock,
                return_value="dialog",
            ),
            patch.object(
                type(settings),
                "hands_free_cancel_mode",
                new_callable=PropertyMock,
                return_value="single_esc",
            ),
            patch.object(app, "_confirm_discard_dialog", return_value=False) as dlg,
        ):
            app._on_escape_pressed()
            dlg.assert_called_once()
            cancel.assert_not_called()
            bubble.arm_cancel.assert_not_called()

        with (
            patch.object(
                type(settings),
                "confirm_cancel_enabled",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_seconds",
                new_callable=PropertyMock,
                return_value=30,
            ),
            patch.object(
                type(settings),
                "confirm_cancel_ask",
                new_callable=PropertyMock,
                return_value="dialog",
            ),
            patch.object(
                type(settings),
                "hands_free_cancel_mode",
                new_callable=PropertyMock,
                return_value="single_esc",
            ),
            patch.object(app, "_confirm_discard_dialog", return_value=True) as dlg,
        ):
            app._on_escape_pressed()
            dlg.assert_called_once()
            cancel.assert_called_once()

    def test_confirm_cancel_row_preserves_signature_keys_in_labs_draft(self) -> None:
        page = LabsPage()
        draft = {
            "labs": {
                "signature_enabled": True,
                "signature_text": "— BakBak",
                "signature_place": "same_line",
                "confirm_cancel_enabled": False,
                "confirm_cancel_seconds": 30,
                "confirm_cancel_ask": "pill",
            }
        }
        page.sync_from_draft(draft)
        self.assertFalse(page.confirm_cancel_row.toggle.isChecked())
        self.assertFalse(page.confirm_cancel_row.details.is_expanded())

        page.confirm_cancel_row.toggle.setChecked(True)
        index_60 = page.confirm_cancel_row.threshold_combo.findData(60)
        page.confirm_cancel_row.threshold_combo.setCurrentIndex(index_60)
        page.confirm_cancel_row._ask_buttons["dialog"].click()
        self.assertTrue(page.confirm_cancel_row.details.is_expanded())

        page.write_to_draft(draft)
        self.assertEqual(draft["labs"]["signature_enabled"], True)
        self.assertEqual(draft["labs"]["signature_text"], "— BakBak")
        self.assertEqual(draft["labs"]["signature_place"], "same_line")
        self.assertEqual(draft["labs"]["confirm_cancel_enabled"], True)
        self.assertEqual(draft["labs"]["confirm_cancel_seconds"], 60)
        self.assertEqual(draft["labs"]["confirm_cancel_ask"], "dialog")


if __name__ == "__main__":
    unittest.main()
