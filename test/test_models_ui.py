import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from models.download import AsyncDownloadManager
from schemas.hardware import HardwareInfo
from ui.models import ModelsPage
from ui.theme import build_stylesheet, get_theme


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
                "ui": {"reduce_motion": False},
            }
        )
        page.resize(920, 680)
        return mgr, page

    def test_search_filter_sort_and_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()

            QTest.keyClicks(page.search_input, "parakeet")
            QApplication.processEvents()
            self.assertTrue(page._rows["parakeet-tdt-0.6b-v2"].isVisible())
            self.assertFalse(page._rows["whisper-small.en"].isVisible())

            QTest.keyClick(page.search_input, Qt.Key.Key_Escape)
            QApplication.processEvents()
            self.assertEqual(page.search_input.text(), "")
            self.assertTrue(page._rows["whisper-small.en"].isVisible())

            QTest.mouseClick(page._filter_btns["Indian"], Qt.MouseButton.LeftButton)
            QApplication.processEvents()
            self.assertTrue(page._rows["hima-asr-onnx-int8"].isVisible())
            self.assertFalse(page._rows["parakeet-tdt-0.6b-v2"].isVisible())

            QTest.mouseClick(page._filter_btns["All"], Qt.MouseButton.LeftButton)
            QApplication.processEvents()
            page.close()

    def test_arrow_navigation_and_expand_drawer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()

            row = page._rows["whisper-small.en"]
            row.setFocus()
            QApplication.processEvents()
            self.assertFalse(row._drawer.isVisible())
            QTest.keyClick(row, Qt.Key.Key_Return)
            QApplication.processEvents()
            self.assertTrue(row._drawer.isVisible())
            QTest.keyClick(row, Qt.Key.Key_Down)
            QApplication.processEvents()
            self.assertNotEqual(page.focusWidget(), row)
            page.close()

    def test_download_cancel_retry_delete_and_role_swap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mgr, page = self._make_page(root)
            page.show()
            QApplication.processEvents()

            row = page._rows["whisper-tiny.en"]
            with (
                patch.object(mgr, "enqueue") as mock_enq,
                patch.object(mgr, "cancel_model") as mock_cancel,
            ):
                QTest.mouseClick(row._primary_btn, Qt.MouseButton.LeftButton)
                mock_enq.assert_called_once()

                row.sync_state("downloading")
                self.assertEqual(row._primary_btn.text(), "Cancel")
                QTest.mouseClick(row._primary_btn, Qt.MouseButton.LeftButton)
                mock_cancel.assert_called_once_with("whisper-tiny.en")

                row.sync_state("failed", error="Network error")
                self.assertEqual(row._primary_btn.text(), "Retry")
                QTest.mouseClick(row._primary_btn, Qt.MouseButton.LeftButton)
                self.assertEqual(mock_enq.call_count, 2)

            row.sync_state("installed", protected=False)
            with patch.object(
                QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes
            ):
                QTest.mouseClick(row._secondary_btn, Qt.MouseButton.LeftButton)
            QApplication.processEvents()

            draft_changes: list[bool] = []
            page.draft_changed.connect(lambda: draft_changes.append(True))
            page._on_role_changed("english", "whisper-tiny.en")
            self.assertEqual(page._roles["english"], "whisper-tiny.en")
            self.assertTrue(draft_changes)
            page.close()

    def test_timers_stop_when_hidden_and_idle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page.show()
            QApplication.processEvents()
            self.assertFalse(page.has_active_timers())

            row = page._rows["whisper-tiny.en"]
            row.sync_state("queued")
            QApplication.processEvents()
            self.assertTrue(page.has_active_timers())

            page.hide()
            QApplication.processEvents()
            self.assertFalse(page.has_active_timers())

    def test_render_offscreen_screenshots_dark_and_light(self) -> None:
        out_dir = Path("reports/settings")
        out_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            _mgr, page = self._make_page(Path(tmp))
            page._rows["whisper-tiny.en"].sync_state("downloading")
            page._rows["whisper-tiny.en"].set_progress(
                12_000_000, 74_000_000, 4_200_000.0, 14
            )
            page._rows["whisper-base.en"].sync_state(
                "failed", error="Checksum mismatch"
            )
            page._rows["whisper-small.en"].sync_state("installed", protected=True)

            from PySide6.QtWidgets import QVBoxLayout, QWidget

            host = QWidget()
            host.setObjectName("SettingsRoot")
            lay = QVBoxLayout(host)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.addWidget(page)

            app = QApplication.instance()
            assert isinstance(app, QApplication)
            for mode in ("dark", "light"):
                app.setStyleSheet(build_stylesheet(get_theme(mode)))
                host.show()
                QApplication.processEvents()
                pix = host.grab()
                self.assertFalse(pix.isNull())
                pix.save(str(out_dir / f"models_page_{mode}.png"))
                host.hide()
