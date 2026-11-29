"""Main application window and wiring."""

import logging

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter, QStatusBar,
    QMessageBox, QApplication, QLineEdit, QTextEdit, QMenu, QInputDialog, QStackedWidget,
)
from PyQt6.QtCore import Qt, QTimer

from mambo.config import Config
from mambo.audio import sounds
from mambo.ui.sidebar import Sidebar
from mambo.ui.home_page import HomePage
from mambo.ui.channel_panel import ChannelPanel
from mambo.ui.chat_panel import ChatPanel
from mambo.ui.member_panel import MemberPanel
from mambo.ui.user_bar import UserBar
from mambo.ui.debug_dock import DebugDock
from mambo.ui.connect_dialog import ConnectDialog
from mambo.ui.server_browser import ServerBrowserDialog
from mambo.ui.server_dialog import ServerDialog, local_ips
from mambo.ui.settings_dialog import SettingsDialog
from mambo.ui.theme import apply_theme
from mambo.ui.tray import Tray, make_icon
from mambo.core.connection import ConnectionManager
from mambo.core.hotkeys import Hotkeys
from mambo.core.address import parse_address
from mambo.core.server import LocalServer

logger = logging.getLogger(__name__)
MAX_RECONNECTS = 10


class MamboApp(QMainWindow):
    def __init__(self):
        super().__init__()
        logger.info("Initializing MamboApp")
        self.config = Config()
        self.connection = ConnectionManager(self.config, self)
        self.server = LocalServer(self.config, self)
        self.hotkeys = Hotkeys(self)
        self._users: list[dict] = []
        self._channels: list[dict] = []
        self._talking: set[int] = set()
        self._attempts = 0      # auto-reconnect attempts since the connection dropped
        self._quitting = False
        self._tick_n = 0

        self.setWindowTitle("Mambo")
        self.setWindowIcon(make_icon())
        self.resize(self.config.get("window.width", 1280), self.config.get("window.height", 800))

        self._build_ui()
        apply_theme(self, self.config.get("theme", "valorant"), self.config.get("accent", "#ff4655"))

        self.debug_dock = DebugDock(self)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.debug_dock)
        self.debug_dock.hide()

        self.tray = Tray(self)
        if QApplication.instance() and Tray.isSystemTrayAvailable():
            self.tray.show()

        self._connect_signals()
        self.sidebar.set_favorites(self.config.get("favorites") or [])
        self.member_panel.setVisible(self.config.get("ui.show_member_list", True))
        self._apply_hotkeys()
        self._refresh_home()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(50)

        self.debug_dock.log("Mambo started. Version 0.3.0-dev")
        QTimer.singleShot(0, self._startup)

    # --- UI construction ---

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        main = QHBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.sidebar = Sidebar(self)
        main.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.home = HomePage(self)
        self.stack.addWidget(self.home)       # 0
        session = QWidget()
        sl = QHBoxLayout(session)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)
        self.channel_panel = ChannelPanel(self)
        self.chat_panel = ChatPanel(self)
        self.member_panel = MemberPanel(self)
        sl.addWidget(self.channel_panel)
        sl.addWidget(self.chat_panel, 1)
        sl.addWidget(self.member_panel)
        self.stack.addWidget(session)         # 1
        main.addWidget(self.stack, 1)
        outer.addLayout(main, 1)

        self.user_bar = UserBar(self)
        outer.addWidget(self.user_bar)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Готов. Подключение не установлено.")
        self.setMinimumSize(960, 600)
        self._show_page("home")

    def _show_page(self, page: str):
        self.stack.setCurrentIndex(0 if page == "home" else 1)
        self.sidebar.set_page(page)

    def _connect_signals(self):
        sb, ub, c = self.sidebar, self.user_bar, self.connection
        sb.home_requested.connect(lambda: self._show_page("home"))
        sb.session_requested.connect(lambda: self._show_page("session"))
        sb.local_server_requested.connect(self._open_server_dialog)
        sb.local_toggle_requested.connect(self._toggle_server)
        h = self.home
        h.quick_connect.connect(self._quick_connect)
        h.recent_connect.connect(self._connect_server)
        h.local_toggle.connect(self._toggle_server)
        h.local_settings.connect(self._open_server_dialog)
        h.browser_requested.connect(self._on_browser_requested)
        h.settings_requested.connect(self._open_settings_dialog)
        sb.browser_requested.connect(self._on_browser_requested)
        sb.connect_requested.connect(self._open_connect_dialog)
        sb.favorite_connect.connect(self._connect_server)
        ub.debug_toggled.connect(self.debug_dock.setVisible)
        ub.mute_toggled.connect(self._on_mute)
        ub.deafen_toggled.connect(self._on_deafen)
        ub.disconnect_requested.connect(self.connection.disconnect)
        ub.settings_requested.connect(self._open_settings_dialog)
        self.chat_panel.message_sent.connect(self._on_chat_message)

        c.connected.connect(self._on_connected)
        c.disconnected.connect(self._on_disconnected)
        c.connection_lost.connect(self._on_lost)
        c.error.connect(self._on_connection_error)
        c.users_updated.connect(self._on_users_updated)
        c.channels_updated.connect(self._on_channels_updated)
        c.text_message.connect(self._on_text_message)
        c.user_talking.connect(self._on_talking)
        c.my_channel.connect(self.chat_panel.set_channel)
        c.sound.connect(lambda name: sounds.play(self.config, name))
        c.status.connect(self.status.showMessage)

        self.channel_panel.channel_selected.connect(self._on_channel_selected)
        self.channel_panel.user_menu.connect(self._user_menu)
        self.channel_panel.channel_menu.connect(self._channel_menu)
        self.member_panel.user_menu.connect(self._user_menu)

        self.hotkeys.triggered.connect(self._on_hotkey)
        self.server.state_changed.connect(lambda on: self._refresh_home())
        self.server.log.connect(lambda t: self.debug_dock.log(f"[server] {t}"))

        self.tray.show_requested.connect(self._show_window)
        self.tray.mute_requested.connect(self.user_bar.toggle_mute)
        self.tray.deafen_requested.connect(self.user_bar.toggle_deafen)
        self.tray.quit_requested.connect(self._quit)

    def _startup(self):
        if self.config.get("server.autostart") and self.server.binary():
            self.server.start()
        last = self.config.get("last_server")
        if self.config.get("ui.autoconnect") and last:
            creds = self._creds(last["host"], last["port"])
            if creds:
                self._do_connect(last["host"], last["port"], creds["username"], creds.get("password", ""))

    # --- periodic: level meter + stats ---

    def _tick(self):
        if not self.connection.is_connected:
            self.user_bar.meter.setValue(0)
            return
        self.user_bar.meter.setValue(int(self.connection.engine.level * 100))
        self._tick_n += 1
        if self._tick_n % 20 == 0:
            rtt, kbps = self.connection.stats()
            self.debug_dock.set_stats(rtt=rtt, bitrate=kbps)

    # --- home page ---

    def _refresh_home(self):
        running = self.server.running
        ips = local_ips()
        link = f"mumble://{ips[0] if ips else '127.0.0.1'}:{self.server.port}/"
        self.sidebar.set_local_status(running, self.server.port)
        self.home.set_local(running, self.server.port, link)
        self.home.set_recent(self.config.get("recent") or [])
        g = self.config.get
        self.home.set_hotkeys({k: g(f"hotkeys.{k}") for k in ("ptt", "mute", "deafen", "disconnect")})
        self.home.set_user((g("last_server") or {}).get("username", ""))

    def _toggle_server(self):
        if self.server.running:
            self.server.stop()
        elif not self.server.start():
            self._open_server_dialog()  # let the user point to mumble-server / murmur
        self._refresh_home()

    def _quick_connect(self, address: str, username: str):
        a = parse_address(address)
        if not a.get("host"):
            return
        last = self.config.get("last_server") or {}
        name = username.strip() or a.get("username") or last.get("username") or "MamboUser"
        creds = self._creds(a["host"], a["port"]) or {}
        password = a.get("password") or creds.get("password", "")
        self._do_connect(a["host"], a["port"], name, password)

    # --- connecting ---

    def _creds(self, host: str, port: int) -> dict | None:
        c = (self.config.get("credentials") or {}).get(f"{host}:{port}")
        return c if c and c.get("remember") else None

    def _save_creds(self, host, port, username, password, remember):
        all_creds = dict(self.config.get("credentials") or {})
        key = f"{host}:{port}"
        if remember:
            all_creds[key] = {"username": username, "password": password, "remember": True}
        else:
            all_creds.pop(key, None)
        self.config.set("credentials", all_creds)

    def _do_connect(self, host, port, username, password="", certfile=None, keyfile=None):
        self.config.set("last_server", {"host": host, "port": port, "username": username})
        fav = next((f for f in self.config.get("favorites") or []
                    if f.get("host") == host and int(f.get("port") or 0) == port), None)
        recent = [r for r in self.config.get("recent") or [] if (r["host"], r["port"]) != (host, port)]
        recent.insert(0, {"name": (fav or {}).get("name") or host, "host": host, "port": port})
        self.config.set("recent", recent[:8])
        self._attempts = 0
        self.debug_dock.log(f"Connecting to {host}:{port} as {username}")
        self.connection.connect_to(host, port, username, password, certfile, keyfile)

    def _open_connect_dialog(self, defaults: dict | None = None):
        d = dict(self.config.get("last_server") or {})
        d.update(defaults or {})
        creds = self._creds(d.get("host", ""), d.get("port", 64738)) or {}
        d.update({k: v for k, v in creds.items() if k in ("username", "password", "remember")})
        dlg = ConnectDialog(self, defaults=d)
        if not dlg.exec():
            return
        data = dlg.get_data()
        if not data["host"]:
            self.status.showMessage("Укажи адрес сервера")
            return
        self._save_creds(data["host"], data["port"], data["username"], data["password"], data["remember"])
        self._do_connect(data["host"], data["port"], data["username"], data["password"],
                         data.get("certfile"), data.get("keyfile"))

    def _connect_server(self, server: dict):
        """Favorite / browser entry: one click if credentials are remembered, else the dialog."""
        host, port = server.get("host", ""), int(server.get("port") or 64738)
        creds = self._creds(host, port)
        if creds:
            self._do_connect(host, port, creds["username"], creds.get("password", ""))
        else:
            self._open_connect_dialog({"host": host, "port": port})

    def _on_browser_requested(self):
        dlg = ServerBrowserDialog(self.config, self)
        dlg.favorites_changed.connect(lambda: self.sidebar.set_favorites(self.config.get("favorites") or []))
        dlg.connect_requested.connect(self._connect_server)
        dlg.exec()

    def _open_server_dialog(self):
        dlg = ServerDialog(self.server, self.config, self)
        dlg.connect_requested.connect(self._connect_local)
        dlg.exec()
        self._refresh_home()

    def _connect_local(self, who: str):
        port = self.server.port
        if who == "admin":
            self._do_connect("127.0.0.1", port, "SuperUser", self.server.superuser_password)
        else:
            name = (self.config.get("last_server") or {}).get("username") or "MamboUser"
            self._do_connect("127.0.0.1", port, name, self.config.get("server.password") or "")

    def _open_settings_dialog(self):
        if SettingsDialog(self.config, self).exec():
            self.debug_dock.log("Settings saved")
            self.member_panel.setVisible(self.config.get("ui.show_member_list", True))
            self.connection.engine.reload()
            self._apply_hotkeys()
            self._refresh_home()

    # --- connection events ---

    def _on_connected(self, username: str):
        self._attempts = 0
        self.status.showMessage(f"Connected as {username}")
        p = self.connection._params or {}
        server = f"{p.get('host', '')}:{p.get('port', '')}"
        self.user_bar.set_user(username, connected=True, server=server)
        self.sidebar.set_session(server)
        self.sidebar.set_current((p.get("host"), p.get("port")))
        self.chat_panel.clear_log()
        self.chat_panel.append_system(f"Подключено к {server} как {username}")
        self.debug_dock.log(f"Connected as {username}", "OK")
        self._show_page("session")
        self._refresh_home()
        sounds.play(self.config, "connect")

    def _on_disconnected(self):
        self.user_bar.set_user("", connected=False)
        self.sidebar.set_session(None)
        self.sidebar.set_current(None)
        self._show_page("home")
        self.member_panel._set_placeholder()
        self.channel_panel.clear()
        self.chat_panel.set_target(None)
        self._users, self._channels = [], []
        self._talking.clear()
        self.debug_dock.log("Disconnected", "WARN")
        sounds.play(self.config, "disconnect")

    def _on_lost(self):
        if not self.config.get("ui.auto_reconnect", True):
            return
        self._attempts += 1
        if self._attempts > MAX_RECONNECTS:
            self._attempts = 0
            self.status.showMessage("Не удалось переподключиться")
            return
        delay = min(30, 2 ** self._attempts)
        self.status.showMessage(f"Связь потеряна. Переподключение через {delay} с (попытка {self._attempts})…")
        QTimer.singleShot(delay * 1000, self.connection.reconnect)

    def _on_connection_error(self, msg: str):
        logger.error(f"Connection error: {msg}")
        self.status.showMessage(f"Ошибка: {msg}")
        self.debug_dock.log(msg, "ERROR")
        if self._attempts == 0:  # no popups while auto-reconnecting
            QMessageBox.warning(self, "Mambo", msg)

    def _on_users_updated(self, users: list):
        self._users = users
        me = next((u for u in users if u.get("me")), None)
        here = [u for u in users if me and u["channel_id"] == me["channel_id"]]
        self.member_panel.set_users(here, self._talking)
        self._refresh_tree()

    def _on_channels_updated(self, channels: list):
        self._channels = channels
        self._refresh_tree()

    def _refresh_tree(self):
        me = next((u for u in self._users if u.get("me")), None)
        self.channel_panel.set_state(self._channels, self._users, self._talking,
                                     me["channel_id"] if me else None)

    def _on_talking(self, session: int, talking: bool):
        (self._talking.add if talking else self._talking.discard)(session)
        self.channel_panel.set_talking(session, talking)
        self.member_panel.set_talking(session, talking)

    # --- chat ---

    def _on_chat_message(self, text: str, target):
        if not self.connection.is_connected:
            self.chat_panel.append_system("Not connected")
            return
        self.connection.send_text(text, target)

    def _on_text_message(self, user: str, text: str, private: bool):
        self.chat_panel.append_message(user, text, private)
        if private and not self.isActiveWindow() and self.tray.isVisible():
            self.tray.showMessage(f"Личное сообщение от {user}", text[:200])

    def _on_channel_selected(self, channel_id: int):
        if self.connection.is_connected:
            self.connection.join_channel(channel_id)

    # --- context menus ---

    def _user(self, session: int) -> dict | None:
        return next((u for u in self._users if u["session"] == session), None)

    def _user_menu(self, session: int, pos):
        u = self._user(session)
        if not u or u.get("me"):
            return
        audio = self.connection.user_audio(u["name"])
        menu = QMenu(self)
        menu.addAction(u["name"]).setEnabled(False)
        menu.addAction(f"Громкость ({int(audio['volume'] * 100)}%)…", lambda: self._set_user_volume(u))
        mute = menu.addAction("Заглушить у себя")
        mute.setCheckable(True)
        mute.setChecked(audio["muted"])
        mute.triggered.connect(lambda on: self.connection.set_user_audio(u["name"], muted=on))
        menu.addAction("Написать лично…", lambda: self.chat_panel.set_target(u["session"], u["name"]))
        menu.addSeparator()
        menu.addAction("Снять серверный мьют" if u.get("srv_muted") else "Серверный мьют (админ)",
                       lambda: self.connection.server_mute(u["session"], not u.get("srv_muted")))
        menu.addAction("Кикнуть (админ)…", lambda: self._kick(u))
        menu.exec(pos)

    def _set_user_volume(self, u: dict):
        cur = int(self.connection.user_audio(u["name"])["volume"] * 100)
        val, ok = QInputDialog.getInt(self, "Громкость", f"{u['name']} (0–200 %):", cur, 0, 200)
        if ok:
            self.connection.set_user_audio(u["name"], volume=val / 100)

    def _kick(self, u: dict):
        reason, ok = QInputDialog.getText(self, "Кик", f"Причина для {u['name']}:")
        if ok:
            self.connection.kick(u["session"], reason)

    def _channel_menu(self, channel_id: int, pos):
        ch = next((c for c in self._channels if c["id"] == channel_id), None)
        if not ch:
            return
        menu = QMenu(self)
        menu.addAction("Зайти", lambda: self.connection.join_channel(channel_id))
        menu.addSeparator()
        menu.addAction("Создать подканал…", lambda: self._create_channel(channel_id))
        if ch["parent"] != -1:
            menu.addAction("Переименовать…", lambda: self._rename_channel(ch))
            menu.addAction("Удалить…", lambda: self._remove_channel(ch))
        menu.exec(pos)

    def _create_channel(self, parent_id: int):
        name, ok = QInputDialog.getText(self, "Новый канал", "Название:")
        if ok and name.strip():
            self.connection.create_channel(parent_id, name.strip())

    def _rename_channel(self, ch: dict):
        name, ok = QInputDialog.getText(self, "Переименовать", "Название:", text=ch["name"])
        if ok and name.strip():
            self.connection.rename_channel(ch["id"], name.strip())

    def _remove_channel(self, ch: dict):
        if QMessageBox.question(self, "Удалить канал", f"Удалить «{ch['name']}» со всеми подканалами?") \
                == QMessageBox.StandardButton.Yes:
            self.connection.remove_channel(ch["id"])

    # --- mute / deafen / hotkeys ---

    def _on_mute(self, muted: bool):
        self.connection.set_mute(muted)
        self.tray.set_state(muted, self.user_bar._deafened)
        sounds.play(self.config, "mute" if muted else "unmute")

    def _on_deafen(self, deafened: bool):
        self.connection.set_deafen(deafened)
        self.user_bar.set_muted(deafened or self.connection.engine.muted)  # deaf implies mute (visual)
        self.tray.set_state(self.user_bar._muted, deafened)
        sounds.play(self.config, "mute" if deafened else "unmute")

    def _apply_hotkeys(self):
        g = self.config.get
        self.hotkeys.set_bindings({"ptt": g("hotkeys.ptt"), "mute": g("hotkeys.mute"),
                                   "deafen": g("hotkeys.deafen"), "disconnect": g("hotkeys.disconnect")})
        self.hotkeys.start()

    def _on_hotkey(self, action: str, pressed: bool):
        if action == "ptt":
            if not pressed or not self._typing():
                self.connection.set_ptt(pressed)
        elif pressed and not self._typing():
            {"mute": self.user_bar.toggle_mute,
             "deafen": self.user_bar.toggle_deafen,
             "disconnect": self.connection.disconnect}[action]()

    def _typing(self) -> bool:
        """True while a text field of Mambo has focus (single-letter hotkeys must not fire)."""
        return isinstance(QApplication.focusWidget(), (QLineEdit, QTextEdit)) and self.isActiveWindow()

    # --- window / tray ---

    def _show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit(self):
        self._quitting = True
        self.close()

    def closeEvent(self, event):
        if not self._quitting and self.config.get("ui.close_to_tray", False) and self.tray.isVisible():
            self.hide()
            event.ignore()
            return
        if not self.isMaximized():
            self.config.set("window.width", self.width())
            self.config.set("window.height", self.height())
        self.config.set("window.maximized", self.isMaximized())
        self.hotkeys.stop()
        self.connection.disconnect()
        self.server.stop()
        self.tray.hide()
        super().closeEvent(event)
        QApplication.quit()
