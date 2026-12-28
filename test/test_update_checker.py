import json
import threading
import unittest
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import ClassVar
from unittest.mock import patch

from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtWidgets import QApplication

from system import update_checker
from system.update_checker import (
    UpdateChecker,
    is_allowed_release_url,
    is_newer_version,
    parse_semver,
    should_check_today,
)
from ui.update_banner import UpdateBanner


class _ReleaseHandler(BaseHTTPRequestHandler):
    status_code: ClassVar[int] = 200
    body: ClassVar[bytes] = b"{}"

    def log_message(self, format: str, *args: object) -> None:
        del format, args

    def do_GET(self) -> None:
        self.send_response(self.status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()
        self.wfile.write(self.body)


class UpdateVersionHelperTests(unittest.TestCase):
    def test_parse_and_compare_semver(self) -> None:
        self.assertEqual(parse_semver("v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_semver("1.1.0"), (1, 1, 0))
        self.assertIsNone(parse_semver("1.2.0-beta.1"))
        self.assertIsNone(parse_semver("invalid"))
        self.assertTrue(is_newer_version("1.1.0", "v1.2.0"))
        self.assertFalse(is_newer_version("1.1.0", "v1.1.0"))
        self.assertFalse(is_newer_version("1.2.0", "v1.1.9"))

    def test_should_check_today_resets_next_calendar_day(self) -> None:
        self.assertTrue(should_check_today("", date(2026, 12, 26)))
        self.assertFalse(should_check_today("2026-12-26", date(2026, 12, 26)))
        self.assertTrue(should_check_today("2026-12-26", date(2026, 12, 27)))

    def test_allowed_release_url(self) -> None:
        self.assertTrue(
            is_allowed_release_url(
                "https://github.com/pshycodr/bakbak/releases/tag/v1.2.0"
            )
        )
        self.assertFalse(is_allowed_release_url("https://example.com/evil"))


class UpdateCheckerAndBannerTests(unittest.TestCase):
    server: ClassVar[ThreadingHTTPServer]
    thread: ClassVar[threading.Thread]
    base_url: ClassVar[str]

    @classmethod
    def setUpClass(cls) -> None:
        QApplication.instance() or QApplication([])
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _ReleaseHandler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}/latest"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _wait_reply(self, checker: UpdateChecker, timeout_ms: int = 2000) -> None:
        loop = QEventLoop()
        checker.update_available.connect(loop.quit)
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(loop.quit)
        timer.start(timeout_ms)
        loop.exec()

    def test_emits_when_newer_release_found(self) -> None:
        _ReleaseHandler.status_code = 200
        url = "https://github.com/pshycodr/bakbak/releases/tag/v1.2.0"
        _ReleaseHandler.body = json.dumps(
            {"tag_name": "v1.2.0", "html_url": url}
        ).encode()
        checker = UpdateChecker()
        found: list[tuple[str, str]] = []
        checker.update_available.connect(lambda v, u: found.append((v, u)))
        recorded: list[str] = []
        with (
            patch.object(
                update_checker.settings, "record_update_check_date", recorded.append
            ),
            patch.object(
                type(update_checker.settings),
                "last_update_check_date",
                new="",
            ),
        ):
            started = checker.check_if_due(
                current_version="1.1.0",
                api_url=self.base_url,
                today=date(2026, 12, 26),
            )
            self.assertTrue(started)
            self._wait_reply(checker)
        self.assertEqual(found, [("1.2.0", url)])
        self.assertEqual(recorded, ["2026-12-26"])
        checker.deleteLater()
        QApplication.processEvents()

    def test_fails_silently_on_http_error(self) -> None:
        _ReleaseHandler.status_code = 500
        _ReleaseHandler.body = b"error"
        checker = UpdateChecker()
        found: list[tuple[str, str]] = []
        checker.update_available.connect(lambda v, u: found.append((v, u)))
        recorded: list[str] = []
        with (
            patch.object(
                update_checker.settings, "record_update_check_date", recorded.append
            ),
            patch.object(
                type(update_checker.settings),
                "last_update_check_date",
                new="",
            ),
        ):
            checker.check_if_due(
                current_version="1.1.0",
                api_url=self.base_url,
                today=date(2026, 12, 26),
            )
            self._wait_reply(checker, timeout_ms=250)
        self.assertEqual(found, [])
        self.assertEqual(recorded, [])
        checker.deleteLater()
        QApplication.processEvents()

    def test_banner_show_open_and_dismiss(self) -> None:
        banner = UpdateBanner()
        url = "https://github.com/pshycodr/bakbak/releases/tag/v1.2.0"
        self.assertTrue(banner.isHidden())
        banner.show_update("1.2.0", url)
        self.assertFalse(banner.isHidden())
        self.assertIn("1.2.0", banner._message.text())
        with patch("ui.update_banner.QDesktopServices.openUrl") as open_url:
            banner._link_btn.click()
            open_url.assert_called_once_with(QUrl(url))
        dismissed: list[str] = []
        banner.dismissed.connect(dismissed.append)
        banner._close_btn.click()
        self.assertTrue(banner.isHidden())
        self.assertEqual(dismissed, ["1.2.0"])
        banner.deleteLater()
        QApplication.processEvents()
