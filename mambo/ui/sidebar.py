"""Left sidebar — navigation, local server card, favorites."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal

from mambo.ui.icons import load_icon_font, icon_font, HUB, LOGIN, PUBLIC, DNS, STORAGE


def section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("SectionLabel")
    lbl.setContentsMargins(12, 0, 0, 0)
    return lbl


class NavButton(QPushButton):
    """Flat sidebar row: Material icon + text, checkable highlight."""

    def __init__(self, ligature: str, text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(38)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 0, 12, 0)
        row.setSpacing(12)
        self.icon = QLabel(ligature)
        self.icon.setObjectName("NavIcon")
        self.icon.setFont(icon_font(20))
        self.icon.setFixedWidth(22)
        self.label = QLabel(text)
        self.label.setObjectName("NavLabel")
        for w in (self.icon, self.label):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self.icon)
        row.addWidget(self.label, 1)
        self.toggled.connect(self._refresh)

    def _refresh(self, checked: bool):
        self.icon.setProperty("on", checked)
        self.icon.style().unpolish(self.icon)
        self.icon.style().polish(self.icon)

    def set_text(self, text: str):
        self.label.setText(text)


class Sidebar(QWidget):
    home_requested = pyqtSignal()
    session_requested = pyqtSignal()
    connect_requested = pyqtSignal()
    browser_requested = pyqtSignal()
    local_server_requested = pyqtSignal()   # open the server page
    local_toggle_requested = pyqtSignal()   # start / stop
    favorite_connect = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(240)
        self._fav_buttons: list[NavButton] = []
        self._current = None
        load_icon_font()
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        title = QLabel("MAMBO")
        title.setObjectName("Logo")
        root.addWidget(title)

        body = QVBoxLayout()
        body.setContentsMargins(10, 10, 10, 10)
        body.setSpacing(2)
        root.addLayout(body, 1)

        self.home_btn = NavButton(HUB, "Главная")
        self.home_btn.clicked.connect(self.home_requested.emit)
        self.session_btn = NavButton(DNS, "Текущий сервер")
        self.session_btn.clicked.connect(self.session_requested.emit)
        self.session_btn.hide()
        self.connect_btn = NavButton(LOGIN, "Подключиться")
        self.connect_btn.setCheckable(False)
        self.connect_btn.clicked.connect(self.connect_requested.emit)
        self.browser_btn = NavButton(PUBLIC, "Обзор серверов")
        self.browser_btn.setCheckable(False)
        self.browser_btn.clicked.connect(self.browser_requested.emit)
        for b in (self.home_btn, self.session_btn, self.connect_btn, self.browser_btn):
            body.addWidget(b)

        body.addSpacing(14)
        body.addWidget(section_label("ЛОКАЛЬНЫЙ СЕРВЕР"))
        body.addWidget(self._local_card())

        body.addSpacing(14)
        body.addWidget(section_label("ИЗБРАННОЕ"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("Transparent")
        self.fav_layout = QVBoxLayout(host)
        self.fav_layout.setContentsMargins(0, 0, 0, 0)
        self.fav_layout.setSpacing(2)
        self.fav_layout.addStretch()
        scroll.setWidget(host)
        body.addWidget(scroll, 1)

    def _local_card(self) -> QWidget:
        card = QFrame()
        card.setObjectName("MiniCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(8)
        self.local_status = QLabel("Остановлен")
        self.local_status.setObjectName("MutedLabel")
        v.addWidget(self.local_status)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.local_toggle = QPushButton("Запустить")
        self.local_toggle.setObjectName("PrimarySmall")
        self.local_toggle.clicked.connect(self.local_toggle_requested.emit)
        settings = QPushButton("Настройки")
        settings.setObjectName("SecondarySmall")
        settings.clicked.connect(self.local_server_requested.emit)
        row.addWidget(self.local_toggle)
        row.addWidget(settings)
        v.addLayout(row)
        return card

    # --- state ---

    def set_local_status(self, running: bool, port: int = 64738):
        self.local_status.setText(f"● Работает · порт {port}" if running else "○ Остановлен")
        self.local_status.setProperty("on", running)
        self.local_status.style().unpolish(self.local_status)
        self.local_status.style().polish(self.local_status)
        self.local_toggle.setText("Остановить" if running else "Запустить")

    def set_page(self, page: str):
        self.home_btn.setChecked(page == "home")
        self.session_btn.setChecked(page == "session")

    def set_session(self, name: str | None):
        """Show the 'current server' row while connected."""
        self.session_btn.setVisible(bool(name))
        if name:
            self.session_btn.set_text(name)

    def set_current(self, host_port: tuple | None):
        self._current = host_port
        for b in self._fav_buttons:
            s = b.property("server")
            b.setChecked(bool(host_port) and (s["host"], int(s["port"])) == host_port)

    def set_favorites(self, favorites):
        while self.fav_layout.count() > 1:
            w = self.fav_layout.takeAt(0).widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self._fav_buttons.clear()

        if not favorites:
            empty = QLabel("Пока пусто.\nДобавляй серверы\nв «Обзоре серверов».")
            empty.setObjectName("MutedLabel")
            empty.setContentsMargins(4, 4, 4, 4)
            self.fav_layout.insertWidget(0, empty)
            return
        for server in favorites:
            btn = NavButton(DNS, server.get("name") or server.get("host", "?"))
            btn.setProperty("server", server)
            btn.clicked.connect(lambda checked=False, s=server: self.favorite_connect.emit(s))
            self.fav_layout.insertWidget(self.fav_layout.count() - 1, btn)
            self._fav_buttons.append(btn)
        self.set_current(self._current)
