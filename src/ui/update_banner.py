from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from ui.theme import get_theme, svg_icon

BANNER_HEIGHT = 36


class UpdateBanner(QFrame):
    dismissed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("UpdateBanner")
        self.setFixedHeight(BANNER_HEIGHT)
        self._version = ""
        self._release_url = ""

        row = QHBoxLayout(self)
        row.setContentsMargins(16, 0, 10, 0)
        row.setSpacing(6)

        self._dot = QLabel("\u25cf")
        self._dot.setObjectName("UpdateBannerDot")
        row.addWidget(self._dot)

        self._message = QLabel("")
        self._message.setObjectName("UpdateBannerText")
        row.addWidget(self._message)

        self._link_btn = QPushButton("See what's new")
        self._link_btn.setObjectName("UpdateBannerLink")
        self._link_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._link_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._link_btn.clicked.connect(self._open_release)
        row.addWidget(self._link_btn)

        row.addStretch(1)

        self._close_btn = QPushButton()
        self._close_btn.setObjectName("UpdateBannerClose")
        self._close_btn.setFixedSize(24, 24)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._close_btn.setAccessibleName("Dismiss update notice")
        self._close_btn.setToolTip("Dismiss")
        self._close_btn.clicked.connect(self._dismiss)
        row.addWidget(self._close_btn)

        self.set_theme(get_theme("dark"))
        self.hide()

    def show_update(self, version: str, release_url: str) -> None:
        self._version = version
        self._release_url = release_url
        self._message.setText(f"BakBak version {version} is available now.")
        self.show()

    def _open_release(self) -> None:
        if self._release_url:
            QDesktopServices.openUrl(QUrl(self._release_url))

    def _dismiss(self) -> None:
        self.hide()
        self.dismissed.emit(self._version)

    def set_theme(self, theme: dict[str, str]) -> None:
        bg = theme["surface"]
        border = theme["line"]
        text = theme["text"]
        accent = theme["accent"]
        muted = theme["muted"]
        self.setStyleSheet(
            f"#UpdateBanner {{ background: {bg}; border-bottom: 1px solid {border}; }}"
            f"#UpdateBannerDot {{ color: {accent}; font-size: 9px; }}"
            f"#UpdateBannerText {{ color: {text}; font-size: 12px; }}"
            f"#UpdateBannerLink {{ color: {accent}; background: transparent; border: none; "
            f"font-size: 12px; font-weight: 600; padding: 0; }}"
            f"#UpdateBannerLink:hover {{ text-decoration: underline; }}"
            f"#UpdateBannerClose {{ background: transparent; border: none; border-radius: 4px; }}"
            f"#UpdateBannerClose:hover {{ background: {border}; }}"
        )
        self._close_btn.setIcon(svg_icon("close", muted, 14))
