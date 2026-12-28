import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import PropertyMock, patch

from PySide6.QtWidgets import QApplication

from constants.settings import settings
from models.catalog import (
    get_model_specs,
    is_model_installed,
    managed_model_dir,
    move_models,
    remove_model_files,
    resolve_model_dir,
    resolve_model_file,
)
from models.download.compat import DownloadManager
from models.download.transfer import ModelTransfer
from models.registry import load_registry, resolve_registry_entry
from schemas.models import RegistryEntry, RegistryFile, RegistrySource
from ui.settings_window import SettingsWindow


def _make_entry_with_size(model_id: str, rel_path: str, size: int) -> RegistryEntry:
    return RegistryEntry(
        id=model_id,
        name=model_id,
        vendor="Test",
        family="Test",
        category="transcription",
        description="Test",
        source=RegistrySource("huggingface", "test/repo", "main"),
        files=(RegistryFile(rel_path, size, ""),),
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
        status="verified",
        unavailable_reason="",
        notes="",
        info_url="https://huggingface.co/test/repo",
    )


class ModelResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])

    def test_catalog_resolves_legacy_managed_model_dir(self) -> None:
        spec = get_model_specs(whisper_model="small.en")["whisper"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = managed_model_dir(root, spec)
            target.mkdir(parents=True)
            for item in spec.files:
                (target / item.rel_path).write_bytes(b"weights")
            self.assertEqual(resolve_model_dir(root, spec), target)
            self.assertEqual(
                resolve_model_file(root, spec, "model.bin"),
                target / "model.bin",
            )
            self.assertTrue(is_model_installed(root, spec))
            remove_model_files(root, spec)
            self.assertFalse(target.exists())

    def test_move_models_moves_managed_at_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src"
            dst = Path(tmp) / "dst"
            managed = src / "whisper@main"
            managed.mkdir(parents=True)
            (managed / "model.bin").write_bytes(b"abc")
            move_models(src, dst)
            self.assertFalse(managed.exists())
            self.assertTrue((dst / "whisper@main" / "model.bin").is_file())

    def test_resume_offset_handles_zero_and_exact_expected_size(self) -> None:
        entry = _make_entry_with_size("whisper", "model.bin", 0)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "whisper@main"
            dest.mkdir(parents=True)
            part = dest / "model.bin.part"
            meta = dest / "model.bin.part.meta.json"
            url = "https://huggingface.co/test/repo/resolve/main/model.bin"
            part.write_bytes(b"123456")
            meta.write_text(json.dumps({"url": url, "size": 0}), encoding="utf-8")
            mgr = DownloadManager()
            transfer = ModelTransfer(entry, dest, mgr._nam)
            self.addCleanup(self._dispose_qt_objects, transfer, mgr)
            self.assertEqual(transfer._resume_offset(part, meta, url, 0), 6)
            meta.write_text(json.dumps({"url": url, "size": 6}), encoding="utf-8")
            self.assertEqual(transfer._resume_offset(part, meta, url, 6), 6)
            meta.write_text(json.dumps({"url": url, "size": 4}), encoding="utf-8")
            self.assertEqual(transfer._resume_offset(part, meta, url, 4), 0)

    def test_download_manager_aggregates_overall_progress(self) -> None:
        mgr = DownloadManager()
        self.addCleanup(self._dispose_qt_objects, mgr)
        events: list[tuple[int, int]] = []
        mgr.overall_progress.connect(lambda done, total: events.append((done, total)))
        mgr._progress_by_id = {"whisper": (0, 500), "clear": (0, 100)}
        mgr._on_child_progress("clear", 50, 100, 10.0, 5)
        mgr._on_child_progress("whisper", 250, 500, 10.0, 25)
        mgr._on_child_state("clear", "installed", "")
        self.assertEqual(events, [(50, 600), (300, 600), (350, 600)])

    def test_resolve_registry_entry_maps_legacy_ids(self) -> None:
        entries = load_registry()
        cases = [
            ("whisper", "small.en", "clear-studio.onnx", "whisper-small.en"),
            ("whisper", "base.en", "clear-studio.onnx", "whisper-base.en"),
            ("whisper", "medium.en", "clear-studio.onnx", "whisper-medium.en"),
            ("hima", "small.en", "clear-studio.onnx", "hima-asr-onnx-int8"),
            ("detector", "small.en", "clear-studio.onnx", "language-detector"),
            ("clear", "small.en", "clear-studio.onnx", "clear-studio"),
            ("clear", "small.en", "clear-natural.onnx", "clear-natural"),
            ("s1-mini", "small.en", "clear-studio.onnx", "s1-mini"),
            ("whisper-small.en", "base.en", "clear-studio.onnx", "whisper-small.en"),
        ]
        for legacy_id, whisper_model, clear_file, expected_id in cases:
            entry = resolve_registry_entry(
                entries,
                legacy_id,
                whisper_model=whisper_model,
                clear_file=clear_file,
            )
            self.assertIsNotNone(entry, legacy_id)
            assert entry is not None
            self.assertEqual(entry.id, expected_id)
            self.assertGreater(entry.total_bytes, 0)
            self.assertEqual(len(entry.source.revision), 40)
            self.assertTrue(any(file.sha256 for file in entry.files))

    def test_download_manager_start_resolves_legacy_specs_to_registry_entries(
        self,
    ) -> None:
        specs = get_model_specs(
            whisper_model="base.en", clear_file="clear-natural.onnx"
        )
        enqueued: list[RegistryEntry] = []
        with tempfile.TemporaryDirectory() as tmp:
            mgr = DownloadManager()
            self.addCleanup(self._dispose_qt_objects, mgr)
            with patch.object(mgr, "enqueue", side_effect=enqueued.append):
                mgr.start(
                    [
                        specs["whisper"],
                        specs["hima"],
                        specs["detector"],
                        specs["clear"],
                    ],
                    Path(tmp),
                )
        self.assertEqual(
            [entry.id for entry in enqueued],
            [
                "whisper-base.en",
                "hima-asr-onnx-int8",
                "language-detector",
                "clear-natural",
            ],
        )
        for entry in enqueued:
            self.assertEqual(len(entry.source.revision), 40)
            self.assertGreater(entry.total_bytes, 0)
            self.assertTrue(all(file.size > 0 for file in entry.files))
            self.assertTrue(any(file.sha256 for file in entry.files))
            self.assertEqual(mgr._progress_by_id[entry.id], (0, entry.total_bytes))

    def test_settings_save_triggers_registry_entry_downloads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            models_dir = Path(tmp)
            win = SettingsWindow()
            self.addCleanup(self._dispose_settings_window, win)
            win._draft["models"]["dir"] = str(models_dir)
            captured: list[RegistryEntry] = []
            with (
                patch.object(settings, "save"),
                patch("ui.settings_window.resolve_model_dir", return_value=None),
                patch.object(
                    win._downloader,
                    "start",
                    side_effect=lambda entries, _dir: captured.extend(entries),
                ),
            ):
                snap = settings.snapshot()
                try:
                    win._save_changes()
                finally:
                    settings.apply_snapshot(snap)
        self.assertTrue(captured)
        for entry in captured:
            self.assertIsInstance(entry, RegistryEntry)
            self.assertEqual(len(entry.source.revision), 40)
            self.assertGreater(entry.total_bytes, 0)
            self.assertTrue(any(file.sha256 for file in entry.files))

    def test_clear_model_path_resolves_selected_clear_file(self) -> None:
        from models import clear as clear_module

        entries = load_registry()
        natural_entry = resolve_registry_entry(
            entries, "clear", clear_file="clear-natural.onnx"
        )
        assert natural_entry is not None
        with tempfile.TemporaryDirectory() as tmp:
            models_dir = Path(tmp)
            target_dir = (
                models_dir / f"{natural_entry.id}@{natural_entry.source.revision}"
            )
            target_dir.mkdir(parents=True)
            expected_file = target_dir / "clear-natural.onnx"
            expected_file.write_bytes(b"x" * natural_entry.files[0].size)
            with (
                patch.object(
                    type(clear_module.settings),
                    "clear_file",
                    new_callable=PropertyMock,
                    return_value="clear-natural.onnx",
                ),
                patch.object(
                    type(clear_module.settings),
                    "models_dir",
                    new_callable=PropertyMock,
                    return_value=models_dir,
                ),
            ):
                self.assertEqual(clear_module.model_path(), str(expected_file))

    def test_download_signals_handle_bytes_above_int32_max(self) -> None:
        mgr = DownloadManager()
        self.addCleanup(self._dispose_qt_objects, mgr)
        large_total = 3_090_835_702
        large_done = 2_500_000_000
        progress_events: list[tuple[str, int, int, float, int]] = []
        overall_events: list[tuple[int, int]] = []
        mgr.progress.connect(
            lambda mid, done, total, speed, eta: progress_events.append(
                (mid, done, total, speed, eta)
            )
        )
        mgr.overall_progress.connect(
            lambda done, total: overall_events.append((done, total))
        )
        mgr.progress.emit("whisper-large-v3", large_done, large_total, 1234.5, 42)
        self.assertEqual(
            progress_events,
            [("whisper-large-v3", large_done, large_total, 1234.5, 42)],
        )
        self.assertEqual(overall_events, [(large_done, large_total)])

    def test_settings_remove_and_retry_accept_registry_ids(self) -> None:
        entry = resolve_registry_entry(load_registry(), "whisper-small.en")
        assert entry is not None
        with tempfile.TemporaryDirectory() as tmp:
            models_dir = Path(tmp)
            target_dir = models_dir / f"{entry.id}@{entry.source.revision}"
            target_dir.mkdir(parents=True)
            (target_dir / "model.bin").write_bytes(b"weights")
            win = SettingsWindow()
            self.addCleanup(self._dispose_settings_window, win)
            win._draft["models"]["dir"] = str(models_dir)

            win._on_remove_model("whisper-small.en")
            self.assertFalse(target_dir.exists())

            started: list[RegistryEntry] = []
            with patch.object(
                win._downloader,
                "start",
                side_effect=lambda entries, _dir: started.extend(entries),
            ):
                win._on_retry_model("whisper-small.en")
            self.assertEqual([item.id for item in started], ["whisper-small.en"])

    def test_settings_save_uses_english_role_instead_of_whisper_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win = SettingsWindow()
            self.addCleanup(self._dispose_settings_window, win)
            win._draft["models"]["dir"] = tmp
            win._draft["roles"]["english"] = "parakeet-unified-en-0.6b"
            captured: list[RegistryEntry] = []
            with (
                patch.object(settings, "save"),
                patch("ui.settings_window.resolve_model_dir", return_value=None),
                patch.object(
                    win._downloader,
                    "start",
                    side_effect=lambda entries, _dir: captured.extend(entries),
                ),
            ):
                snap = settings.snapshot()
                try:
                    win._save_changes()
                finally:
                    settings.apply_snapshot(snap)
        ids = [entry.id for entry in captured]
        self.assertIn("parakeet-unified-en-0.6b", ids)
        self.assertNotIn("whisper-small.en", ids)

    @staticmethod
    def _dispose_settings_window(win: SettingsWindow) -> None:
        win.allow_close()
        win.close()
        win.deleteLater()
        QApplication.processEvents()

    @staticmethod
    def _dispose_qt_objects(*objects: object) -> None:
        for obj in objects:
            delete_later = getattr(obj, "deleteLater", None)
            if callable(delete_later):
                delete_later()
        QApplication.processEvents()
