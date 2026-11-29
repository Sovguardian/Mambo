"""Local server page: start/stop, settings, how friends can connect, log."""

import socket
import threading

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QSpinBox, QCheckBox,
    QPushButton, QLabel, QTextEdit, QGroupBox, QFileDialog, QApplication,
)
from PyQt6.QtCore import pyqtSignal

from mambo.ui.theme import DIALOG_QSS

HELP = (
    "<b>Друзья в одной сети / через VPN</b> (Radmin, ZeroTier, Tailscale): отправь им адрес из VPN "
    "и порт — внешний IP и проброс не нужны.<br><br>"
    "<b>Через интернет:</b> на роутере пробрось порт <b>{port}</b> (TCP <u>и</u> UDP) на этот ПК, "
    "в брандмауэре Windows разреши для mumble-server. Друзья подключаются на внешний IP.<br><br>"
    "Подключиться к серверу можно и обычным Mumble."
)


def local_ips() -> list[str]:
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(i for i in ips if not i.startswith("127."))


class ServerDialog(QDialog):
    connect_requested = pyqtSignal(str)  # "me" | "admin"
    _ip_ready = pyqtSignal(str)

    def __init__(self, server, config, parent=None):
        super().__init__(parent)
        self.server, self.config = server, config
        self.setWindowTitle("Локальный сервер")
        self.resize(640, 820)
        self.setStyleSheet(DIALOG_QSS)
        self._build()
        self.server.log.connect(self._log)
        self.server.state_changed.connect(self._refresh)
        self._ip_ready.connect(self._set_external)
        self._refresh()

    def done(self, r):
        for sig, slot in ((self.server.log, self._log), (self.server.state_changed, self._refresh)):
            try:
                sig.disconnect(slot)
            except TypeError:
                pass
        super().done(r)

    def _build(self):
        root = QVBoxLayout(self)
        c = self.config.get

        top = QHBoxLayout()
        self.status = QLabel()
        self.toggle = QPushButton()
        self.toggle.setObjectName("Primary")
        self.toggle.clicked.connect(self._toggle)
        top.addWidget(self.status, 1)
        top.addWidget(self.toggle)
        root.addLayout(top)

        box = QGroupBox("Настройки")
        form = QFormLayout(box)
        self.name = QLineEdit(c("server.name", "Mambo"))
        self.port = QSpinBox(); self.port.setRange(1, 65535); self.port.setValue(int(c("server.port", 64738)))
        self.password = QLineEdit(c("server.password", "") or "")
        self.password.setPlaceholderText("пусто = без пароля")
        self.welcome = QLineEdit(c("server.welcome", "Welcome to Mambo!"))
        self.max_users = QSpinBox(); self.max_users.setRange(1, 500); self.max_users.setValue(int(c("server.max_users", 20)))
        self.autostart = QCheckBox("Запускать вместе с Mambo")
        self.autostart.setChecked(bool(c("server.autostart", False)))
        self.binary = QLineEdit(c("server.binary") or (str(self.server.binary() or "")))
        self.binary.setPlaceholderText("путь к mumble-server.exe / murmur.exe")
        pick = QPushButton("…"); pick.setFixedWidth(40); pick.setStyleSheet("padding: 6px 0;"); pick.clicked.connect(self._pick)
        brow = QHBoxLayout(); brow.addWidget(self.binary); brow.addWidget(pick)
        for label, w in (("Название:", self.name), ("Порт:", self.port), ("Пароль:", self.password),
                         ("Приветствие:", self.welcome), ("Макс. человек:", self.max_users)):
            form.addRow(label, w)
        form.addRow("Сервер (exe):", brow)
        form.addRow(self.autostart)
        save = QPushButton("Сохранить (применится при следующем запуске)")
        save.setMinimumHeight(38)
        save.clicked.connect(self._save)
        form.addRow(save)
        root.addWidget(box)

        inv = QGroupBox("Как подключиться")
        iv = QVBoxLayout(inv)
        self.info = QLabel(); self.info.setWordWrap(True)
        self.info.setTextInteractionFlags(self.info.textInteractionFlags().TextSelectableByMouse)
        iv.addWidget(self.info)
        row = QHBoxLayout()
        self.ext_btn = QPushButton("Узнать внешний IP"); self.ext_btn.clicked.connect(self._fetch_ip)
        copy = QPushButton("Копировать ссылку"); copy.clicked.connect(self._copy_link)
        row.addWidget(self.ext_btn); row.addWidget(copy); row.addStretch()
        iv.addLayout(row)
        help_lbl = QLabel(HELP.format(port=self.port.value())); help_lbl.setWordWrap(True)
        help_lbl.setStyleSheet("color:#a8a8a8; font-size:12px;")
        iv.addWidget(help_lbl)
        root.addWidget(inv)

        row = QHBoxLayout()
        b1 = QPushButton("Подключиться"); b1.setObjectName("Primary"); b1.clicked.connect(lambda: self._connect("me"))
        b2 = QPushButton("Войти как SuperUser (админ)"); b2.clicked.connect(lambda: self._connect("admin"))
        row.addWidget(b1); row.addWidget(b2)
        root.addLayout(row)
        self.su = QLabel(); self.su.setStyleSheet("color:#6b6b6b; font-size:11px;")
        self.su.setTextInteractionFlags(self.su.textInteractionFlags().TextSelectableByMouse)
        root.addWidget(self.su)

        self.logview = QTextEdit(); self.logview.setReadOnly(True)
        self.logview.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        root.addWidget(self.logview, 1)
        self._external = None
        self._update_info()

    # --- helpers ---
    def _pick(self):
        path, _ = QFileDialog.getOpenFileName(self, "mumble-server / murmur", "", "Executable (*.exe);;All (*.*)")
        if path:
            self.binary.setText(path)

    def _save(self):
        s = self.config.set
        s("server.name", self.name.text()); s("server.port", self.port.value())
        s("server.password", self.password.text()); s("server.welcome", self.welcome.text())
        s("server.max_users", self.max_users.value()); s("server.autostart", self.autostart.isChecked())
        s("server.binary", self.binary.text().strip() or None)
        self._update_info()
        self._log("Настройки сохранены" + (" — перезапусти сервер" if self.server.running else ""))

    def _toggle(self):
        self._save()
        if self.server.running:
            self.server.stop()
        else:
            self.server.start()
        self._refresh()

    def _connect(self, who):
        self._save()
        if not self.server.running and not self.server.start():
            return
        self.connect_requested.emit(who)
        self.accept()

    def _refresh(self, *_):
        on = self.server.running
        self.status.setText(f"<span style='font-size:16px; font-weight:600; color:{'#3dd68c' if on else '#a8a8a8'}'>"
                            f"{'● Работает' if on else '○ Остановлен'}</span>  <span style='color:#6b6b6b'>порт {self.port.value()}</span>")
        self.toggle.setText("Остановить" if on else "Запустить")
        self.su.setText(f"Админ: логин SuperUser, пароль {self.server.superuser_password}. "
                        "SuperUser не может говорить (так устроен murmur) — для созвона заходи обычным именем.")
        self.su.setWordWrap(True)

    def _log(self, text):
        self.logview.append(text)

    def _link(self):
        host = self._external or (local_ips() or ["127.0.0.1"])[0]
        return f"mumble://{host}:{self.port.value()}/"

    def _update_info(self):
        lan = ", ".join(local_ips()) or "—"
        pw = self.password.text() or "нет"
        self.info.setText(
            f"Порт: <b>{self.port.value()}</b> · Пароль: <b>{pw}</b><br>"
            f"Локальный адрес (LAN / VPN): <b>{lan}</b><br>"
            f"Внешний IP: <b>{self._external or 'не определён'}</b><br>"
            f"Ссылка: <b>{self._link()}</b>")

    def _fetch_ip(self):
        self.ext_btn.setEnabled(False)

        def run():
            try:
                import requests
                ip = requests.get("https://api.ipify.org", timeout=6).text.strip()
            except Exception:
                ip = ""
            self._ip_ready.emit(ip)
        threading.Thread(target=run, daemon=True).start()

    def _set_external(self, ip):
        self.ext_btn.setEnabled(True)
        self._external = ip or None
        if not ip:
            self._log("Не удалось определить внешний IP")
        self._update_info()

    def _copy_link(self):
        QApplication.clipboard().setText(self._link())
