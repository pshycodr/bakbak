import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from models.download import AsyncDownloadManager
from ui.onboarding.constants.languages import (
    LANGUAGE_OPTIONS,
    MODEL_ID_TO_REGISTRY,
)
from ui.onboarding.constants.models_page import DEFAULT_EN_MODEL
from ui.onboarding.download import _is_network_failure
from ui.onboarding.progress import ProgressTracker
from ui.onboarding.runner_logic import RunnerGame
from ui.onboarding.types.models import Gem, Obstacle
from ui.onboarding.utils.formatting import format_size_mb_gb, load_onboarding_registry
from ui.onboarding.wizard import SetupWizard


class OnboardingDataTests(unittest.TestCase):
    def test_eleven_languages_with_zwnj(self) -> None:
        self.assertEqual(len(LANGUAGE_OPTIONS), 11)
        by_code = {opt.code: opt for opt in LANGUAGE_OPTIONS}
        for code in ("te", "kn", "ml"):
            self.assertIn("\u200c", by_code[code].word)

    def test_registry_entries_have_real_sizes(self) -> None:
        reg = load_onboarding_registry()
        self.assertEqual(set(reg.keys()), set(MODEL_ID_TO_REGISTRY.keys()))
        self.assertEqual(reg["hima"].total_bytes, 603125900)
        self.assertEqual(reg["detector"].total_bytes, 147882941)
        self.assertEqual(reg["clear"].total_bytes, 24801006)
        self.assertEqual(reg["whisper"].total_bytes, 486098798)
        self.assertEqual(reg["s1-mini"].total_bytes, 484219808)

    def test_size_formatting(self) -> None:
        self.assertEqual(format_size_mb_gb(500 * 1024 * 1024), "500 MB")
        self.assertEqual(format_size_mb_gb(1600 * 1024 * 1024), "1.6 GB")

    def test_default_english_model_matches_registry_and_settings(self) -> None:
        self.assertEqual(DEFAULT_EN_MODEL, MODEL_ID_TO_REGISTRY["whisper"])


class ProgressTrackerTests(unittest.TestCase):
    def test_monotonic_percent_with_two_parallel_models(self) -> None:
        tracker = ProgressTracker({"a": 1000, "b": 1000})
        tracker.mark_started(0.0)
        tracker.set_model_done("a", 500, 1000, 0.5)
        snap1 = tracker.sample(0.5)
        self.assertEqual(snap1.percent, 25)
        tracker.set_model_done("a", 100, 1000, 1.0)
        snap2 = tracker.sample(1.0)
        self.assertGreaterEqual(snap2.percent, snap1.percent)
        tracker.set_model_done("b", 500, 1000, 1.5)
        snap3 = tracker.sample(1.5)
        self.assertEqual(snap3.percent, 50)

    def test_stall_detection_and_finish(self) -> None:
        tracker = ProgressTracker({"a": 1000})
        tracker.mark_started(0.0)
        tracker.set_model_done("a", 200, 1000, 0.5)
        stalled = tracker.snapshot(6.0)
        self.assertTrue(stalled.is_stalled)
        self.assertEqual(stalled.speed_bps, 0.0)
        self.assertIn("Connection lost", stalled.eta_text)
        tracker.mark_finished()
        done = tracker.snapshot(7.0)
        self.assertTrue(done.is_finished)
        self.assertEqual(done.percent, 100)
        self.assertEqual(done.eta_text, "All models installed")


class RunnerLogicTests(unittest.TestCase):
    def test_double_jump_clears_tall_obstacle(self) -> None:
        game = RunnerGame(rng=lambda: 0.9)
        game.level = 1
        game.obstacles = [Obstacle(x=260.0, kind="tall", word="क", width=54.0)]
        game.next_spawn = 99.0
        game.down("Space")
        for _ in range(12):
            game.step(0.016)
        game.down("Space")
        for _ in range(45):
            game.step(0.016)
        self.assertEqual(game.lives, 3)
        self.assertGreaterEqual(game.score, 1)

    def test_duck_clears_fly_obstacle(self) -> None:
        game = RunnerGame(rng=lambda: 0.5)
        game.obstacles = [Obstacle(x=220.0, kind="fly", word="um...", width=86.0)]
        game.next_spawn = 99.0
        game.down("ArrowDown")
        for _ in range(45):
            game.step(0.016)
        game.up("ArrowDown")
        self.assertEqual(game.lives, 3)
        self.assertGreaterEqual(game.score, 1)

    def test_four_gems_give_life_capped_at_three(self) -> None:
        game = RunnerGame(rng=lambda: 0.1)
        game.next_spawn = 99.0
        game.lives = 2
        for _ in range(4):
            game.gems = [Gem(x=155.0, height=40.0)]
            game.step(0.01)
        self.assertEqual(game.lives, 3)
        self.assertEqual(game.spell, 0)
        game.gems = [Gem(x=155.0, height=40.0)]
        game.step(0.01)
        self.assertEqual(game.lives, 3)

    def test_level_and_speed_cap(self) -> None:
        game = RunnerGame(rng=lambda: 0.1)
        game.next_spawn = 99.0
        game.score = 16
        game.step(0.016)
        self.assertEqual(game.level, 2)
        game.score = 200
        game.step(0.016)
        self.assertEqual(game.speed, 720.0)


class DownloadErrorHandlingTests(unittest.TestCase):
    def test_http_4xx_errors_are_not_network_failures(self) -> None:
        self.assertFalse(_is_network_failure("HTTP 404: ContentNotFoundError"))
        self.assertFalse(_is_network_failure("HTTP 403: Forbidden"))
        self.assertFalse(_is_network_failure("http 401: Unauthorized"))
        self.assertTrue(_is_network_failure("HTTP 503: Service Unavailable"))
        self.assertTrue(_is_network_failure("Connection timed out"))

    def test_wizard_hard_failure_and_back_cancel_downloads(self) -> None:
        QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            mgr = AsyncDownloadManager(Path(tmp))
            wizard = SetupWizard(mgr)
            self.addCleanup(wizard.deleteLater)
            self.addCleanup(mgr.deleteLater)
            with (
                patch.object(mgr, "cancel_all") as cancel_mock,
                patch.object(wizard.download_page, "shutdown") as shutdown_mock,
            ):
                wizard._session_active = True
                wizard._on_hard_failure()
                self.assertTrue(wizard._has_hard_failure)
                self.assertEqual(cancel_mock.call_count, 1)

                wizard._session_active = True
                wizard._back_to_models()
                self.assertFalse(wizard._session_active)
                self.assertEqual(cancel_mock.call_count, 2)
                shutdown_mock.assert_called_once()


class FolderPickerTests(unittest.TestCase):
    def test_cli_picker_strips_ld_library_path(self) -> None:
        import os
        from subprocess import CompletedProcess

        from ui.onboarding.utils.folder_picker import _pick_via_cli

        fake_result = CompletedProcess(args=[], returncode=0, stdout="/tmp/models\n")
        for tool_name in ("zenity", "kdialog"):
            with (
                patch("ui.onboarding.utils.folder_picker.sys.platform", "linux"),
                patch.dict(os.environ, {"LD_LIBRARY_PATH": "/bad/lib"}, clear=False),
                patch(
                    "ui.onboarding.utils.folder_picker.shutil.which",
                    side_effect=lambda name, active=tool_name: (
                        f"/usr/bin/{name}" if name == active else None
                    ),
                ),
                patch(
                    "ui.onboarding.utils.folder_picker.subprocess.run",
                    return_value=fake_result,
                ) as run_mock,
            ):
                handled, chosen = _pick_via_cli("Pick folder", "/tmp")
            self.assertTrue(handled)
            self.assertEqual(chosen, "/tmp/models")
            self.assertNotIn("LD_LIBRARY_PATH", run_mock.call_args.kwargs["env"])

    def test_portal_picker_times_out_cleanly(self) -> None:
        from unittest.mock import MagicMock

        from PySide6.QtDBus import QDBusMessage

        from ui.onboarding.utils.folder_picker import _pick_via_portal

        fake_bus = MagicMock()
        fake_bus.isConnected.return_value = True
        fake_bus.baseService.return_value = ":1.99"
        fake_bus.connect.return_value = True

        fake_iface = MagicMock()
        fake_iface.isValid.return_value = True
        fake_reply = MagicMock()
        fake_reply.type.return_value = QDBusMessage.MessageType.ReplyMessage
        fake_iface.call.return_value = fake_reply

        with (
            patch("ui.onboarding.utils.folder_picker.sys.platform", "linux"),
            patch(
                "PySide6.QtDBus.QDBusConnection.sessionBus",
                return_value=fake_bus,
            ),
            patch(
                "PySide6.QtDBus.QDBusInterface",
                return_value=fake_iface,
            ),
        ):
            handled, chosen = _pick_via_portal("Pick folder", "/tmp", timeout_ms=20)
        self.assertFalse(handled)
        self.assertIsNone(chosen)
        fake_bus.disconnect.assert_called_once()


class DefaultFolderAndShutdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from PySide6.QtWidgets import QApplication

        QApplication.instance() or QApplication([])

    def test_languages_page_labels_only_real_default_dir(self) -> None:
        from models.registry import index_registry, load_registry
        from ui.onboarding.languages import LanguagesPage

        page = LanguagesPage(index_registry(load_registry()))
        self.addCleanup(page.deleteLater)
        with patch(
            "ui.onboarding.languages.user_models_dir",
            return_value=Path("/home/tester/.cache/huggingface"),
        ):
            page._models_dir = "/custom/models"
            page._update_folder_button_label()
            self.assertNotIn("(default)", page.folder_button.text())

            page._models_dir = "/home/tester/.cache/huggingface"
            page._update_folder_button_label()
            self.assertIn("(default)", page.folder_button.text())

    def test_settings_save_handles_move_models_oserror(self) -> None:
        from ui.settings_window import SettingsWindow

        win = SettingsWindow()
        self.addCleanup(win.deleteLater)
        win._pending_folder_move = (Path("/tmp/src"), Path("/tmp/dst"))
        with (
            patch(
                "ui.settings_window.move_models",
                side_effect=OSError("Permission denied"),
            ),
            patch("ui.settings_window.QMessageBox.warning") as warn_mock,
            patch("ui.settings_window.settings.apply_snapshot") as apply_mock,
        ):
            win._save_changes()
        warn_mock.assert_called_once()
        apply_mock.assert_not_called()
        self.assertIsNotNone(win._pending_folder_move)

    def test_app_stop_does_not_wait_unbounded_on_session(self) -> None:
        from unittest.mock import MagicMock

        from app import LiveApp

        fake_self = MagicMock()
        fake_session = MagicMock()
        fake_session.wait.return_value = False
        fake_self._session = fake_session
        fake_self._settings_window = None
        LiveApp.stop(fake_self)
        fake_session.cancel.assert_called_once()
        fake_session.wait.assert_called_once_with(5000)


if __name__ == "__main__":
    unittest.main()
