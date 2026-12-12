from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget


class ToastBanner(QFrame):
    action_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(8)

        self._label = QLabel("")
        self._label.setWordWrap(True)
        row.addWidget(self._label, 1)

        self._action_btn = QPushButton("")
        self._action_btn.clicked.connect(self.action_clicked.emit)
        self._action_btn.hide()
        row.addWidget(self._action_btn)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self.hide()

    def show_message(
        self,
        message: str,
        *,
        action_label: str = "",
        timeout_ms: int = 4000,
    ) -> None:
        self._label.setText(message)
        if action_label:
            self._action_btn.setText(action_label)
            self._action_btn.show()
        else:
            self._action_btn.hide()
        self.show()
        if timeout_ms > 0:
            self._timer.start(timeout_ms)
        else:
            self._timer.stop()
