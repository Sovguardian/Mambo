"""Connect dialog — host, port, username, password, optional certificate."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QSpinBox, QPushButton, QLabel, QFileDialog,
    QCheckBox, QGroupBox
)
from PyQt6.QtCore import Qt
from urllib.parse import urlparse, unquote


class ConnectDialog(QDialog):
    def __init__(self, parent=None, defaults: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle("Подключение к серверу")
        self.setMinimumWidth(420)
        self.setModal(True)

        defaults = defaults or {}
        self._build(defaults)

    def _build(self, defaults: dict):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.host = QLineEdit(defaults.get("host", "127.0.0.1"))
        self.host.setPlaceholderText("example.com или IP")
        form.addRow("Сервер:", self.host)

        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(int(defaults.get("port", 64738)))
        form.addRow("Порт:", self.port)

        self.username = QLineEdit(defaults.get("username", "MamboUser"))
        self.username.setPlaceholderText("Ник")
        form.addRow("Имя:", self.username)

        self.password = QLineEdit(defaults.get("password", ""))
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Пароль (если нужен)")
        form.addRow("Пароль:", self.password)

        self.remember = QCheckBox("Запомнить имя и пароль (подключаться в один клик)")
        self.remember.setChecked(bool(defaults.get("remember", False)))
        form.addRow(self.remember)

        layout.addLayout(form)

        # Certificate group
        cert_group = QGroupBox("Сертификат (опционально)")
        cert_layout = QVBoxLayout(cert_group)

        self.use_cert = QCheckBox("Использовать клиентский сертификат")
        cert_layout.addWidget(self.use_cert)

        cert_row = QHBoxLayout()
        self.cert_path = QLineEdit()
        self.cert_path.setPlaceholderText("Путь к .pem / .p12")
        self.cert_path.setEnabled(False)
        cert_btn = QPushButton("...")
        cert_btn.setFixedWidth(36)
        cert_btn.setEnabled(False)
        cert_btn.clicked.connect(self._pick_cert)
        cert_row.addWidget(self.cert_path)
        cert_row.addWidget(cert_btn)
        cert_layout.addLayout(cert_row)

        self.key_path = QLineEdit()
        self.key_path.setPlaceholderText("Ключ (.key) — если отдельно")
        self.key_path.setEnabled(False)
        cert_layout.addWidget(self.key_path)

        self.use_cert.toggled.connect(self.cert_path.setEnabled)
        self.use_cert.toggled.connect(self.key_path.setEnabled)
        self.use_cert.toggled.connect(cert_btn.setEnabled)

        layout.addWidget(cert_group)

        # Buttons
        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)

        connect = QPushButton("Подключиться")
        connect.setDefault(True)
        connect.setStyleSheet("""
            QPushButton {
                background-color: #ff4655;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #ff5c6a; }
        """)
        connect.clicked.connect(self.accept)
        buttons.addWidget(connect)

        layout.addLayout(buttons)

        # Dark-ish styling for dialog
        self.setStyleSheet("""
            QDialog { background-color: #1a1a1a; color: #f0f0f0; }
            QLineEdit, QSpinBox {
                background-color: #252525;
                border: 1px solid #3a3a3a;
                border-radius: 6px;
                padding: 6px 10px;
                color: #f0f0f0;
            }
            QLineEdit:focus, QSpinBox:focus { border-color: #ff4655; }
            QGroupBox {
                border: 1px solid #2e2e2e;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 12px;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
            QPushButton {
                background-color: #333;
                border: 1px solid #3a3a3a;
                border-radius: 6px;
                padding: 6px 14px;
                color: #f0f0f0;
            }
            QPushButton:hover { background-color: #3a3a3a; }
            QCheckBox { spacing: 8px; }
        """)

    def _pick_cert(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Выбрать сертификат",
            "", "Certificates (*.pem *.crt *.p12 *.pfx);;All (*.*)"
        )
        if path:
            self.cert_path.setText(path)

    def get_data(self) -> dict:
        data = {
            "host": self.host.text().strip(),
            "port": self.port.value(),
            "username": self.username.text().strip() or "MamboUser",
            "password": self.password.text(),
            "remember": self.remember.isChecked(),
            "certfile": None,
            "keyfile": None,
        }
        if data["host"].lower().startswith("mumble://"):  # pasted invite link
            u = urlparse(data["host"])
            data["host"] = u.hostname or ""
            data["port"] = u.port or data["port"]
            if u.username:
                data["username"] = unquote(u.username)
            if u.password:
                data["password"] = unquote(u.password)
        if self.use_cert.isChecked() and self.cert_path.text().strip():
            data["certfile"] = self.cert_path.text().strip()
            key = self.key_path.text().strip()
            if key:
                data["keyfile"] = key
        return data
