import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from constants.settings import settings
from models.download import AsyncDownloadManager
from schemas.hardware import HardwareInfo
from ui.models import ModelRowWidget, ModelsPage
from ui.models.helpers import format_ram_mb, format_size_mb
from ui.settings_window import SettingsWindow


class ModelsUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])

    def _make_page(self, tmp_dir: Path) -> tuple[AsyncDownloadManager, ModelsPage]:
        mgr = AsyncDownloadManager(tmp_dir)
        hw = HardwareInfo("i5-12500H", 4, 12, 15000, 8000, False, "", 50000)
        page = ModelsPage(mgr, hardware=hw)
        page.load_draft(
            {
                "models": {"dir": str(tmp_dir)},
                "roles": {
                    "english": "whisper-small.en",
                    "indian": "hima-asr-onnx-int8",
                    "other": "",
                },
                "enabled_languages": ["en", "hi", "bn"],
            }
        )
        page.resize(724, 680)
        self.addCleanup(self._dispose_page, mgr, page)
        return mgr, page

    @staticmethod
    def _dispose_page(mgr: AsyncDownloadManager, page: ModelsPage) -> None:
        page.close()
        page.deleteLater()
        mgr.deleteLater()
        QApplication.processEvents()

    def test_section_grouping_hides_empty_and_unknown_shows_dash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()
            self.assertEqual(format_ram_mb(None), "—")
            self.assertEqual(format_size_mb(0), "—")
            self.assertEqual(page._rows["parakeet-tdt-0.6b-v2"]._ram_lbl.text(), "—")
            self.assertTrue(page._sec_available.isVisible())
            self.assertTrue(page._sec_unavailable.isVisible())
            self.assertTrue(page._sec_components.isVisible())
            QTest.keyClicks(page.search_input, "nonexistent-xyz-model")
            QApplication.processEvents()
            self.assertFalse(page._sec_available.isVisible())
            self.assertTrue(page._empty_lbl.isVisible())
            page.close()

    def test_search_matches_name_developer_and_language(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()

            QTest.keyClicks(page.search_input, "Prahaladha")
            QApplication.processEvents()
            self.assertTrue(page._rows["hima-asr-onnx-int8"].isVisible())
            self.assertFalse(page._rows["parakeet-tdt-0.6b-v2"].isVisible())

            QTest.keyClick(page.search_input, Qt.Key.Key_Escape)
            QApplication.processEvents()
            self.assertEqual(page.search_input.text(), "")

            QTest.keyClicks(page.search_input, "Parakeet Unified")
            QApplication.processEvents()
            self.assertTrue(page._rows["parakeet-unified-en-0.6b"].isVisible())
            page.close()

    def test_sort_by_disk_and_ram(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()
            page._toggle_sort("disk")
            QApplication.processEvents()
            lay = page._sec_available._rows_lay
            items = [lay.itemAt(i) for i in range(lay.count())]
            rows = [it.widget() for it in items if it is not None]
            sizes = [r.entry.total_bytes for r in rows if isinstance(r, ModelRowWidget)]
            self.assertEqual(sizes, sorted(sizes))

            page._toggle_sort("disk")
            QApplication.processEvents()
            items_desc = [lay.itemAt(i) for i in range(lay.count())]
            rows_desc = [it.widget() for it in items_desc if it is not None]
            sizes_desc = [
                r.entry.total_bytes for r in rows_desc if isinstance(r, ModelRowWidget)
            ]
            self.assertEqual(sizes_desc, sorted(sizes, reverse=True))

            page._toggle_sort("ram")
            QApplication.processEvents()
            self.assertEqual(page._sec_available._ram_btn.text(), "RAM ↑")
            page.close()

    def test_role_dropdown_filtering_and_use_for_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()
            en_combo = page._role_cards._combos["english"]
            ot_combo = page._role_cards._combos["other"]
            en_ids = [en_combo.itemData(i) for i in range(en_combo.count())]
            ot_ids = [ot_combo.itemData(i) for i in range(ot_combo.count())]
            self.assertNotIn("parakeet-tdt-0.6b-v2", en_ids)
            self.assertNotIn("whisper-small.en", ot_ids)

            page._open_drawer("whisper-small.en")
            QApplication.processEvents()
            self.assertTrue(page.drawer.isVisible())
            page._on_role_changed("english", "whisper-small")
            self.assertEqual(page._roles["english"], "whisper-small")
            page._close_drawer()
            QApplication.processEvents()
            page.close()

    def test_all_row_states_and_drawer_focus_return(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()

            row = page._rows["whisper-tiny.en"]
            with (
                patch.object(mgr, "enqueue") as mock_enq,
                patch.object(mgr, "cancel_model") as mock_cancel,
            ):
                QTest.mouseClick(row._download_btn, Qt.MouseButton.LeftButton)
                mock_enq.assert_called_once()
                self.assertIsNone(page._open_id)

                row.sync_state("queued")
                self.assertEqual(row._pct_lbl.text(), "Queued")
                self.assertTrue(page.has_active_timers())

                row.sync_state("downloading")
                row.set_progress(42, 100, 1000.0, 5)
                self.assertEqual(row._pct_lbl.text(), "42%")
                QTest.mouseClick(row._cancel_btn, Qt.MouseButton.LeftButton)
                mock_cancel.assert_called_once_with("whisper-tiny.en")

                row.sync_state("verifying")
                self.assertEqual(row._pct_lbl.text(), "Verifying")

                row.sync_state("failed", error="Network error")
                self.assertTrue(row._retry_btn.isVisible())
                self.assertTrue(row._delete_btn.isVisible())
                QTest.mouseClick(row._retry_btn, Qt.MouseButton.LeftButton)
                self.assertEqual(mock_enq.call_count, 2)

            row.sync_state("installed", in_use=True)
            self.assertFalse(row._delete_btn.isEnabled())
            self.assertTrue(row._in_use_badge.isVisible())

            row.sync_state("installed", in_use=False)
            with patch.object(
                QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes
            ):
                QTest.mouseClick(row._delete_btn, Qt.MouseButton.LeftButton)

            with patch.object(settings, "save"):
                snap = settings.snapshot()
                try:
                    settings.update(ui={"reduce_motion": True})
                    QTest.mouseClick(row.arrow_btn, Qt.MouseButton.LeftButton)
                    QApplication.processEvents()
                    self.assertTrue(page.drawer.isVisible())
                    QTest.mouseClick(page.drawer.close_btn, Qt.MouseButton.LeftButton)
                    QApplication.processEvents()
                    self.assertFalse(page.drawer.isVisible())
                    self.assertEqual(page.focusWidget(), row.arrow_btn)
                finally:
                    settings.apply_snapshot(snap)
            page.close()

    def test_timers_stop_when_hidden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()
            self.assertFalse(page.has_active_timers())
            page._rows["whisper-tiny.en"].sync_state("queued")
            QApplication.processEvents()
            self.assertTrue(page.has_active_timers())
            page.hide()
            QApplication.processEvents()
            self.assertFalse(page.has_active_timers())

    def test_cancel_button_inside_ring_cancels_without_opening_drawer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()

            row = page._rows["whisper-tiny.en"]
            row.sync_state("downloading")
            row.set_progress(42, 100, 1000.0, 5)
            QApplication.processEvents()

            center = row._ring_host.mapTo(row, row._ring_host.rect().center())
            self.assertIs(row.childAt(center), row._cancel_btn)

            with patch.object(mgr, "cancel_model") as mock_cancel:
                QTest.mouseClick(row._cancel_btn, Qt.MouseButton.LeftButton)
                QApplication.processEvents()
                mock_cancel.assert_called_once_with("whisper-tiny.en")
            self.assertIsNone(page._open_id)
            self.assertFalse(page.drawer.isVisible())
            page.close()

    def test_progress_does_not_flash_to_zero_on_state_refresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            row = page._rows["whisper-tiny.en"]
            row.sync_state("downloading")
            row.set_progress(63, 100, 1000.0, 5)
            page._open_drawer("whisper-tiny.en")
            page.drawer.update_live_state("downloading")
            page.drawer.set_progress(63, 100)

            row.sync_state("downloading")
            page.drawer.update_live_state("downloading")
            self.assertEqual(row._pct_lbl.text(), "63%")
            self.assertAlmostEqual(row._ring._progress or 0.0, 0.63)
            self.assertEqual(page.drawer._dl_pct.text(), "63%")
            self.assertAlmostEqual(page.drawer._ring._progress or 0.0, 0.63)

            row.sync_state("queued")
            row.sync_state("downloading")
            self.assertEqual(row._pct_lbl.text(), "0%")

    def test_set_theme_propagates_without_saving_settings(self) -> None:
        from ui.theme import get_theme

        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            dark = get_theme("dark")
            page.set_theme("dark")
            row = page._rows["whisper-tiny.en"]
            self.assertEqual(row._theme, dark)
            self.assertEqual(row._ring._theme, dark)
            self.assertEqual(page.drawer._theme, dark)
            self.assertEqual(page.drawer._ring._theme, dark)

    def test_refresh_status_caches_hardware_for_same_models_dir(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp_a,
            tempfile.TemporaryDirectory() as tmp_b,
        ):
            _mgr, page = self._make_page(Path(tmp_a))
            hw = HardwareInfo("CPU", 4, 8, 16000, 8000, False, "", 50000)
            with patch("ui.models.page.detect_hardware", return_value=hw) as mock_hw:
                page.refresh_status(None)
                page.refresh_status(None)
                self.assertEqual(mock_hw.call_count, 0)
                page.refresh_status({"models": {"dir": tmp_b}})
                self.assertEqual(mock_hw.call_count, 1)

    def test_real_settings_window_screenshots(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            out_dir = Path(temp_dir)
            win = SettingsWindow()
            win._outer_stack.setCurrentIndex(0)
            win._select_page(2)
            win.resize(960, 680)
            win.show()
            QTest.qWait(220)
            QApplication.processEvents()

            win.apply_theme("light")
            QApplication.processEvents()
            self.assertTrue(win.grab().save(str(out_dir / "models_light.png")))

            win.apply_theme("dark")
            QApplication.processEvents()
            self.assertTrue(win.grab().save(str(out_dir / "models_dark.png")))

            row = win.models_page._rows["whisper-tiny.en"]
            row.sync_state("downloading")
            row.set_progress(48, 100, 3_500_000.0, 12)
            from PySide6.QtWidgets import QScrollArea

            vp = win.models_page.parentWidget()
            scroll = vp.parentWidget() if vp is not None else None
            if isinstance(scroll, QScrollArea):
                scroll.ensureWidgetVisible(row)
            QApplication.processEvents()
            self.assertTrue(win.grab().save(str(out_dir / "models_downloading.png")))
            if isinstance(scroll, QScrollArea):
                scroll.verticalScrollBar().setValue(0)

            with patch.object(settings, "save"):
                snap = settings.snapshot()
                try:
                    settings.update(ui={"reduce_motion": True})
                    win.models_page._open_drawer("hima-asr-onnx-int8")
                    QApplication.processEvents()
                    self.assertTrue(
                        win.grab().save(str(out_dir / "models_panel_open.png"))
                    )
                    win.models_page._close_drawer()
                finally:
                    settings.apply_snapshot(snap)

            for name in (
                "models_light.png",
                "models_dark.png",
                "models_downloading.png",
                "models_panel_open.png",
            ):
                self.assertGreater((out_dir / name).stat().st_size, 0)

            win.allow_close()
            win.close()

    def test_remove_clears_failed_download_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manager, page = self._make_page(Path(temp_dir))
            entry = page._by_id["whisper-tiny.en"]
            manager._set_state(entry.id, "failed", "Disk full")
            page.refresh_status(None)
            self.assertEqual(page._effective_state(entry), "failed")
            self.assertEqual(manager.error_of(entry.id), "Disk full")

            page._on_remove(entry.id)
            self.assertEqual(page._effective_state(entry), "not_installed")
            self.assertEqual(manager.error_of(entry.id), "")
