"""Central chat area."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTextEdit, QLineEdit, QPushButton
)
import html
from datetime import datetime

from PyQt6.QtCore import Qt, pyqtSignal


class ChatPanel(QWidget):
    message_sent = pyqtSignal(str, object)  # text, private-target session or None

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ChatPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._target = None
        self._target_name = ""
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = QLabel("#  Чат")
        self.header.setObjectName("ChatHeader")
        layout.addWidget(self.header)

        self.view = QTextEdit()
        self.view.setObjectName("ChatView")
        self.view.setReadOnly(True)
        self.view.setPlaceholderText("Сообщения появятся здесь...")
        layout.addWidget(self.view, stretch=1)

        self.target_bar = QPushButton()
        self.target_bar.setObjectName("TargetBar")
        self.target_bar.setToolTip("Нажми, чтобы вернуться в общий чат")
        self.target_bar.clicked.connect(lambda: self.set_target(None))
        self.target_bar.hide()
        layout.addWidget(self.target_bar)

        input_row = QHBoxLayout()
        input_row.setContentsMargins(12, 8, 12, 12)
        input_row.setSpacing(8)

        self.input = QLineEdit()
        self.input.setObjectName("MessageInput")
        self.input.setPlaceholderText("Написать сообщение...")
        self.input.returnPressed.connect(self._send)
        input_row.addWidget(self.input, stretch=1)

        send_btn = QPushButton("➤")
        send_btn.setObjectName("SendButton")
        send_btn.setFixedSize(40, 40)
        send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        send_btn.clicked.connect(self._send)
        input_row.addWidget(send_btn)

        layout.addLayout(input_row)

    def _send(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self.append_own(text)
        self.message_sent.emit(text, self._target)

    def set_target(self, session, name: str = ""):
        """Private-message mode: messages go to one user until cleared."""
        self._target = session
        self._target_name = name
        self.target_bar.setVisible(session is not None)
        self.target_bar.setText(f"Личное сообщение → {name}   ✕")
        if session is not None:
            self.input.setFocus()

    def set_channel(self, name: str):
        self.header.setText(f"#  {name}")

    def clear_log(self):
        self.view.clear()

    @staticmethod
    def _ts() -> str:
        return f'<span style="color:#555;">{datetime.now():%H:%M}</span> '

    def append_system(self, text: str):
        self.view.append(f'{self._ts()}<span style="color:#777;">{text}</span>')

    def append_own(self, text: str):
        who = f"Вы → {html.escape(self._target_name)}" if self._target is not None else "Вы"
        self.view.append(f'{self._ts()}<b style="color:#ff4655;">{who}:</b> {html.escape(text)}')

    def append_message(self, user: str, text: str, private: bool = False, color: str = "#f0f0f0"):
        tag = " (личное)" if private else ""
        self.view.append(f'{self._ts()}<b style="color:{"#faa61a" if private else color};">{user}{tag}:</b> {text}')
