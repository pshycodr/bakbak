import hashlib
import http.server
import os
import tempfile
import threading
import unittest
from collections import namedtuple
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication

from models.catalog import ModelFile, ModelSpec
from models.download_manager import (
    STATE_FAILED,
    STATE_INSTALLED,
    DownloadManager,
)

_app = QCoreApplication.instance() or QCoreApplication([])


class _RangeHandler(http.server.BaseHTTPRequestHandler):
    payload: bytes = b""

    def log_message(self, format, *args) -> None:
        del format, args

    def do_GET(self) -> None:
        data = self.payload
        range_hdr = self.headers.get("Range")
        if range_hdr and range_hdr.startswith("bytes="):
            start = int(range_hdr.split("=", 1)[1].split("-", 1)[0] or 0)
            if start >= len(data):
                self.send_response(416)
                self.end_headers()
                return
            slice_data = data[start:]
            self.send_response(206)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(len(slice_data)))
            self.send_header(
                "Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}"
            )
            self.end_headers()
            self.wfile.write(slice_data)
            return

        self.send_response(200)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def _start_server(payload: bytes) -> tuple[http.server.ThreadingHTTPServer, str]:
    class Handler(_RangeHandler):
        pass

    Handler.payload = payload
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    host, port = srv.server_address
    return srv, f"http://{host}:{port}/model.bin"


def _spec(url: str, size: int, sha256: str | None = None) -> ModelSpec:
    return ModelSpec(
        model_id="clear",
        title="Test Model",
        subtitle="Test",
        repo="test/repo",
        revision="main",
        approx_bytes=max(size, 1),
        files=(ModelFile(rel_path="model.bin", url=url, size=size, sha256=sha256),),
        licence_name="MIT",
        licence_url="https://example.com",
    )


def _run_download(
    mgr: DownloadManager, spec: ModelSpec, models_dir: Path
) -> tuple[bool, list[tuple[str, str, str]]]:
    events: list[tuple[str, str, str]] = []
    done: list[bool] = []
    mgr.state_changed.connect(lambda mid, st, msg: events.append((mid, st, msg)))
    mgr.finished.connect(lambda ok: done.append(ok))
    mgr.start([spec], models_dir)
    mgr.wait(5000)
    _app.processEvents()
    return (done[0] if done else False), events


class DownloadManagerTests(unittest.TestCase):
    def test_download_success(self) -> None:
        payload = b"bakbak-model-bytes-" * 2048
        digest = hashlib.sha256(payload).hexdigest()
        srv, url = _start_server(payload)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                models_dir = Path(tmp)
                mgr = DownloadManager()
                ok, events = _run_download(
                    mgr, _spec(url, len(payload), digest), models_dir
                )
                self.assertTrue(ok)
                self.assertEqual(events[-1][1], STATE_INSTALLED)
                target = models_dir / "local" / "test--repo" / "model.bin"
                self.assertEqual(target.read_bytes(), payload)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_resume_from_part_file(self) -> None:
        payload = b"resumable-payload-" * 1024
        digest = hashlib.sha256(payload).hexdigest()
        srv, url = _start_server(payload)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                models_dir = Path(tmp)
                dest_dir = models_dir / "local" / "test--repo"
                dest_dir.mkdir(parents=True)
                (dest_dir / "model.bin.part").write_bytes(payload[:500])

                mgr = DownloadManager()
                ok, events = _run_download(
                    mgr, _spec(url, len(payload), digest), models_dir
                )
                self.assertTrue(ok)
                self.assertEqual(events[-1][1], STATE_INSTALLED)
                self.assertEqual((dest_dir / "model.bin").read_bytes(), payload)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_size_mismatch_fails(self) -> None:
        payload = b"abc123" * 500
        srv, url = _start_server(payload)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                mgr = DownloadManager()
                ok, events = _run_download(
                    mgr, _spec(url, len(payload) + 100), Path(tmp)
                )
                self.assertFalse(ok)
                self.assertEqual(events[-1][1], STATE_FAILED)
                self.assertIn("Size mismatch", events[-1][2])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_hash_mismatch_fails(self) -> None:
        payload = b"hash-check-bytes" * 500
        srv, url = _start_server(payload)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                mgr = DownloadManager()
                ok, events = _run_download(
                    mgr, _spec(url, len(payload), "0" * 64), Path(tmp)
                )
                self.assertFalse(ok)
                self.assertEqual(events[-1][1], STATE_FAILED)
                self.assertIn("Hash mismatch", events[-1][2])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_no_space_fails_cleanly(self) -> None:
        payload = b"disk-space-bytes" * 500
        srv, url = _start_server(payload)
        Usage = namedtuple("Usage", ["total", "used", "free"])
        try:
            with tempfile.TemporaryDirectory() as tmp:
                mgr = DownloadManager()
                with patch(
                    "models.download_manager.shutil.disk_usage",
                    return_value=Usage(1000, 999, 1),
                ):
                    ok, events = _run_download(mgr, _spec(url, len(payload)), Path(tmp))
                self.assertFalse(ok)
                self.assertEqual(events[-1][1], STATE_FAILED)
                self.assertIn("disk space", events[-1][2].lower())
        finally:
            srv.shutdown()
            srv.server_close()

    def test_permission_error_fails_cleanly(self) -> None:
        payload = b"perm-check" * 200
        srv, url = _start_server(payload)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                readonly = Path(tmp) / "locked"
                readonly.mkdir()
                os.chmod(readonly, 0o555)
                try:
                    mgr = DownloadManager()
                    ok, events = _run_download(mgr, _spec(url, len(payload)), readonly)
                finally:
                    os.chmod(readonly, 0o755)
                self.assertFalse(ok)
                self.assertEqual(events[-1][1], STATE_FAILED)
                self.assertIn("permission", events[-1][2].lower())
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
