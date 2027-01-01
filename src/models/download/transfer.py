import json
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlparse

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from models.download.storage import is_valid_model_file
from models.download.verifier import SlicedHashVerifier
from schemas.models import RegistryEntry, RegistryFile

_DEFAULT_ALLOWED_SUFFIXES = (".huggingface.co", ".hf.co")
_DEFAULT_ALLOWED_EXACT = {"huggingface.co"}
TRANSFER_TIMEOUT_MS = 60_000
MAX_TRANSIENT_RETRIES = 2
TRANSIENT_RETRY_DELAY_MS = 500
PROGRESS_THROTTLE_SECONDS = 0.08
VERIFY_STATE_MIN_BYTES = 5 * 1024 * 1024
_TRANSIENT_NETWORK_ERRORS = (
    QNetworkReply.NetworkError.TimeoutError,
    QNetworkReply.NetworkError.RemoteHostClosedError,
    QNetworkReply.NetworkError.TemporaryNetworkFailureError,
    QNetworkReply.NetworkError.NetworkSessionFailedError,
)


def _is_transient_failure(err: QNetworkReply.NetworkError, status: object) -> bool:
    if isinstance(status, int) and status >= 500:
        return True
    return err in _TRANSIENT_NETWORK_ERRORS


def is_allowed_url(url_str: str, extra_hosts: tuple[str, ...] = ()) -> bool:
    parsed = urlparse(url_str)
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    allowed_extra = {entry.lower() for entry in extra_hosts}
    if host in allowed_extra:
        return parsed.scheme in ("https", "http")
    if parsed.scheme != "https":
        return False
    if host in _DEFAULT_ALLOWED_EXACT:
        return True
    return any(host.endswith(suffix) for suffix in _DEFAULT_ALLOWED_SUFFIXES)


def _hf_file_url(entry: RegistryEntry, rel_path: str, base_url: str) -> str:
    root = base_url.rstrip("/")
    return f"{root}/{entry.source.repo}/resolve/{entry.source.revision}/{rel_path}"


class ModelTransfer(QObject):
    progress = Signal(str, object, object, float, object)
    state_changed = Signal(str, str, str)
    finished = Signal(str, bool, str)

    def __init__(
        self,
        entry: RegistryEntry,
        dest_dir: Path,
        nam: QNetworkAccessManager,
        *,
        base_url: str = "https://huggingface.co",
        extra_hosts: tuple[str, ...] = (),
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.entry = entry
        self.dest_dir = dest_dir
        self._nam = nam
        self._base_url = base_url
        self._extra_hosts = extra_hosts
        self._file_idx = 0
        self._completed_bytes = 0
        self._current_file_offset = 0
        self._reply: QNetworkReply | None = None
        self._fp: BinaryIO | None = None
        self._verifier = SlicedHashVerifier(self)
        self._verifier.finished.connect(self._on_verified)
        self._cancelled = False
        self._failed = False
        self._started_at = 0.0
        self._redirects = 0
        self._transient_retries = 0
        self._max_emitted_done = 0
        self._last_progress_emit_at = 0.0
        self._emitted_verifying = False
        self._cur_part: Path | None = None
        self._cur_meta: Path | None = None
        self._cur_final: Path | None = None

    def start(self) -> None:
        self._cancelled = False
        self._failed = False
        self._started_at = time.monotonic()
        self._file_idx = 0
        self._completed_bytes = 0
        self._current_file_offset = 0
        self._max_emitted_done = 0
        self._last_progress_emit_at = 0.0
        self._emitted_verifying = False
        try:
            self.dest_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self._fail(f"Cannot create folder: {exc}")
            return
        self.state_changed.emit(self.entry.id, "downloading", "")
        self._next_file()

    def cancel(self) -> None:
        self._cancelled = True
        self._verifier.cancel()
        reply = self._reply
        self._reply = None
        if reply is not None:
            reply.abort()
            reply.deleteLater()
        self._close_fp()
        self._cleanup_current_part()
        self.state_changed.emit(self.entry.id, "not_installed", "")

    def _close_fp(self, *, should_sync: bool = False) -> None:
        fp = self._fp
        if fp is None:
            return
        self._fp = None
        if should_sync:
            try:
                fp.flush()
                os.fsync(fp.fileno())
            except (OSError, ValueError):
                pass
        fp.close()

    def _cleanup_current_part(self) -> None:
        for p in (self._cur_part, self._cur_meta):
            if p is not None and p.exists():
                p.unlink(missing_ok=True)

    def _fail(self, message: str, *, keep_part: bool = False) -> None:
        if self._failed or self._cancelled:
            return
        self._failed = True
        reply = self._reply
        self._reply = None
        if reply is not None:
            reply.abort()
            reply.deleteLater()
        self._close_fp()
        if not keep_part:
            self._cleanup_current_part()
        self.state_changed.emit(self.entry.id, "failed", message)
        self.finished.emit(self.entry.id, False, message)

    def _next_file(self) -> None:
        if self._cancelled or self._failed:
            return
        while self._file_idx < len(self.entry.files):
            mf = self.entry.files[self._file_idx]
            final = self.dest_dir / mf.path
            if is_valid_model_file(final, mf):
                self._completed_bytes += final.stat().st_size
                self._file_idx += 1
                continue
            self._start_file(mf)
            return
        self.state_changed.emit(self.entry.id, "installed", "")
        self.finished.emit(self.entry.id, True, "")

    def _start_file(self, mf: RegistryFile) -> None:
        final = self.dest_dir / mf.path
        part = Path(f"{final}.part")
        meta = Path(f"{part}.meta.json")
        try:
            final.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self._fail(f"Permission error: {exc}")
            return
        self._cur_final = final
        self._cur_part = part
        self._cur_meta = meta
        self._transient_retries = 0
        self._begin_file_attempt(mf, part, meta)

    def _retry_current_file(self) -> None:
        if self._cancelled or self._failed or self._file_idx >= len(self.entry.files):
            return
        if self._cur_part is None or self._cur_meta is None:
            return
        self._begin_file_attempt(
            self.entry.files[self._file_idx], self._cur_part, self._cur_meta
        )

    def _begin_file_attempt(self, mf: RegistryFile, part: Path, meta: Path) -> None:
        url = _hf_file_url(self.entry, mf.path, self._base_url)
        offset = self._resume_offset(part, meta, url, mf.size)
        self._current_file_offset = offset
        self._redirects = 0
        if mf.size > 0 and offset == mf.size:
            self._emit_progress()
            self._emit_verifying_if_large(mf)
            self._verifier.start(part, mf.size, mf.sha256)
            return
        self._send_request(url, offset)

    def _emit_verifying_if_large(self, mf: RegistryFile) -> None:
        if mf.size >= VERIFY_STATE_MIN_BYTES:
            self._emitted_verifying = True
            self.state_changed.emit(self.entry.id, "verifying", "")

    def _resume_offset(
        self, part: Path, meta: Path, url: str, expected_size: int
    ) -> int:
        if not part.is_file() or not meta.is_file():
            return 0
        try:
            info = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return 0
        if info.get("url") != url or info.get("size") != expected_size:
            return 0
        size = part.stat().st_size
        if size <= 0:
            return 0
        if expected_size > 0 and size > expected_size:
            return 0
        return size

    def _send_request(self, url_str: str, offset: int) -> None:
        if not is_allowed_url(url_str, self._extra_hosts):
            self._fail(f"Blocked untrusted download host: {urlparse(url_str).hostname}")
            return
        req = QNetworkRequest(QUrl(url_str))
        req.setTransferTimeout(TRANSFER_TIMEOUT_MS)
        req.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        if offset > 0:
            req.setRawHeader(b"Range", f"bytes={offset}-".encode("ascii"))
        reply = self._nam.get(req)
        self._reply = reply
        reply.readyRead.connect(self._on_ready_read)
        reply.finished.connect(self._on_reply_finished)

    def _ensure_open_file(self, reply: QNetworkReply) -> bool:
        if self._fp is not None:
            return True
        assert self._cur_part is not None and self._cur_meta is not None
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        if status in (301, 302, 303, 307, 308):
            return False
        if status == 206 and self._current_file_offset > 0:
            mode = "ab"
        else:
            mode = "wb"
            self._current_file_offset = 0
        mf = self.entry.files[self._file_idx]
        url = _hf_file_url(self.entry, mf.path, self._base_url)
        try:
            self._cur_meta.write_text(
                json.dumps({"url": url, "size": mf.size}), encoding="utf-8"
            )
            self._fp = self._cur_part.open(mode)
        except OSError as exc:
            self._fail(f"File write error: {exc}")
            return False
        return True

    def _on_ready_read(self) -> None:
        if self._cancelled or self._failed or self._reply is None:
            return
        if not self._ensure_open_file(self._reply):
            return
        data = bytes(self._reply.readAll().data())
        if not data or self._fp is None:
            return
        try:
            self._fp.write(data)
        except OSError as exc:
            self._fail(f"Disk write failed: {exc}")
            return
        self._current_file_offset += len(data)
        self._emit_progress(should_throttle=True)

    def _emit_progress(self, *, should_throttle: bool = False) -> None:
        now = time.monotonic()
        if (
            should_throttle
            and (now - self._last_progress_emit_at) < PROGRESS_THROTTLE_SECONDS
        ):
            return
        raw_done = self._completed_bytes + self._current_file_offset
        done = max(self._max_emitted_done, raw_done)
        self._max_emitted_done = done
        self._last_progress_emit_at = now
        total = max(self.entry.total_bytes, done)
        elapsed = max(0.001, now - self._started_at)
        speed = done / elapsed
        eta = int((total - done) / speed) if speed > 1.0 and total > done else 0
        self.progress.emit(self.entry.id, done, total, speed, eta)

    def _on_reply_finished(self) -> None:
        reply = self._reply
        self._reply = None
        if reply is None:
            return
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        redirect = reply.attribute(QNetworkRequest.Attribute.RedirectionTargetAttribute)
        err = reply.error()
        err_str = reply.errorString()
        if not self._cancelled and status in (301, 302, 303, 307, 308) and redirect:
            target = reply.url().resolved(redirect).toString()
            reply.deleteLater()
            self._redirects += 1
            if self._redirects > 8:
                self._fail("Too many redirects")
                return
            self._send_request(target, self._current_file_offset)
            return
        if self._cancelled or self._failed:
            reply.deleteLater()
            return
        if err == QNetworkReply.NetworkError.NoError:
            if not self._ensure_open_file(reply):
                reply.deleteLater()
                return
            leftover = bytes(reply.readAll().data())
            if leftover and self._fp is not None:
                try:
                    self._fp.write(leftover)
                    self._current_file_offset += len(leftover)
                except OSError as exc:
                    reply.deleteLater()
                    self._fail(f"Disk write failed: {exc}")
                    return
        self._close_fp(should_sync=(err == QNetworkReply.NetworkError.NoError))
        reply.deleteLater()
        if self._cancelled or self._failed:
            return
        if err != QNetworkReply.NetworkError.NoError or (
            isinstance(status, int) and status >= 400
        ):
            if (
                _is_transient_failure(err, status)
                and self._transient_retries < MAX_TRANSIENT_RETRIES
            ):
                self._transient_retries += 1
                delay_ms = TRANSIENT_RETRY_DELAY_MS * self._transient_retries
                QTimer.singleShot(delay_ms, self._retry_current_file)
                return
            msg = f"HTTP {status}: {err_str}" if isinstance(status, int) else err_str
            is_http_client_error = isinstance(status, int) and 400 <= status < 500
            is_resumable = (
                err != QNetworkReply.NetworkError.NoError and not is_http_client_error
            ) or (isinstance(status, int) and status >= 500)
            self._fail(msg, keep_part=is_resumable)
            return
        mf = self.entry.files[self._file_idx]
        assert self._cur_part is not None
        self._emit_verifying_if_large(mf)
        self._verifier.start(self._cur_part, mf.size, mf.sha256)

    def _on_verified(self, ok: bool, message: str) -> None:
        if self._cancelled or self._failed:
            return
        if not ok:
            self._fail(message)
            return
        assert self._cur_part is not None and self._cur_final is not None
        assert self._cur_meta is not None
        try:
            self._cur_part.replace(self._cur_final)
            self._cur_meta.unlink(missing_ok=True)
        except OSError as exc:
            self._fail(f"Cannot finalize file: {exc}")
            return
        was_verifying = self._emitted_verifying
        self._emitted_verifying = False
        self._completed_bytes += self._cur_final.stat().st_size
        self._current_file_offset = 0
        self._file_idx += 1
        self._emit_progress()
        if was_verifying and self._file_idx < len(self.entry.files):
            self.state_changed.emit(self.entry.id, "downloading", "")
        self._next_file()


StorageFactory = Callable[[Path], object]
