import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from models.download import AsyncDownloadManager
from ui.onboarding.download import DownloadPage
from ui.onboarding.models_modals import CancelDownloadModal
from ui.onboarding.utils.formatting import load_onboarding_registry
from ui.onboarding.wizard import SetupWizard


class OnboardingCancelAndRerunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])

    def test_cancel_modal_offers_all_three_actions(self) -> None:
        modal = CancelDownloadModal()
        self.addCleanup(modal.deleteLater)
        fired: list[str] = []
        modal.keep_clicked.connect(lambda: fired.append("keep"))
        modal.confirm_clicked.connect(lambda: fired.append("models"))
        modal.skip_clicked.connect(lambda: fired.append("skip"))

        modal.show_for_bytes(5 * 1024 * 1024)
        self.assertEqual(modal.keep_btn.text(), "Keep downloading")
        self.assertEqual(modal.confirm_btn.text(), "Back to models")
        self.assertEqual(modal.skip_btn.text(), "Continue without downloading")

        modal.keep_btn.click()
        modal.confirm_btn.click()
        modal.skip_btn.click()
        self.assertEqual(fired, ["keep", "models", "skip"])

    def test_network_error_shows_message_and_keeps_retry_and_cancel(self) -> None:
        page = DownloadPage(reduce_motion=True)
        self.addCleanup(page.deleteLater)
        entry = load_onboarding_registry()["clear"]
        with tempfile.TemporaryDirectory() as tmp:
            page.start_session([entry], Path(tmp), already_done=False)
            hard_failures: list[bool] = []
            page.hard_failure_occurred.connect(lambda: hard_failures.append(True))
            page.on_state_changed(entry.id, "failed", "SSL handshake failed")

        self.assertEqual(hard_failures, [])
        self.assertEqual(page.full_view.error_label.text(), "SSL handshake failed")
        self.assertFalse(page.full_view.error_label.isHidden())
        self.assertFalse(page.full_view.retry_btn.isHidden())
        self.assertFalse(page.full_view.cancel_btn.isHidden())

    def test_skip_to_settings_preserves_existing_config_and_marks_done(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mgr = AsyncDownloadManager(Path(tmp))
            wizard = SetupWizard(mgr)
            self.addCleanup(wizard.deleteLater)
            self.addCleanup(mgr.deleteLater)
            completed_events: list[bool] = []
            wizard.completed.connect(lambda: completed_events.append(True))
            original = {"setup": {"completed": False}, "hotkey": "ctrl+alt+space"}
            applied: list[dict[str, object]] = []
            with (
                patch("ui.onboarding.wizard.settings.snapshot", return_value=original),
                patch(
                    "ui.onboarding.wizard.settings.apply_snapshot",
                    side_effect=lambda snap: applied.append(snap) or set(),
                ),
                patch.object(mgr, "cancel_all") as cancel_mock,
            ):
                wizard._skip_to_settings()

        cancel_mock.assert_called_once()
        self.assertEqual(completed_events, [True])
        self.assertEqual(applied[0]["hotkey"], "ctrl+alt+space")
        setup_data = applied[0]["setup"]
        assert isinstance(setup_data, dict)
        self.assertTrue(setup_data["completed"])

    def test_rerun_exit_leaves_settings_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mgr = AsyncDownloadManager(Path(tmp))
            wizard = SetupWizard(mgr)
            self.addCleanup(wizard.deleteLater)
            self.addCleanup(mgr.deleteLater)
            completed_events: list[bool] = []
            wizard.completed.connect(lambda: completed_events.append(True))
            with patch("ui.onboarding.wizard.settings.apply_snapshot") as apply_mock:
                wizard.start_rerun()
                self.assertEqual(wizard.stack.currentIndex(), 0)
                self.assertFalse(wizard.welcome_page.back_to_settings_button.isHidden())
                wizard._exit_rerun()
                self.assertTrue(wizard.welcome_page.back_to_settings_button.isHidden())

        apply_mock.assert_not_called()
        self.assertEqual(completed_events, [True])


if __name__ == "__main__":
    unittest.main()
