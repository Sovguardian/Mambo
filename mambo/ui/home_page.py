"""Home / start page: quick connect, local server, recent servers, hotkey cheat sheet."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QScrollArea, QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal

from mambo.ui.avatar import avatar


def card(title: str) -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("Card")
    v = QVBoxLayout(f)
    v.setContentsMargins(20, 18, 20, 18)
    v.setSpacing(12)
    t = QLabel(title)
    t.setObjectName("CardTitle")
    v.addWidget(t)
    return f, v


class HomePage(QScrollArea):
    quick_connect = pyqtSignal(str, str)   # address, username
    recent_connect = pyqtSignal(dict)
    local_toggle = pyqtSignal()
    local_settings = pyqtSignal()
    browser_requested = pyqtSignal()
    settings_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HomePage")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._link = ""
        self._build()

    def _build(self):
        page = QWidget()
        page.setObjectName("HomeBody")
        outer = QHBoxLayout(page)
        outer.setContentsMargins(32, 28, 32, 28)
        outer.addStretch(1)
        col = QVBoxLayout()
        col.setSpacing(18)
        wrap = QWidget()
        wrap.setObjectName("Transparent")
        wrap.setMaximumWidth(920)
        wrap.setMinimumWidth(560)
        wrap.setLayout(col)
        outer.addWidget(wrap, 100)
        outer.addStretch(1)
        self.setWidget(page)

        self.title = QLabel("Привет!")
        self.title.setObjectName("HomeTitle")
        sub = QLabel("Подключись к друзьям или подними свой сервер за минуту.")
        sub.setObjectName("MutedLabel")
        col.addWidget(self.title)
        col.addWidget(sub)

        # --- two cards ---
        row = QHBoxLayout()
        row.setSpacing(18)
        row.addWidget(self._quick_card(), 1)
        row.addWidget(self._local_card(), 1)
        col.addLayout(row)

        # --- recent ---
        col.addWidget(self._section("НЕДАВНИЕ СЕРВЕРЫ"))
        self.recent_box = QVBoxLayout()
        self.recent_box.setSpacing(8)
        col.addLayout(self.recent_box)

        # --- hotkeys ---
        col.addWidget(self._section("ГОРЯЧИЕ КЛАВИШИ"))
        keys, kv = card("Управление голосом")
        self.keys_grid = QGridLayout()
        self.keys_grid.setHorizontalSpacing(24)
        self.keys_grid.setVerticalSpacing(8)
        kv.addLayout(self.keys_grid)
        btns = QHBoxLayout()
        b1 = QPushButton("Настройки звука и клавиш")
        b1.setObjectName("SecondarySmall")
        b1.clicked.connect(self.settings_requested.emit)
        btns.addWidget(b1)
        btns.addStretch()
        kv.addLayout(btns)
        col.addWidget(keys)
        col.addStretch(1)

    @staticmethod
    def _section(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("SectionLabel")
        lbl.setIndent(0)
        lbl.setContentsMargins(0, 0, 0, 0)
        return lbl

    def _quick_card(self) -> QFrame:
        f, v = card("Быстрое подключение")
        self.address = QLineEdit()
        self.address.setPlaceholderText("Адрес сервера или ссылка mumble://…")
        self.name = QLineEdit()
        self.name.setPlaceholderText("Твой ник")
        go = QPushButton("Подключиться")
        go.setObjectName("Primary")
        go.setCursor(Qt.CursorShape.PointingHandCursor)
        for w in (self.address, self.name):
            w.returnPressed.connect(self._go)
        go.clicked.connect(self._go)
        browse = QPushButton("Обзор публичных серверов")
        browse.setObjectName("Link")
        browse.setCursor(Qt.CursorShape.PointingHandCursor)
        browse.clicked.connect(self.browser_requested.emit)
        v.addWidget(self.address)
        v.addWidget(self.name)
        v.addWidget(go)
        v.addWidget(browse, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch(1)
        return f

    def _local_card(self) -> QFrame:
        f, v = card("Локальный сервер")
        self.local_status = QLabel("○ Остановлен")
        self.local_status.setObjectName("StatusLabel")
        self.link_label = QLabel("")
        self.link_label.setObjectName("MutedLabel")
        self.link_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.link_label.setWordWrap(True)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.toggle_btn = QPushButton("Запустить")
        self.toggle_btn.setObjectName("Primary")
        self.toggle_btn.clicked.connect(self.local_toggle.emit)
        self.copy_btn = QPushButton("Копировать ссылку")
        self.copy_btn.setObjectName("Secondary")
        self.copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self._link))
        row.addWidget(self.toggle_btn)
        row.addWidget(self.copy_btn)
        settings = QPushButton("Настройки и приглашение")
        settings.setObjectName("Link")
        settings.setCursor(Qt.CursorShape.PointingHandCursor)
        settings.clicked.connect(self.local_settings.emit)
        v.addWidget(self.local_status)
        v.addWidget(self.link_label)
        v.addLayout(row)
        v.addWidget(settings, 0, Qt.AlignmentFlag.AlignLeft)
        v.addStretch(1)
        return f

    # --- state setters ---

    def _go(self):
        if self.address.text().strip():
            self.quick_connect.emit(self.address.text(), self.name.text())

    def set_user(self, name: str):
        self.title.setText(f"Привет, {name}!" if name else "Привет!")
        if name and not self.name.text():
            self.name.setText(name)

    def set_local(self, running: bool, port: int, link: str):
        self._link = link
        self.local_status.setText(f"● Работает · порт {port}" if running else "○ Остановлен")
        self.local_status.setProperty("on", running)
        self.local_status.style().unpolish(self.local_status)
        self.local_status.style().polish(self.local_status)
        self.link_label.setText(f"Ссылка для друзей в сети/VPN:\n{link}" if running else
                                "Запусти сервер — здесь появится ссылка-приглашение.")
        self.toggle_btn.setText("Остановить" if running else "Запустить")
        self.copy_btn.setEnabled(running)

    def set_recent(self, servers: list[dict]):
        while self.recent_box.count():
            w = self.recent_box.takeAt(0).widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        if not servers:
            empty = QLabel("Здесь появятся серверы, к которым ты подключался.")
            empty.setObjectName("MutedLabel")
            self.recent_box.addWidget(empty)
            return
        for s in servers:
            row = QFrame()
            row.setObjectName("Row")
            h = QHBoxLayout(row)
            h.setContentsMargins(14, 10, 14, 10)
            h.setSpacing(12)
            ico = QLabel()
            ico.setPixmap(avatar(s.get("name") or s["host"], 34).pixmap(34, 34))
            names = QVBoxLayout()
            names.setSpacing(0)
            n = QLabel(s.get("name") or s["host"])
            n.setObjectName("RowTitle")
            a = QLabel(f"{s['host']}:{s['port']}")
            a.setObjectName("MutedLabel")
            names.addWidget(n)
            names.addWidget(a)
            btn = QPushButton("Подключиться")
            btn.setObjectName("SecondarySmall")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, srv=s: self.recent_connect.emit(srv))
            h.addWidget(ico)
            h.addLayout(names, 1)
            h.addWidget(btn)
            self.recent_box.addWidget(row)

    def set_hotkeys(self, keys: dict):
        while self.keys_grid.count():
            w = self.keys_grid.takeAt(0).widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        rows = [("Говорить (PTT)", keys.get("ptt")), ("Микрофон вкл/выкл", keys.get("mute")),
                ("Звук вкл/выкл", keys.get("deafen")), ("Отключиться", keys.get("disconnect"))]
        for i, (label, key) in enumerate(rows):
            name = QLabel(label)
            name.setObjectName("MutedLabel")
            val = QLabel((key or "не задано").upper() if key else "не задано")
            val.setObjectName("Kbd")
            self.keys_grid.addWidget(name, i, 0)
            self.keys_grid.addWidget(val, i, 1, Qt.AlignmentFlag.AlignLeft)
        self.keys_grid.setColumnStretch(2, 1)
