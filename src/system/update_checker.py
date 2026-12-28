import json
import re
from datetime import date

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from constants.settings import settings
from constants.version import get_version

LATEST_RELEASE_API_URL = "https://api.github.com/repos/pshycodr/bakbak/releases/latest"
ALLOWED_RELEASE_PREFIX = "https://github.com/pshycodr/bakbak/releases/"
UPDATE_TIMEOUT_MS = 10_000
_SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def parse_semver(raw: str) -> tuple[int, int, int] | None:
    match = _SEMVER_RE.match(raw.strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def is_newer_version(current: str, latest: str) -> bool:
    cur = parse_semver(current)
    new = parse_semver(latest)
    if cur is None or new is None:
        return False
    return new > cur


def should_check_today(last_checked_date: str, today: date | None = None) -> bool:
    target = (today or date.today()).isoformat()
    return last_checked_date.strip() != target


def is_allowed_release_url(url: str) -> bool:
    return url.startswith(ALLOWED_RELEASE_PREFIX)


class UpdateChecker(QObject):
    update_available = Signal(str, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._nam = QNetworkAccessManager(self)
        self._reply: QNetworkReply | None = None
        self._current_version = ""
        self._allow_any_url = False

    def check_if_due(
        self,
        *,
        current_version: str | None = None,
        api_url: str | None = None,
        today: date | None = None,
        allow_any_url: bool = False,
    ) -> bool:
        if self._reply is not None:
            return False
        target_day = today or date.today()
        if not should_check_today(settings.last_update_check_date, target_day):
            return False
        self._current_version = current_version or get_version()
        self._allow_any_url = allow_any_url
        url = api_url or LATEST_RELEASE_API_URL
        request = QNetworkRequest(QUrl(url))
        request.setTransferTimeout(UPDATE_TIMEOUT_MS)
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setRawHeader(
            b"User-Agent", f"bakbak/{self._current_version}".encode("ascii", "ignore")
        )
        reply = self._nam.get(request)
        self._reply = reply
        reply.finished.connect(lambda: self._on_reply_finished(reply, target_day))
        return True

    def _on_reply_finished(self, reply: QNetworkReply, checked_day: date) -> None:
        self._reply = None
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        err = reply.error()
        raw_bytes = bytes(reply.readAll().data())
        reply.deleteLater()
        if err != QNetworkReply.NetworkError.NoError or status != 200:
            return
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return
        if not isinstance(payload, dict):
            return
        tag = payload.get("tag_name")
        html_url = payload.get("html_url")
        if not isinstance(tag, str) or not isinstance(html_url, str):
            return
        parsed = parse_semver(tag)
        if parsed is None:
            return
        if not self._allow_any_url and not is_allowed_release_url(html_url):
            return
        settings.record_update_check_date(checked_day.isoformat())
        if is_newer_version(self._current_version, tag):
            version_text = f"{parsed[0]}.{parsed[1]}.{parsed[2]}"
            self.update_available.emit(version_text, html_url)
