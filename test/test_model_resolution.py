import json
import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication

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
from schemas.models import RegistryEntry, RegistryFile, RegistrySource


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

    @staticmethod
    def _dispose_qt_objects(*objects: object) -> None:
        for obj in objects:
            delete_later = getattr(obj, "deleteLater", None)
            if callable(delete_later):
                delete_later()
        QApplication.processEvents()
