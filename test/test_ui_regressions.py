import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from PySide6.QtNetwork import QNetworkAccessManager
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsScene,
    QStackedWidget,
    QWidget,
)

from app import LiveApp
from models.download import AsyncDownloadManager
from models.download.transfer import VERIFY_STATE_MIN_BYTES, ModelTransfer
from models.registry import load_registry
from schemas.hardware import HardwareInfo
from schemas.models import RegistryEntry, RegistryFile, RegistrySource
from ui.models import ModelsPage
from ui.models.role_cards import RoleCardsRow
from ui.onboarding.utils.folder_picker import (
    _is_inside_graphics_scene,
    _resolve_dialog_parent,
)
from ui.overlay import Bubble
from ui.stepper import STEPPER_HEIGHT, STEPPER_WIDTH, NumberStepper


def _make_dummy_entry(size: int) -> RegistryEntry:
    digest = hashlib.sha256(b"x").hexdigest()
    return RegistryEntry(
        id="dummy-model",
        name="Dummy",
        vendor="Test",
        family="Test",
        category="transcription",
        description="Test",
        source=RegistrySource("huggingface", "test/dummy", "b" * 40),
        files=(RegistryFile("weights.bin", size, digest),),
        total_bytes=size,
        backend="whisper",
        precision="int8",
        params_m=1.0,
        languages=("en",),
        modes=("offline",),
        license="MIT",
        commercial_use=True,
        gated=False,
        est_ram_mb=100,
        ram_source="estimated",
        cpu_ok=True,
        gpu_required=False,
        live_preview=True,
        max_audio_seconds=30,
        needs_language_hint=False,
        status="experimental",
        unavailable_reason="",
        notes="",
        info_url="https://huggingface.co/test/dummy",
    )


class UiRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])

    def test_folder_picker_detects_nested_graphics_scene_child(self) -> None:
        scene = QGraphicsScene()
        stack = QStackedWidget()
        child = QWidget(stack)
        stack.addWidget(child)
        scene.addWidget(stack)
        sentinel = QWidget()
        self.addCleanup(sentinel.deleteLater)
        self.addCleanup(scene.deleteLater)

        self.assertTrue(_is_inside_graphics_scene(child))
        self.assertFalse(_is_inside_graphics_scene(sentinel))
        with patch(
            "ui.onboarding.utils.folder_picker.QApplication.activeWindow",
            return_value=sentinel,
        ):
            self.assertIs(_resolve_dialog_parent(child), sentinel)
        self.assertIs(_resolve_dialog_parent(sentinel), sentinel)
        self.assertIsNone(_resolve_dialog_parent(None))

    def test_role_cards_skip_rebuild_when_open_or_unchanged(self) -> None:
        entries = load_registry()
        installed = {"whisper-small.en", "whisper-small", "hima-asr-onnx-int8"}
        row = RoleCardsRow()
        self.addCleanup(row.deleteLater)
        roles = {
            "english": "whisper-small.en",
            "indian": "hima-asr-onnx-int8",
            "other": "",
        }
        row.sync(roles, entries, installed, ("en", "hi"))
        combo = row._combos["english"]
        with patch.object(combo, "clear", wraps=combo.clear) as clear_mock:
            row.sync(roles, entries, installed, ("en", "hi"))
            clear_mock.assert_not_called()

            with patch.object(combo.view(), "isVisible", return_value=True):
                row.sync(
                    {"english": "whisper-small", "indian": "", "other": ""},
                    entries,
                    {"whisper-small"},
                    ("en",),
                )
            clear_mock.assert_not_called()
        self.assertEqual(combo.currentData(), "whisper-small.en")

    def test_models_page_skips_unchanged_section_rebuild_and_clamps_progress(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mgr = AsyncDownloadManager(tmp_dir)
            hw = HardwareInfo("CPU", 4, 8, 16000, 8000, False, "", 50000)
            page = ModelsPage(mgr, hardware=hw)
            self.addCleanup(page.deleteLater)
            self.addCleanup(mgr.deleteLater)
            page.load_draft(
                {
                    "models": {"dir": str(tmp_dir)},
                    "roles": {"english": "", "indian": "", "other": ""},
                    "enabled_languages": ["en", "hi"],
                }
            )
            with patch.object(
                page._sec_available,
                "clear_rows",
                wraps=page._sec_available.clear_rows,
            ) as clear_mock:
                page._apply_filters()
                clear_mock.assert_not_called()

            row = page._rows["whisper-tiny.en"]
            row.sync_state("downloading")
            page.on_download_progress("whisper-tiny.en", 60, 100, 10.0, 4)
            page.on_download_progress("whisper-tiny.en", 20, 100, 10.0, 8)
            self.assertEqual(row._pct_lbl.text(), "60%")

            row.sync_state("verifying")
            row.sync_state("downloading")
            self.assertEqual(row._pct_lbl.text(), "60%")

            page.on_download_state("whisper-tiny.en", "failed", "net error")
            self.assertNotIn("whisper-tiny.en", page._max_done_by_id)

    def test_transfer_monotonic_progress_and_skips_small_verify_state(self) -> None:
        nam = QNetworkAccessManager()
        self.addCleanup(nam.deleteLater)
        with tempfile.TemporaryDirectory() as tmp:
            small = ModelTransfer(
                _make_dummy_entry(1024),
                Path(tmp),
                nam,
                base_url="http://127.0.0.1:1",
                extra_hosts=("127.0.0.1",),
            )
            self.addCleanup(small.deleteLater)
            states: list[str] = []
            progress: list[int] = []
            small.state_changed.connect(lambda _id, st, _msg: states.append(st))
            small.progress.connect(
                lambda _id, done, _tot, _spd, _eta: progress.append(done)
            )
            small._current_file_offset = 600
            small._emit_progress()
            small._current_file_offset = 100
            small._emit_progress()
            self.assertEqual(progress, [600, 600])
            small._emit_verifying_if_large(small.entry.files[0])
            self.assertEqual(states, [])

            large = ModelTransfer(
                _make_dummy_entry(VERIFY_STATE_MIN_BYTES),
                Path(tmp),
                nam,
                base_url="http://127.0.0.1:1",
                extra_hosts=("127.0.0.1",),
            )
            self.addCleanup(large.deleteLater)
            large_states: list[str] = []
            large.state_changed.connect(lambda _id, st, _msg: large_states.append(st))
            large._emit_verifying_if_large(large.entry.files[0])
            self.assertEqual(large_states, ["verifying"])

    def test_app_marks_pipeline_stale_when_setup_completes(self) -> None:
        fake_self = MagicMock()
        fake_self._session = None
        fake_self._settings_window = None
        with patch("app.settings") as fake_settings:
            fake_settings.setup_completed = False
            LiveApp._on_settings_changed(fake_self, {"setup.completed"})
            fake_self._pipeline.mark_all_stale.assert_not_called()

            fake_settings.setup_completed = True
            LiveApp._on_settings_changed(fake_self, {"setup.completed"})
            fake_self._pipeline.mark_all_stale.assert_called_once()

    def test_bubble_sync_geometry_handles_missing_screen(self) -> None:
        bubble = Bubble()
        self.addCleanup(bubble.deleteLater)
        with (
            patch("ui.overlay.QGuiApplication.screenAt", return_value=None),
            patch("ui.overlay.QGuiApplication.primaryScreen", return_value=None),
        ):
            bubble._sync_geometry()

    def test_stepper_buttons_step_clamp_and_share_uniform_size(self) -> None:
        from ui.general_page import GeneralPage

        stepper = NumberStepper(label="Double-tap window")
        self.addCleanup(stepper.deleteLater)
        stepper.setRange(150, 250)
        stepper.setSingleStep(50)
        stepper.setSuffix(" ms")
        stepper.setValue(150)
        self.assertFalse(stepper.decrease_button.isEnabled())
        self.assertTrue(stepper.increase_button.isEnabled())
        self.assertEqual(stepper.width(), STEPPER_WIDTH)
        self.assertEqual(stepper.height(), STEPPER_HEIGHT)

        stepper.increase_button.click()
        self.assertEqual(stepper.value(), 200)
        self.assertTrue(stepper.decrease_button.isEnabled())
        stepper.increase_button.click()
        self.assertEqual(stepper.value(), 250)
        self.assertFalse(stepper.increase_button.isEnabled())

        page = GeneralPage()
        self.addCleanup(page.deleteLater)
        widths = {
            page.hands_free_max_spin.width(),
            page.hands_free_tap_spin.width(),
            page.margin_spin.width(),
        }
        heights = {
            page.hands_free_max_spin.height(),
            page.hands_free_tap_spin.height(),
            page.margin_spin.height(),
        }
        self.assertEqual(widths, {STEPPER_WIDTH})
        self.assertEqual(heights, {STEPPER_HEIGHT})

    def test_setting_card_hides_dividers_for_hidden_rows(self) -> None:
        from ui.widgets import SettingCard

        card = SettingCard()
        self.addCleanup(card.deleteLater)
        rows = [QWidget() for _ in range(5)]
        for row in rows:
            card.add_row(row)

        for idx in (1, 2, 3):
            rows[idx].hide()
        card.sync_dividers()

        visible_dividers = [
            div for div, _row in card._rows if div is not None and not div.isHidden()
        ]
        self.assertEqual(len(visible_dividers), 1)

        rows[0].hide()
        card.sync_dividers()
        visible_dividers = [
            div for div, _row in card._rows if div is not None and not div.isHidden()
        ]
        self.assertEqual(len(visible_dividers), 0)

    def test_wizard_fit_canvas_caps_scale_at_one(self) -> None:
        from ui.onboarding.wizard import SetupWizard

        with tempfile.TemporaryDirectory() as tmp:
            mgr = AsyncDownloadManager(Path(tmp))
            wizard = SetupWizard(mgr)
            self.addCleanup(wizard.deleteLater)
            self.addCleanup(mgr.deleteLater)
            wizard.resize(1920, 1080)
            wizard.show()
            QApplication.processEvents()
            wizard._fit_canvas()
            self.assertAlmostEqual(wizard.view.transform().m11(), 1.0, places=3)
            self.assertAlmostEqual(wizard.view.transform().m22(), 1.0, places=3)

    def test_models_page_toggles_download_later_when_empty(self) -> None:
        from ui.onboarding.models_page import ModelsPage as OnboardingModelsPage

        page = OnboardingModelsPage(load_registry(), reduce_motion=True)
        self.addCleanup(page.deleteLater)
        skipped: list[bool] = []
        page.skip_requested.connect(lambda: skipped.append(True))
        page.configure(["en", "hi"], "/tmp/models")
        self.assertTrue(page.download_btn.text().startswith("Download now"))
        self.assertTrue(page.download_btn._is_green)

        for mid in list(page._selected_ids):
            page._toggle_model(mid)
        self.assertEqual(page.download_btn.text(), "Download later")
        self.assertTrue(page.download_btn.isEnabled())
        self.assertFalse(page.download_btn._is_green)
        page.download_btn.click()
        self.assertEqual(skipped, [True])

        page._toggle_model("whisper-small.en")
        self.assertTrue(page.download_btn.text().startswith("Download now"))
        self.assertTrue(page.download_btn._is_green)

    def test_hima_modal_sizes_card_to_fit_buttons(self) -> None:
        from ui.onboarding.models_modals import HimaRequiredModal

        modal = HimaRequiredModal()
        self.addCleanup(modal.deleteLater)
        for langs in (["Hindi", "Bengali", "Tamil"], ["Assamese", "Malayalam"]):
            modal.show_for_languages(langs)
            QApplication.processEvents()
            self.assertGreaterEqual(
                modal.skip_btn.width(), modal.skip_btn.sizeHint().width()
            )
            self.assertGreaterEqual(
                modal.add_btn.width(), modal.add_btn.sizeHint().width()
            )
            self.assertTrue(modal.card.rect().contains(modal.skip_btn.geometry()))
            self.assertTrue(modal.card.rect().contains(modal.add_btn.geometry()))


if __name__ == "__main__":
    unittest.main()
