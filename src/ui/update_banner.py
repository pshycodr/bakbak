from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.theme import get_theme, svg_icon


class UpdateBanner(QFrame):
    dismissed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("UpdateBanner")
        self._version = ""
        self._release_url = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(6)

        self._message = QLabel("")
        self._message.setObjectName("UpdateBannerText")
        self._message.setWordWrap(True)
        header.addWidget(self._message, 1, Qt.AlignmentFlag.AlignTop)

        self._close_btn = QPushButton()
        self._close_btn.setObjectName("UpdateBannerClose")
        self._close_btn.setFixedSize(22, 22)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._close_btn.setAccessibleName("Dismiss update notice")
        self._close_btn.setToolTip("Dismiss")
        self._close_btn.clicked.connect(self._dismiss)
        header.addWidget(self._close_btn, 0, Qt.AlignmentFlag.AlignTop)

        root.addLayout(header)

        self._link_btn = QPushButton("See what's new")
        self._link_btn.setObjectName("UpdateBannerLink")
        self._link_btn.setMinimumHeight(34)
        self._link_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._link_btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._link_btn.clicked.connect(self._open_release)
        root.addWidget(self._link_btn)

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
        bg = theme["surface2"]
        border = theme["line"]
        text = theme["text"]
        muted = theme["muted"]
        accent_fill = theme["accent_fill"]
        on_accent = theme["on_accent"]
        self.setStyleSheet(
            f"#UpdateBanner {{ background: {bg}; border: 1px solid {border}; border-radius: 10px; }}"
            f"#UpdateBannerText {{ color: {text}; font-size: 13px; font-weight: 700; background: transparent; border: none; }}"
            f"#UpdateBannerLink {{ color: {on_accent}; background: {accent_fill}; border: none; "
            f"border-radius: 8px; font-size: 13px; font-weight: 600; padding: 6px 12px; }}"
            f"#UpdateBannerLink:hover {{ border: 1px solid {text}; }}"
            f"#UpdateBannerClose {{ background: transparent; border: none; border-radius: 6px; }}"
            f"#UpdateBannerClose:hover {{ background: {border}; }}"
        )
        self._close_btn.setIcon(svg_icon("close", muted, 13))
