import hashlib
import json
import tempfile
import threading
import unittest
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar
from unittest.mock import patch

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from models.download import AsyncDownloadManager, is_entry_installed, remove_model_files
from schemas.models import RegistryEntry, RegistryFile, RegistrySource


class _FakeStorage:
    def __init__(self, free_bytes: int, valid: bool = True) -> None:
        self._free = free_bytes
        self._valid = valid

    def bytesAvailable(self) -> int:
        return self._free

    def isValid(self) -> bool:
        return self._valid


class _RangeHandler(BaseHTTPRequestHandler):
    payloads: ClassVar[dict[str, bytes]] = {}

    def log_message(self, format: str, *args: object) -> None:
        del format, args

    def do_GET(self) -> None:
        data = self.payloads.get(self.path)
        if data is None:
            self.send_response(404)
            self.end_headers()
            return
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            start = int(rng.removeprefix("bytes=").split("-", 1)[0])
            chunk = data[start:]
            self.send_response(206)
            self.send_header(
                "Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}"
            )
            self.send_header("Content-Length", str(len(chunk)))
            self.end_headers()
            self.wfile.write(chunk)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def _make_entry(
    model_id: str,
    rel_path: str,
    data: bytes,
    *,
    sha256: str | None = None,
    size: int | None = None,
) -> RegistryEntry:
    digest = sha256 if sha256 is not None else hashlib.sha256(data).hexdigest()
    fsize = size if size is not None else len(data)
    return RegistryEntry(
        id=model_id,
        name=model_id,
        vendor="Test",
        family="Test",
        category="transcription",
        description="Test",
        source=RegistrySource("huggingface", "test/repo", "a" * 40),
        files=(RegistryFile(rel_path, fsize, digest),),
        total_bytes=fsize,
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
        info_url="https://huggingface.co/test/repo",
    )


def _run_until_finished(mgr: AsyncDownloadManager, timeout_ms: int = 5000) -> None:
    loop = QEventLoop()
    mgr.queue_finished.connect(loop.quit)
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec()


class AsyncDownloadTests(unittest.TestCase):
    server: ClassVar[ThreadingHTTPServer]
    thread: ClassVar[threading.Thread]
    base_url: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _RangeHandler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_download_success_and_remove_protection(self) -> None:
        payload = b"hello bakbak model weights" * 100
        entry = _make_entry("m1", "model.bin", payload)
        _RangeHandler.payloads[f"/test/repo/resolve/{'a' * 40}/model.bin"] = payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mgr = AsyncDownloadManager(
                root,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            mgr.enqueue(entry)
            _run_until_finished(mgr)
            self.assertEqual(mgr.state_of(entry), "installed")
            self.assertTrue(is_entry_installed(root, entry))
            with self.assertRaises(ValueError):
                remove_model_files(root, entry, {"m1"})
            remove_model_files(root, entry, set())
            self.assertFalse(is_entry_installed(root, entry))

    def test_resume_from_part_file(self) -> None:
        payload = b"0123456789abcdef" * 500
        entry = _make_entry("m-res", "weights.bin", payload)
        url_path = f"/test/repo/resolve/{'a' * 40}/weights.bin"
        _RangeHandler.payloads[url_path] = payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / f"m-res@{'a' * 40}"
            dest.mkdir(parents=True)
            part = dest / "weights.bin.part"
            meta = dest / "weights.bin.part.meta.json"
            part.write_bytes(payload[:1000])
            meta.write_text(
                json.dumps({"url": f"{self.base_url}{url_path}", "size": len(payload)}),
                encoding="utf-8",
            )
            mgr = AsyncDownloadManager(
                root,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            mgr.enqueue(entry)
            _run_until_finished(mgr)
            self.assertEqual(mgr.state_of(entry), "installed")
            self.assertEqual((dest / "weights.bin").read_bytes(), payload)

    def test_corrupted_hash_fails_and_cleans_part(self) -> None:
        payload = b"corrupt-data-test" * 20
        entry = _make_entry("m-bad", "bad.bin", payload, sha256="0" * 64)
        _RangeHandler.payloads[f"/test/repo/resolve/{'a' * 40}/bad.bin"] = payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mgr = AsyncDownloadManager(
                root,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            mgr.enqueue(entry)
            _run_until_finished(mgr)
            self.assertEqual(mgr.state_of(entry), "failed")
            self.assertIn("SHA-256", mgr.error_of("m-bad"))
            dest = root / f"m-bad@{'a' * 40}"
            self.assertFalse((dest / "bad.bin.part").exists())

    def test_disk_space_check_rejects_insufficient(self) -> None:
        payload = b"x" * 1024
        entry = _make_entry("m-full", "f.bin", payload)
        with tempfile.TemporaryDirectory() as tmp:
            mgr = AsyncDownloadManager(
                Path(tmp),
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
                storage_factory=lambda _p: _FakeStorage(100),
            )
            mgr.enqueue(entry)
            self.assertEqual(mgr.state_of(entry), "failed")
            self.assertIn("disk space", mgr.error_of("m-full"))

    def test_cancel_leaves_no_part_file(self) -> None:
        payload = b"cancel-me" * 100_000
        entry = _make_entry("m-cancel", "c.bin", payload)
        _RangeHandler.payloads[f"/test/repo/resolve/{'a' * 40}/c.bin"] = payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mgr = AsyncDownloadManager(
                root,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            loop = QEventLoop()
            cancelled = False

            def on_prog(
                mid: str, done: int, total: int, speed: float, eta: int
            ) -> None:
                nonlocal cancelled
                del total, speed, eta
                if mid == "m-cancel" and not cancelled and done > 0:
                    cancelled = True
                    mgr.cancel_model("m-cancel")
                    QTimer.singleShot(50, loop.quit)

            mgr.progress.connect(on_prog)
            mgr.enqueue(entry)
            QTimer.singleShot(3000, loop.quit)
            loop.exec()
            self.assertTrue(cancelled)
            self.assertEqual(mgr.state_of(entry), "not_installed")
            self.assertEqual(list(root.rglob("*.part")), [])

    def test_network_error_preserves_part_and_meta(self) -> None:
        payload = b"partial-weights-" * 200
        entry = _make_entry("m-net", "net.bin", payload)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / f"m-net@{'a' * 40}"
            dest.mkdir(parents=True)
            part = dest / "net.bin.part"
            meta = dest / "net.bin.part.meta.json"
            url = f"http://127.0.0.1:1/test/repo/resolve/{'a' * 40}/net.bin"
            part.write_bytes(payload[:500])
            meta.write_text(
                json.dumps({"url": url, "size": len(payload)}),
                encoding="utf-8",
            )
            mgr = AsyncDownloadManager(
                root,
                base_url="http://127.0.0.1:1",
                extra_hosts=("127.0.0.1",),
            )
            mgr.enqueue(entry)
            _run_until_finished(mgr)
            self.assertEqual(mgr.state_of(entry), "failed")
            self.assertTrue(part.is_file())
            self.assertTrue(meta.is_file())
            self.assertEqual(part.stat().st_size, 500)

    def test_multifile_progress_does_not_double_count_on_verify(self) -> None:
        first_payload = b"first-part" * 12
        second_payload = b"second-part-data" * 20
        total_expected = len(first_payload) + len(second_payload)
        base = _make_entry("m-multi", "first.bin", first_payload)
        entry = replace(
            base,
            files=(
                RegistryFile(
                    "first.bin",
                    len(first_payload),
                    hashlib.sha256(first_payload).hexdigest(),
                ),
                RegistryFile(
                    "second.bin",
                    len(second_payload),
                    hashlib.sha256(second_payload).hexdigest(),
                ),
            ),
            total_bytes=total_expected,
        )
        prefix = f"/test/repo/resolve/{'a' * 40}"
        _RangeHandler.payloads[f"{prefix}/first.bin"] = first_payload
        _RangeHandler.payloads[f"{prefix}/second.bin"] = second_payload
        events: list[tuple[int, int]] = []
        with tempfile.TemporaryDirectory() as tmp:
            mgr = AsyncDownloadManager(
                Path(tmp),
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            mgr.progress.connect(
                lambda _mid, done, total, _speed, _eta: events.append((done, total))
            )
            mgr.enqueue(entry)
            _run_until_finished(mgr)
            self.assertEqual(mgr.state_of(entry), "installed")
        self.assertTrue(events)
        done_values = [pair[0] for pair in events]
        total_values = [pair[1] for pair in events]
        self.assertEqual(max(total_values), total_expected)
        self.assertLessEqual(max(done_values), total_expected)
        self.assertEqual(done_values, sorted(done_values))
        self.assertEqual(events[-1], (total_expected, total_expected))

    def test_disk_write_and_open_errors_emit_finished_once(self) -> None:
        from models.download.transfer import ModelTransfer

        payload = b"disk-error-test" * 20
        entry = _make_entry("m-disk", "disk.bin", payload)
        url_path = f"/test/repo/resolve/{'a' * 40}/disk.bin"
        _RangeHandler.payloads[url_path] = payload

        class _FullFile:
            def write(self, _data: bytes) -> int:
                raise OSError(28, "No space left on device")

            def close(self) -> None:
                return None

        real_open = Path.open

        def _fake_full_open(
            path_self: Path,
            mode: str = "r",
            buffering: int = -1,
            encoding: str | None = None,
            errors: str | None = None,
            newline: str | None = None,
        ) -> object:
            if path_self.suffix == ".part":
                return _FullFile()
            return real_open(path_self, mode, buffering, encoding, errors, newline)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mgr = AsyncDownloadManager(
                root, base_url=self.base_url, extra_hosts=("127.0.0.1",)
            )
            finished: list[tuple[str, bool, str]] = []
            transfer = ModelTransfer(
                entry,
                root / f"m-disk@{'a' * 40}",
                mgr._nam,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            transfer.finished.connect(
                lambda mid, ok, msg: finished.append((mid, ok, msg))
            )
            loop = QEventLoop()
            transfer.finished.connect(loop.quit)
            with patch.object(Path, "open", autospec=True, side_effect=_fake_full_open):
                transfer.start()
                QTimer.singleShot(3000, loop.quit)
                loop.exec()
            self.assertEqual(len(finished), 1)
            self.assertFalse(finished[0][1])
            self.assertIn("Disk write failed", finished[0][2])

            finished_open: list[tuple[str, bool, str]] = []
            transfer2 = ModelTransfer(
                entry,
                root / f"m-open@{'a' * 40}",
                mgr._nam,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            transfer2.finished.connect(
                lambda mid, ok, msg: finished_open.append((mid, ok, msg))
            )
            loop2 = QEventLoop()
            transfer2.finished.connect(loop2.quit)
            with patch.object(Path, "open", side_effect=PermissionError("denied")):
                transfer2.start()
                QTimer.singleShot(3000, loop2.quit)
                loop2.exec()
            self.assertEqual(len(finished_open), 1)
            self.assertFalse(finished_open[0][1])
            self.assertIn("File write error", finished_open[0][2])
            transfer.deleteLater()
            transfer2.deleteLater()
            mgr.deleteLater()
            QApplication.processEvents()

    def test_zero_size_entry_rejects_empty_and_corrupt_existing_files(self) -> None:
        payload = b"valid-model-content" * 10
        digest = hashlib.sha256(payload).hexdigest()
        entry = _make_entry("m-zero", "model.bin", payload, size=0, sha256=digest)
        url_path = f"/test/repo/resolve/{'a' * 40}/model.bin"
        _RangeHandler.payloads[url_path] = payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / f"m-zero@{'a' * 40}"
            dest.mkdir(parents=True)
            model_file = dest / "model.bin"

            model_file.write_bytes(b"")
            self.assertFalse(is_entry_installed(root, entry))

            model_file.write_bytes(b"corrupt")
            self.assertFalse(is_entry_installed(root, entry))

            mgr = AsyncDownloadManager(
                root,
                base_url=self.base_url,
                extra_hosts=("127.0.0.1",),
            )
            mgr.enqueue(entry)
            _run_until_finished(mgr)
            self.assertEqual(mgr.state_of(entry), "installed")
            self.assertEqual(model_file.read_bytes(), payload)
            self.assertTrue(is_entry_installed(root, entry))
            mgr.deleteLater()
            QApplication.processEvents()


class AllowedUrlTests(unittest.TestCase):
    def test_rejects_plaintext_http_for_huggingface_hosts(self) -> None:
        from models.download.transfer import is_allowed_url

        self.assertFalse(is_allowed_url("http://huggingface.co/model.bin"))
        self.assertFalse(is_allowed_url("http://cdn-lfs.huggingface.co/model.bin"))
        self.assertFalse(is_allowed_url("http://cdn.hf.co/model.bin"))
        self.assertTrue(is_allowed_url("https://huggingface.co/model.bin"))
        self.assertTrue(is_allowed_url("https://cdn-lfs.huggingface.co/model.bin"))
        self.assertTrue(is_allowed_url("https://cdn.hf.co/model.bin"))

    def test_allows_http_only_for_extra_hosts(self) -> None:
        from models.download.transfer import is_allowed_url

        self.assertTrue(
            is_allowed_url(
                "http://127.0.0.1:8080/model.bin", extra_hosts=("127.0.0.1",)
            )
        )
        self.assertTrue(
            is_allowed_url(
                "https://127.0.0.1:8080/model.bin", extra_hosts=("127.0.0.1",)
            )
        )
        self.assertFalse(
            is_allowed_url("ftp://127.0.0.1:8080/model.bin", extra_hosts=("127.0.0.1",))
        )
        self.assertFalse(
            is_allowed_url(
                "http://huggingface.co/model.bin", extra_hosts=("127.0.0.1",)
            )
        )
        self.assertFalse(
            is_allowed_url("https://evil.example.com/model.bin", extra_hosts=())
        )


class DownloadManagerAndRemovalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])

    def test_start_emits_finished_when_all_entries_installed(self) -> None:
        from models.download.compat import DownloadManager
        from models.download.storage import model_install_dir

        payload = b"already-installed-data"
        entry = _make_entry("m-installed", "model.bin", payload)
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dest = model_install_dir(root, entry)
            dest.mkdir(parents=True)
            (dest / "model.bin").write_bytes(payload)

            manager = DownloadManager()
            results: list[tuple[bool, str]] = []
            manager.finished.connect(lambda ok, message: results.append((ok, message)))
            manager.start([entry], root)
            self.assertEqual(results, [(True, "")])
            manager.deleteLater()
            QApplication.processEvents()

    def test_remove_model_files_clears_local_and_hub_snapshots(self) -> None:
        from models.download.storage import resolve_model_dir

        payload = b"cached-model-data"
        entry = _make_entry("m-cached", "model.bin", payload)
        slug = entry.source.repo.replace("/", "--")
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            local_dir = root / "local" / slug
            local_dir.mkdir(parents=True)
            (local_dir / "model.bin").write_bytes(payload)

            snap_dir = (
                root / "hub" / f"models--{slug}" / "snapshots" / entry.source.revision
            )
            snap_dir.mkdir(parents=True)
            (snap_dir / "model.bin").write_bytes(payload)

            direct_snap = root / f"models--{slug}" / "snapshots" / entry.source.revision
            direct_snap.mkdir(parents=True)
            (direct_snap / "model.bin").write_bytes(payload)

            self.assertIsNotNone(resolve_model_dir(root, entry))
            remove_model_files(root, entry, set())
            self.assertFalse(local_dir.exists())
            self.assertFalse(snap_dir.exists())
            self.assertFalse(direct_snap.exists())
            self.assertIsNone(resolve_model_dir(root, entry))
