"""Server browser — public list + manual add + favorites."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import requests
import logging

logger = logging.getLogger(__name__)

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QLabel, QHeaderView, QAbstractItemView,
    QMessageBox, QWidget, QSpinBox, QFormLayout, QGroupBox, QTabWidget,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject

from mambo.ui.icons import load_icon_font, icon_font, STAR, STAR_BORDER, LOGIN, ADD, PUBLIC


PUBLIC_LIST_URL = "https://publist.mumble.info/v1/list"
FALLBACK_URL = "https://mumble.info/list2.cgi"


class PublicListFetcher(QObject):
    finished = pyqtSignal(list)  # list[dict]
    error = pyqtSignal(str)

    def run(self):
        logger.info("Fetching public server list")
        urls_to_try = [
            PUBLIC_LIST_URL,
            FALLBACK_URL,
            "https://mumble.info/list2.cgi",
        ]

        for url in urls_to_try:
            try:
                logger.info(f"Trying URL: {url}")
                # requests automatically uses system proxy
                resp = requests.get(url, timeout=12, headers={"User-Agent": "Mambo/0.1"})
                if resp.status_code == 200:
                    logger.info(f"Successfully fetched from {url}, size: {len(resp.content)} bytes")
                    servers = self._parse(resp.content)
                    self.finished.emit(servers)
                    return
            except Exception as e:
                logger.warning(f"Failed to fetch {url}: {e}")
                # Try with version param for v1 API
                try:
                    logger.info(f"Trying {url} with version param")
                    resp = requests.get(
                        f"{url}?version=1.5.0",
                        timeout=12,
                        headers={"User-Agent": "Mambo/0.1"}
                    )
                    if resp.status_code == 200:
                        logger.info(f"Successfully fetched from {url}?version=1.5.0")
                        servers = self._parse(resp.content)
                        self.finished.emit(servers)
                        return
                except Exception as e2:
                    logger.warning(f"Failed to fetch {url}?version=1.5.0: {e2}")
                    continue

        # All URLs failed
        logger.error("All public server list URLs failed")
        self.error.emit("Публичный список недоступен")

    def _parse(self, data: bytes) -> list[dict]:
        root = ET.fromstring(data)
        out = []

        # Try old format (<servers><server>...</server></servers>)
        servers = root.findall("server")
        if not servers:
            # Try new format (<list><server>...</server></list>)
            servers = root.findall(".//server")

        for el in servers:
            try:
                port = int(el.get("port", "64738"))
            except ValueError:
                port = 64738
            out.append({
                "name": el.get("name") or el.get("ip") or "?",
                "host": el.get("ip") or el.get("host") or "",
                "port": port,
                "country": el.get("country") or el.get("country_code") or "",
                "url": el.get("url") or "",
                "users": el.get("users") or "",
                "maxusers": el.get("maxusers") or "",
            })
        return out


class ServerBrowserDialog(QDialog):
    """Browse public servers, manage favorites, connect."""

    connect_requested = pyqtSignal(dict)   # {host, port, name?}
    favorites_changed = pyqtSignal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Обзор серверов")
        self.setMinimumSize(720, 480)
        self.resize(860, 560)
        self._public: list[dict] = []
        self._fetch_thread: QThread | None = None
        self._build()
        self._apply_style()
        self._reload_favorites_table()

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)

        tabs = QTabWidget()
        root.addWidget(tabs)

        # --- Public ---
        public_page = QWidget()
        pv = QVBoxLayout(public_page)
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Фильтр по названию, адресу, стране…")
        self.search.textChanged.connect(self._filter_public)
        bar.addWidget(self.search, stretch=1)
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.clicked.connect(self._start_fetch)
        bar.addWidget(self.refresh_btn)
        pv.addLayout(bar)

        self.public_table = self._make_table(
            ["Название", "Адрес", "Порт", "Страна", "Онлайн"]
        )
        self.public_table.doubleClicked.connect(self._connect_public_row)
        pv.addWidget(self.public_table)

        pub_actions = QHBoxLayout()
        add_fav = QPushButton("В избранное")
        add_fav.clicked.connect(self._favorite_public_row)
        pub_actions.addWidget(add_fav)
        conn = QPushButton("Подключиться")
        conn.clicked.connect(self._connect_public_row)
        conn.setStyleSheet(self._primary_btn_qss())
        pub_actions.addWidget(conn)
        pub_actions.addStretch()
        pv.addLayout(pub_actions)
        tabs.addTab(public_page, "Публичные")

        # --- Favorites ---
        fav_page = QWidget()
        fv = QVBoxLayout(fav_page)
        self.fav_table = self._make_table(["Название", "Адрес", "Порт"])
        self.fav_table.doubleClicked.connect(self._connect_fav_row)
        fv.addWidget(self.fav_table)

        fav_actions = QHBoxLayout()
        rem = QPushButton("Убрать")
        rem.clicked.connect(self._remove_favorite)
        fav_actions.addWidget(rem)
        conn2 = QPushButton("Подключиться")
        conn2.clicked.connect(self._connect_fav_row)
        conn2.setStyleSheet(self._primary_btn_qss())
        fav_actions.addWidget(conn2)
        fav_actions.addStretch()
        fv.addLayout(fav_actions)
        tabs.addTab(fav_page, "Избранное")

        # --- Manual ---
        man_page = QWidget()
        mv = QVBoxLayout(man_page)
        form = QFormLayout()
        self.man_name = QLineEdit()
        self.man_name.setPlaceholderText("Название (необязательно)")
        form.addRow("Название:", self.man_name)
        self.man_host = QLineEdit()
        self.man_host.setPlaceholderText("hostname or IP")
        form.addRow("Адрес:", self.man_host)
        self.man_port = QSpinBox()
        self.man_port.setRange(1, 65535)
        self.man_port.setValue(64738)
        form.addRow("Порт:", self.man_port)
        mv.addLayout(form)
        mv.addStretch()
        man_actions = QHBoxLayout()
        save_fav = QPushButton("Сохранить в избранное")
        save_fav.clicked.connect(self._save_manual_favorite)
        man_actions.addWidget(save_fav)
        conn3 = QPushButton("Подключиться")
        conn3.clicked.connect(self._connect_manual)
        conn3.setStyleSheet(self._primary_btn_qss())
        man_actions.addWidget(conn3)
        man_actions.addStretch()
        mv.addLayout(man_actions)
        tabs.addTab(man_page, "Вручную")

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton("Закрыть")
        close_btn.clicked.connect(self.reject)
        close_row.addWidget(close_btn)
        root.addLayout(close_row)

        self.status = QLabel("")
        self.status.setStyleSheet("color: #888; font-size: 12px;")
        root.addWidget(self.status)

    def _make_table(self, headers: list[str]) -> QTableWidget:
        t = QTableWidget(0, len(headers))
        t.setHorizontalHeaderLabels(headers)
        t.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.verticalHeader().setVisible(False)
        t.setAlternatingRowColors(True)
        return t

    def _primary_btn_qss(self) -> str:
        return """
            QPushButton {
                background-color: #ff4655;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #ff5c6a; }
        """

    def _apply_style(self):
        self.setStyleSheet("""
            QDialog { background-color: #141414; color: #f2f2f2; }
            QTabWidget::pane { border: 1px solid #2a2a2a; border-radius: 6px; }
            QTabBar::tab {
                background: #1e1e1e; color: #a8a8a8;
                padding: 8px 16px; margin-right: 2px;
                border-top-left-radius: 6px; border-top-right-radius: 6px;
            }
            QTabBar::tab:selected { background: #252525; color: #f2f2f2; }
            QLineEdit, QSpinBox {
                background: #252525; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 6px 10px; color: #f2f2f2;
            }
            QLineEdit:focus, QSpinBox:focus { border-color: #ff4655; }
            QTableWidget {
                background: #1a1a1a; alternate-background-color: #1e1e1e;
                gridline-color: #2a2a2a; border: 1px solid #2a2a2a;
                border-radius: 6px;
            }
            QHeaderView::section {
                background: #222; color: #a8a8a8; padding: 6px;
                border: none; border-bottom: 1px solid #2a2a2a;
            }
            QPushButton {
                background: #333; border: 1px solid #3a3a3a;
                border-radius: 6px; padding: 6px 14px; color: #f2f2f2;
            }
            QPushButton:hover { background: #3a3a3a; }
        """)

    # --- Public list ---
    def showEvent(self, event):
        super().showEvent(event)
        if not self._public:
            self._start_fetch()

    def _start_fetch(self):
        self.status.setText("Загружаю список…")
        self.refresh_btn.setEnabled(False)
        self._fetch_thread = QThread()
        worker = PublicListFetcher()
        worker.moveToThread(self._fetch_thread)
        self._fetch_thread.started.connect(worker.run)
        worker.finished.connect(self._on_public_loaded)
        worker.error.connect(self._on_public_error)
        worker.finished.connect(self._fetch_thread.quit)
        worker.error.connect(self._fetch_thread.quit)
        self._fetch_thread.finished.connect(lambda: self.refresh_btn.setEnabled(True))
        # keep refs
        self._fetch_worker = worker
        self._fetch_thread.start()

    def _on_public_loaded(self, servers: list):
        self._public = servers
        self._filter_public(self.search.text())
        self.status.setText(f"{len(servers)} public servers")

    def _on_public_error(self, msg: str):
        self.status.setText("Публичный список недоступен. Используй «Избранное» или «Вручную».")
        self.refresh_btn.setEnabled(True)

    def _filter_public(self, text: str = ""):
        text = (text or "").strip().lower()
        rows = self._public
        if text:
            rows = [
                s for s in self._public
                if text in (s.get("name") or "").lower()
                or text in (s.get("host") or "").lower()
                or text in (s.get("country") or "").lower()
            ]
        self.public_table.setRowCount(0)
        for s in rows:
            r = self.public_table.rowCount()
            self.public_table.insertRow(r)
            users = s.get("users") or ""
            mx = s.get("maxusers") or ""
            users_s = f"{users}/{mx}" if users or mx else ""
            vals = [s.get("name", ""), s.get("host", ""), str(s.get("port", "")),
                    s.get("country", ""), users_s]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setData(Qt.ItemDataRole.UserRole, s)
                self.public_table.setItem(r, c, item)

    def _selected_public(self) -> dict | None:
        rows = self.public_table.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.public_table.item(rows[0].row(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _connect_public_row(self):
        s = self._selected_public()
        if not s or not s.get("host"):
            return
        self.connect_requested.emit({
            "host": s["host"],
            "port": int(s.get("port") or 64738),
            "name": s.get("name") or s["host"],
        })
        self.accept()

    def _favorite_public_row(self):
        s = self._selected_public()
        if not s or not s.get("host"):
            return
        self._add_favorite({
            "name": s.get("name") or s["host"],
            "host": s["host"],
            "port": int(s.get("port") or 64738),
        })

    # --- Favorites ---
    def _favorites(self) -> list[dict]:
        return list(self.config.get("favorites") or [])

    def _save_favorites(self, favs: list[dict]):
        self.config.set("favorites", favs)
        self.favorites_changed.emit()
        self._reload_favorites_table()

    def _reload_favorites_table(self):
        self.fav_table.setRowCount(0)
        for s in self._favorites():
            r = self.fav_table.rowCount()
            self.fav_table.insertRow(r)
            for c, key in enumerate(("name", "host", "port")):
                item = QTableWidgetItem(str(s.get(key, "")))
                item.setData(Qt.ItemDataRole.UserRole, s)
                self.fav_table.setItem(r, c, item)

    def _add_favorite(self, server: dict):
        favs = self._favorites()
        key = (server["host"].lower(), int(server["port"]))
        for f in favs:
            if (f.get("host", "").lower(), int(f.get("port") or 0)) == key:
                self.status.setText("Уже в избранном")
                return
        favs.append({
            "name": server.get("name") or server["host"],
            "host": server["host"],
            "port": int(server["port"]),
        })
        self._save_favorites(favs)
        self.status.setText("Добавлено в избранное")

    def _remove_favorite(self):
        rows = self.fav_table.selectionModel().selectedRows()
        if not rows:
            return
        item = self.fav_table.item(rows[0].row(), 0)
        s = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not s:
            return
        key = (s.get("host", "").lower(), int(s.get("port") or 0))
        favs = [
            f for f in self._favorites()
            if (f.get("host", "").lower(), int(f.get("port") or 0)) != key
        ]
        self._save_favorites(favs)
        self.status.setText("Убрано")

    def _connect_fav_row(self):
        rows = self.fav_table.selectionModel().selectedRows()
        if not rows:
            return
        item = self.fav_table.item(rows[0].row(), 0)
        s = item.data(Qt.ItemDataRole.UserRole) if item else None
        if not s:
            return
        self.connect_requested.emit({
            "host": s["host"],
            "port": int(s.get("port") or 64738),
            "name": s.get("name") or s["host"],
        })
        self.accept()

    # --- Manual ---
    def _save_manual_favorite(self):
        host = self.man_host.text().strip()
        if not host:
            QMessageBox.warning(self, "Mambo", "Укажи адрес сервера")
            return
        self._add_favorite({
            "name": self.man_name.text().strip() or host,
            "host": host,
            "port": self.man_port.value(),
        })

    def _connect_manual(self):
        host = self.man_host.text().strip()
        if not host:
            QMessageBox.warning(self, "Mambo", "Укажи адрес сервера")
            return
        self.connect_requested.emit({
            "host": host,
            "port": self.man_port.value(),
            "name": self.man_name.text().strip() or host,
        })
        self.accept()
