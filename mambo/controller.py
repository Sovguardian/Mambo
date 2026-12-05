"""Bridge between the Python core and the QML UI: properties, models and slots."""

from __future__ import annotations

import sys
import re
import time
import hashlib
import logging
import platform
import threading
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QDesktopServices, QGuiApplication

from mambo import __version__
from mambo.audio import sounds
from mambo.config import Config
from mambo.core import security, publist, richtext, crypto, updater, console, lan
from mambo.core.address import parse_address
from mambo.core.connection import ConnectionManager
from mambo.core.achievements import Achievements
from mambo.core.stats import Stats
from mambo.core.embeds import EmbedManager, DEFAULT_TRUSTED, domain_of, domain_matches, hint_for
from mambo.core.emoji import EmojiPacks
from mambo.core.hotkeys import Hotkeys
from mambo.core.i18n import Localizer
from mambo.core.models import DictModel
from mambo.core.server import LocalServer

logger = logging.getLogger(__name__)
CUSTOM_DIR = Path(__file__).resolve().parent / "custom"      # author's own files (egg, meme sound): inside the app folder

# name, type, default — each becomes a QML property with a change signal
PROPS = [
    ("page", str, "home"), ("connected", bool, False), ("username", str, ""), ("serverLabel", str, ""),
    ("channelName", str, ""), ("muted", bool, False), ("deafened", bool, False), ("micLevel", float, 0.0),
    ("statusText", str, ""), ("rtt", float, -1.0), ("localRunning", bool, False), ("localPort", int, 64738),
    ("localLink", str, ""), ("settingsRev", int, 0), ("locRev", int, 0), ("unread", int, 0),
    ("chatTarget", str, ""), ("chatTargetSession", int, -1), ("windowActive", bool, True), ("typing", bool, False),
    ("externalIp", str, ""), ("browserState", str, "idle"), ("lanState", str, "idle"), ("packList", "QVariantList", []),
    ("languages", "QVariantList", []), ("testing", bool, False), ("serverBinary", str, ""),
    ("superuserPassword", str, ""), ("keyring", bool, False), ("certHash", str, ""),
    ("trustedServers", "QVariantList", []), ("emojiRev", int, 0), ("version", str, __version__),
    ("cacheMb", float, 0.0), ("logPath", str, ""), ("trayAvailable", bool, False),
    ("encryptOn", bool, False), ("sendKeyId", str, "builtin"), ("sendKeyName", str, ""),
    ("cryptoKeys", "QVariantList", []), ("memeFound", bool, False),
    ("eggOn", bool, False), ("eggImage", str, ""), ("achievementList", "QVariantList", []),
    ("achievementsDone", int, 0), ("achievementsTotal", int, 0),
    ("updateAvailable", str, ""), ("updateState", str, "idle"), ("updateProgress", float, -1.0), ("updatePending", str, ""),
    ("updateChecked", float, 0.0), ("updateTokenSet", bool, False), ("updateErrorText", str, ""),
    ("audioInputs", "QVariantList", []), ("audioOutputs", "QVariantList", []),
]


def _mk(name, typ):
    sig = pyqtSignal()

    def getter(self):
        return self._v[name]

    def setter(self, value):
        self._set(name, value)
    return sig, pyqtProperty(typ, getter, setter, notify=sig)


class Controller(QObject):
    toast = pyqtSignal(str, str)                 # text, kind(info|ok|warn|error)
    certChanged = pyqtSignal(str, str, str)      # host:port, old fp, new fp
    needConnectDialog = pyqtSignal(str, int)     # host, port
    externalIpReady = pyqtSignal(str)
    quitRequested = pyqtSignal()
    achievementUnlocked = pyqtSignal(str, str, str, str)   # name, desc, icon, rarity
    showWhatsNew = pyqtSignal()
    updateStaged = pyqtSignal(str)                         # a downloaded update waits for a restart
    restartRequested = pyqtSignal()
    _updChecked = pyqtSignal(list, str, bool)              # items, error key, manual
    _updProgress = pyqtSignal(float)
    _updDone = pyqtSignal(str, str)                        # staged version | '', error key
    showRequested = pyqtSignal()
    _devsDone = pyqtSignal(dict)
    _probeDone = pyqtSignal(dict, dict)
    _browserDone = pyqtSignal(list, str)
    _lanDone = pyqtSignal(list)
    _ipDone = pyqtSignal(str)

    for _n, _t, _d in PROPS:
        locals()[_n + "Changed"], locals()[_n] = _mk(_n, _t)
    del _n, _t, _d

    def __init__(self, config: Config | None = None, parent=None):
        super().__init__(parent)
        self._v = {n: d for n, _t, d in PROPS}
        self.config = config or Config()
        self.loc = Localizer()
        self.loc.set_lang(self.config.get("ui.language"))
        self.passwords = security.PasswordStore()
        self.conn = ConnectionManager(self.config, self)
        self.server = LocalServer(self.config, self)
        self.hotkeys = Hotkeys(self)
        self.emoji = EmojiPacks(self.config, parent=self)
        self.embeds = EmbedManager(allow_private=lambda: bool(self.config.get("embed.allow_private", False)), parent=self)

        self.tree = DictModel(["uid", "kind", "id", "name", "depth", "current", "me", "talking", "muted",
                               "deaf", "srvMuted", "count"], self)
        self.speakers = DictModel(["session", "name", "me", "talking", "muted", "deaf", "srvMuted",
                                   "volume", "localMuted", "crypto"], self)
        self.chat = DictModel(["key", "kind", "author", "me", "private", "time", "tokens", "embeds",
                               "jumbo", "grouped", "text", "lock", "lockName"], self)
        self.recents = DictModel(["name", "host", "port"], self)
        self.favorites = DictModel(["name", "host", "port"], self)
        self.browser = DictModel(["name", "host", "port", "country", "users"], self)
        self.lan = DictModel(["name", "host", "port", "users"], self)
        self.bans = DictModel(["idx", "address", "mask", "name", "reason", "start"], self)
        self.registered = DictModel(["user_id", "name", "last_seen"], self)

        self._users: list[dict] = []
        self._channels: list[dict] = []
        self._talking: set[int] = set()
        self._raw: dict[str, list] = {}       # chat key -> parsed parts (re-tokenized when emoji packs change)
        self._seq = 0
        self._attempts = 0
        self._pending: tuple | None = None
        self._monitor = None
        self._last_author = (None, 0.0)
        self._crypto_by_session: dict[int, str] = {}
        self.kr = self.conn.keyring
        self.stats = Stats(enabled=lambda: bool(self.config.get("stats.enabled", True)))
        self.achievements = Achievements(parent=self)
        self._egg_clicks, self._egg_last = 0, 0.0
        self.tray = None

        c = self.conn
        c.connected.connect(self._on_connected)
        c.disconnected.connect(self._on_disconnected)
        c.connection_lost.connect(self._on_lost)
        c.error.connect(self._on_error)
        c.users_updated.connect(self._on_users)
        c.channels_updated.connect(self._on_channels)
        c.text_message.connect(self._on_text)
        c.user_talking.connect(self._on_talking)
        c.my_channel.connect(self._on_my_channel)
        c.sound.connect(self._on_sound)
        c.status.connect(self._on_status)
        c.admin_data.connect(self._on_admin_data)
        c.crypto_state.connect(self._on_crypto_state)
        self.hotkeys.triggered.connect(self._on_hotkey)
        self.server.state_changed.connect(self._on_server_state)
        self.emoji.changed.connect(self._on_emoji_changed)
        self.embeds.patched.connect(self._on_embed)
        self._devsDone.connect(self._on_devices)
        self._probeDone.connect(self._after_probe)
        self._browserDone.connect(self._on_browser)
        self._lanDone.connect(self._on_lan)
        self._ipDone.connect(self._on_ip)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)
        self._tick_n = 0
        self._stats_timer = QTimer(self)
        self._stats_timer.timeout.connect(self._stats_tick)
        self._stats_timer.start(1000)
        self.achievements.unlocked.connect(self._on_ach_unlocked)
        self.achievements.changed.connect(self._refresh_ach)
        self._updChecked.connect(self._on_upd_checked)
        self._updProgress.connect(self._on_upd_progress)
        self._updDone.connect(self._on_upd_done)
        self._upd_timer = QTimer(self)
        self._upd_timer.timeout.connect(self._upd_tick)
        self._upd_timer.start(10 * 60 * 1000)

        self._load_keys()
        self._refresh_ach()
        self._refresh_static()
        self._watch_devices()

    # ---------- helpers ----------

    def _set(self, name: str, value):
        if self._v[name] != value:
            self._v[name] = value
            getattr(self, name + "Changed").emit()

    def _bump(self):
        self._set("settingsRev", self._v["settingsRev"] + 1)

    def t(self, key: str, *args) -> str:
        return self.loc.t(key, *args)

    @pyqtSlot(str, result=str)
    def translate(self, key: str) -> str:
        return self.loc.t(key)

    @pyqtSlot(str, "QVariant", result=str)
    def translate1(self, key: str, arg) -> str:
        if isinstance(arg, float) and arg.is_integer():
            arg = int(arg)                      # QML numbers arrive as floats
        return self.loc.t(key, arg)

    def _refresh_static(self):
        self._set("languages", self.loc.available())
        self._set("keyring", self.passwords.secure)
        self._set("serverBinary", str(self.server.binary() or ""))
        self._set("localPort", self.server.port)
        self._set("superuserPassword", self.server.superuser_password)
        self._set("logPath", str(security.HOME / "mambo.log"))
        self._set("updateTokenSet", bool(self._token()))
        self._set("updatePending", updater.pending_version())
        known = self.config.get("updates.known") or []
        newest = next(iter(sorted(known, key=lambda v: updater.parse_version(v) or (0,), reverse=True)), "")
        self._set("updateAvailable", newest if newest and updater.is_newer(newest, __version__) else "")
        self._set("certHash", security.client_cert_hash())
        self._set("trustedServers", [{"hostport": k, "fp": security.short_fp(v)}
                                     for k, v in (self.config.get("trusted_servers") or {}).items()])
        self._set("packList", self.emoji.packs())
        self._reload_lists()
        self._update_link()

    def _reload_lists(self):
        self.recents.set_rows(self.config.get("recent") or [])
        self.favorites.set_rows(self.config.get("favorites") or [])

    def _update_link(self):
        ips = self._local_ips()
        self._set("localLink", f"mumble://{ips[0] if ips else '127.0.0.1'}:{self.server.port}/")

    @staticmethod
    def _local_ips() -> list[str]:
        import socket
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

    # ---------- startup / shutdown ----------

    @pyqtSlot()
    def startup(self):
        self.emoji.ensure_starter()
        self.embeds.purge(int(self.config.get("embed.cache_mb", 300)))
        self._set("cacheMb", round(self.embeds.size_mb(), 1))
        self._apply_hotkeys()
        self._apply_egg(play=True)
        self._report_update_result()
        self._maybe_whats_new()
        QTimer.singleShot(20_000, self._upd_tick)
        if self.config.get("server.autostart") and self.server.binary():
            self.server.start()
        last = self.config.get("last_server")
        if self.config.get("ui.autoconnect") and last:
            cr = self._creds(last["host"], last["port"])
            if cr:
                self.connectTo(last["host"], last["port"], cr["username"], cr["password"], True)

    @pyqtSlot()
    def shutdown(self):
        self.hotkeys.stop()
        self.conn.disconnect()
        self.server.stop()
        self._stop_monitor()
        self.stats.close()
        self.quitRequested.emit()

    # ---------- settings bridge ----------

    @pyqtSlot(str, "QVariant", result="QVariant")
    def get(self, key: str, default=None):
        return self.config.get(key, default)

    @pyqtSlot(str, "QVariant")
    def set(self, key: str, value):
        self.config.set(key, value)
        if key == "ui.language":
            self.loc.set_lang(value)
            self._set("locRev", self._v["locRev"] + 1)
            self._refresh_ach()
        elif key.startswith(("audio.", "crypto.")):
            self.conn.engine.reload()
            if key in ("audio.input_device", "audio.output_device"):
                self.conn.engine.restart_audio()
                if key == "audio.input_device" and self._monitor:
                    self.micTest(True)
            if key.startswith("crypto."):
                self._apply_meme()
        elif key == "ui.accent":
            self._apply_accent_icons(value)
        elif key == "ui.show_console":
            console.set_visible(bool(value))
        elif key.startswith("hotkeys."):
            self._apply_hotkeys()
        elif key == "ui.protocol":
            security.register_protocol(bool(value), f'"{console.gui_python()}" "{Path(sys.argv[0]).resolve()}" "%1"')
        elif key == "ui.autostart":
            security.set_autostart(bool(value), f'"{console.gui_python()}" "{Path(sys.argv[0]).resolve()}"')
        elif key.startswith("server."):
            self._set("localPort", self.server.port)
            self._update_link()
        self._bump()

    def _apply_accent_icons(self, accent: str):
        from PyQt6.QtWidgets import QApplication
        from mambo.branding import make_icon
        icon = make_icon(accent)
        QApplication.instance().setWindowIcon(icon)
        if self.tray:
            self.tray.setIcon(icon)

    def _apply_hotkeys(self):
        g = self.config.get
        self.hotkeys.set_bindings({"ptt": g("hotkeys.ptt"), "ptm": g("hotkeys.ptm"), "mute": g("hotkeys.mute"),
                                   "deafen": g("hotkeys.deafen"), "disconnect": g("hotkeys.disconnect")})
        self.hotkeys.start()

    def _on_hotkey(self, action: str, pressed: bool):
        typing = self._v["typing"] and self._v["windowActive"]
        if action in ("ptt", "ptm"):
            if not pressed or not typing:
                (self.conn.set_ptt if action == "ptt" else self.conn.set_ptm)(pressed)
        elif pressed and not typing:
            {"mute": self.toggleMute, "deafen": self.toggleDeafen, "disconnect": self.disconnectNow}[action]()

    # ---------- connecting ----------

    def _creds(self, host: str, port: int) -> dict | None:
        key = f"{host}:{port}"
        c = (self.config.get("credentials") or {}).get(key)
        if not c or not c.get("remember"):
            return None
        pw = self.passwords.get(key) if self.passwords.secure else c.get("pw", "")
        return {"username": c.get("username", ""), "password": pw or ""}

    @pyqtSlot(str, int, result="QVariantMap")
    def savedCreds(self, host: str, port: int):
        return self._creds(host, port) or {}

    def _save_creds(self, host, port, username, password, remember):
        creds = dict(self.config.get("credentials") or {})
        key = f"{host}:{port}"
        if remember:
            entry = {"username": username, "remember": True}
            if not (self.passwords.secure and self.passwords.set(key, password)):
                entry["pw"] = password
            creds[key] = entry
        else:
            creds.pop(key, None)
            self.passwords.delete(key)
        self.config.set("credentials", creds)

    @pyqtSlot(str, int, str, str, bool)
    def connectTo(self, host: str, port: int, user: str, password: str, remember: bool = True):
        host = host.strip()
        if not host:
            return
        user = user.strip() or "MamboUser"
        self._save_creds(host, port, user, password, remember)
        self.config.set("last_server", {"host": host, "port": port, "username": user})
        self._attempts = 0
        self._set("statusText", self.t("status.connecting", f"{host}:{port}"))
        params = {"host": host, "port": port, "username": user, "password": password}
        threading.Thread(target=self._probe, args=(params,), daemon=True).start()

    def _probe(self, params: dict):
        local = params["host"] in ("127.0.0.1", "localhost")
        info = {"fp": None if local else security.server_fingerprint(params["host"], params["port"])}
        try:
            cert, key = security.ensure_client_cert(params["username"])
            info["cert"], info["key"] = str(cert), str(key)
        except Exception:
            logger.exception("client cert failed")
        self._probeDone.emit(params, info)

    def _after_probe(self, params: dict, info: dict):
        fp = info.get("fp")
        if fp:
            key = f"{params['host']}:{params['port']}"
            pinned = dict(self.config.get("trusted_servers") or {})
            if key in pinned and pinned[key] != fp:
                self._pending = (params, info)
                self.certChanged.emit(key, security.short_fp(pinned[key]), security.short_fp(fp))
                return
            if key not in pinned:                       # trust on first use
                pinned[key] = fp
                self.config.set("trusted_servers", pinned)
                self._refresh_static()
        self._go(params, info)

    def _go(self, params: dict, info: dict):
        self.conn.connect_to(params["host"], params["port"], params["username"], params["password"],
                             info.get("cert"), info.get("key"))

    @pyqtSlot()
    def trustAndConnect(self):
        if self._pending:
            params, info = self._pending
            pinned = dict(self.config.get("trusted_servers") or {})
            pinned[f"{params['host']}:{params['port']}"] = info["fp"]
            self.config.set("trusted_servers", pinned)
            self._refresh_static()
            self._pending = None
            self._go(params, info)

    @pyqtSlot()
    def cancelPending(self):
        self._pending = None
        self._set("statusText", "")

    @pyqtSlot(str, str)
    def quickConnect(self, address: str, username: str):
        a = parse_address(address)
        if not a.get("host"):
            return
        last = self.config.get("last_server") or {}
        name = username.strip() or a.get("username") or last.get("username") or "MamboUser"
        cr = self._creds(a["host"], a["port"]) or {}
        self.connectTo(a["host"], a["port"], name, a.get("password") or cr.get("password", ""), True)

    @pyqtSlot(str, int)
    def connectServer(self, host: str, port: int):
        cr = self._creds(host, port)
        if cr:
            self.connectTo(host, port, cr["username"], cr["password"], True)
        else:
            self.needConnectDialog.emit(host, port)

    @pyqtSlot(bool)
    def connectLocal(self, admin: bool):
        if not self.server.running and not self.server.start():
            self.toast.emit(self.t("server.not_found"), "error")
            return
        port = self.server.port
        if admin:
            self.connectTo("127.0.0.1", port, "SuperUser", self.server.superuser_password, False)
        else:
            name = (self.config.get("last_server") or {}).get("username") or "MamboUser"
            QTimer.singleShot(800, lambda: self.connectTo("127.0.0.1", port, name,
                                                          self.config.get("server.password") or "", False))

    @pyqtSlot()
    def disconnectNow(self):
        self.conn.disconnect()

    def _record_recent(self, host: str, port: int):
        fav = next((f for f in self.config.get("favorites") or [] if f["host"] == host and int(f["port"]) == port), None)
        recent = [r for r in self.config.get("recent") or [] if (r["host"], r["port"]) != (host, port)]
        recent.insert(0, {"name": (fav or {}).get("name") or host, "host": host, "port": port})
        self.config.set("recent", recent[:8])
        self.recents.set_rows(recent[:8])

    def _on_connected(self, username: str):
        p = self.conn._params or {}
        label = f"{p.get('host', '')}:{p.get('port', '')}"
        self._attempts = 0
        self._set("connected", True)
        self._set("username", username)
        self._set("serverLabel", label)
        self._set("statusText", "")
        self._set("page", "channel")
        self._set("unread", 0)
        self.chat.clear()
        self._raw.clear()
        self._add_system(self.t("chat.connected", label, username))
        self._record_recent(p.get("host", ""), p.get("port", 0))
        sounds.play(self.config, "connect")

    def _on_disconnected(self):
        self._set("connected", False)
        self._set("page", "home")
        self._set("serverLabel", "")
        self._set("channelName", "")
        self._set("rtt", -1.0)
        self._users, self._channels = [], []
        self._talking.clear()
        self._crypto_by_session.clear()
        self.tree.clear()
        self.speakers.clear()
        self.setChatTarget(-1, "")
        sounds.play(self.config, "disconnect")
        self.stats.end_session()

    def _on_lost(self):
        if not self.config.get("ui.auto_reconnect", True):
            return
        self._attempts += 1
        if self._attempts > 10:
            self._attempts = 0
            self._set("statusText", self.t("status.reconnect_failed"))
            return
        delay = min(30, 2 ** self._attempts)
        self._set("statusText", self.t("status.reconnecting", delay, self._attempts))
        QTimer.singleShot(delay * 1000, self.conn.reconnect)

    def _on_error(self, msg: str):
        logger.error(f"connection: {msg}")
        if self._attempts == 0:
            self.toast.emit(msg, "error")
        self._set("statusText", msg)

    def _on_status(self, text: str):
        pass

    # ---------- users / channels ----------

    def _on_users(self, users: list):
        self._users = users
        self._rebuild()

    def _on_channels(self, channels: list):
        self._channels = channels
        self._rebuild()

    def _on_my_channel(self, name: str):
        self._set("channelName", name)

    def _rebuild(self):
        me = next((u for u in self._users if u.get("me")), None)
        my_ch = me["channel_id"] if me else None
        by_id = {c["id"]: c for c in self._channels}
        kids: dict[int, list] = {}
        for c in self._channels:
            kids.setdefault(c["parent"] if c["parent"] in by_id else -1, []).append(c)
        rows: list[dict] = []

        def walk(ch, depth):
            here = sorted((u for u in self._users if u["channel_id"] == ch["id"]), key=lambda u: u["name"].lower())
            rows.append({"uid": f"c{ch['id']}", "kind": "channel", "id": ch["id"], "name": ch["name"] or "Root",
                         "depth": depth, "current": ch["id"] == my_ch, "me": False, "talking": False,
                         "muted": False, "deaf": False, "srvMuted": False, "count": len(here)})
            for u in here:
                rows.append({"uid": f"u{u['session']}", "kind": "user", "id": u["session"], "name": u["name"],
                             "depth": depth + 1, "current": bool(u.get("me")), "me": bool(u.get("me")),
                             "talking": u["session"] in self._talking, "muted": u["muted"], "deaf": u["deafened"],
                             "srvMuted": u.get("srv_muted", False), "count": 0})
            for sub in sorted(kids.get(ch["id"], []), key=lambda c: (c.get("position", 0), c["name"])):
                walk(sub, depth + 1)

        for root in sorted(kids.get(-1, []), key=lambda c: (c.get("position", 0), c["name"])):
            walk(root, 0)
        self.tree.set_rows(rows)

        speakers = []
        for u in sorted((u for u in self._users if me and u["channel_id"] == my_ch), key=lambda u: u["name"].lower()):
            au = self.conn.user_audio(u["name"])
            speakers.append({"session": u["session"], "name": u["name"], "me": bool(u.get("me")),
                             "talking": u["session"] in self._talking, "muted": u["muted"], "deaf": u["deafened"],
                             "srvMuted": u.get("srv_muted", False), "volume": au["volume"], "localMuted": au["muted"],
                             "crypto": self._crypto_by_session.get(u["session"], "")})
        self.speakers.set_rows(speakers)

    def _on_talking(self, session: int, talking: bool):
        (self._talking.add if talking else self._talking.discard)(session)
        for model, key, val in ((self.tree, "uid", f"u{session}"), (self.speakers, "session", session)):
            i = model.find(key, val)
            if i >= 0:
                model.update(i, {"talking": talking})

    # ---------- chat ----------

    def _add_system(self, text: str):
        self._seq += 1
        self.chat.append({"key": f"m{self._seq}", "kind": "sys", "author": "", "me": False, "private": False,
                          "time": datetime.now().strftime("%H:%M"), "tokens": [], "embeds": [], "jumbo": False,
                          "grouped": False, "text": text, "lock": "", "lockName": ""})
        self._last_author = (None, 0.0)

    def _resolve(self, name: str) -> str:
        return self.emoji.resolve(name)

    def _add_message(self, author: str, parts: list, me: bool, private: bool, plain: str, lock: str = "", lock_name: str = ""):
        self._seq += 1
        key = f"m{self._seq}"
        tokens, links, images = richtext.tokenize(parts, self._resolve)
        self._raw[key] = parts
        embeds = self._make_embeds(key, links, images)
        now = time.time()
        grouped = (self._last_author[0] == (author, private)) and now - self._last_author[1] < 300
        self._last_author = ((author, private), now)
        self.chat.append({"key": key, "kind": "msg", "author": author, "me": me, "private": private,
                          "time": datetime.now().strftime("%H:%M"), "tokens": tokens, "embeds": embeds,
                          "jumbo": richtext.is_jumbo(tokens), "grouped": grouped, "text": plain,
                          "lock": lock, "lockName": lock_name})
        self.chat.trim(500)
        srv = self._v["serverLabel"]
        self.stats.add(srv, "msg_sent" if me else "msg_recv")
        if links:
            self.stats.add(srv, "links", len(links))
        if lock == "ok":
            self.stats.add(srv, "enc_msgs")
        if me:
            for t in tokens:
                if t["t"] == "emoji" and not t["missing"]:
                    self.stats.emoji(t["name"])
        for i, e in enumerate(embeds):
            if e["state"] == "loading":
                self.embeds.fetch(key, i, e["url"])

    def _autoload(self, url: str) -> bool:
        mode = self.config.get("embed.autoload", "off")
        if mode == "all":
            return True
        trusted = self.config.get("embed.trusted") or DEFAULT_TRUSTED
        return mode == "trusted" and domain_matches(domain_of(url), trusted)

    def _make_embeds(self, key: str, links: list[str], images: list[str]) -> list[dict]:
        out = []
        for url in links[:4]:
            out.append({"url": url, "domain": domain_of(url), "hint": hint_for(url),
                        "state": "loading" if self._autoload(url) else "idle", "kind": "", "path": "", "thumb": "",
                        "title": "", "desc": "", "site": "", "w": 0, "h": 0, "error": ""})
        for uri in images[:3]:                      # inline pictures from other Mumble clients: already received
            dec = richtext.decode_data_uri(uri)
            if dec:
                ext, raw = dec
                f = self.embeds.cache / f"inline_{hashlib.sha1(raw).hexdigest()[:20]}.{ext}"
                try:
                    f.write_bytes(raw)
                    from PIL import Image
                    with Image.open(f) as im:
                        w, h = im.size
                    if w * h > 40_000_000:
                        continue
                except Exception:
                    continue
                out.append({"url": "", "domain": "", "hint": "image", "state": "ready", "kind": "image",
                            "path": f.as_uri(), "thumb": "", "title": "", "desc": "", "site": "", "w": w, "h": h,
                            "error": ""})
        return out

    def _on_text(self, user: str, text: str, private: bool):
        parts = richtext.parse_html(text)
        plain = "".join(p[1] if p[0] == "text" else (p[2] if p[0] == "link" else "") for p in parts)
        lock, lock_name = "", ""
        token = crypto.KeyRing.find_token(plain)
        if token:
            clear, key = self.kr.decrypt_text(token)
            if clear is not None:
                parts, plain, lock, lock_name = [("text", clear)], clear, "ok", key.name
            else:
                parts, plain, lock = [("text", "")], self.t("crypto.locked_msg"), "locked"
        self._add_message(user, parts, False, private, plain, lock, lock_name)
        self._notify(user, plain, private)

    @pyqtSlot(str)
    def sendMessage(self, text: str):
        text = text.strip()
        if not text:
            return
        if not self.conn.is_connected:
            self.toast.emit(self.t("chat.not_connected"), "warn")
            return
        target = self._v["chatTargetSession"]
        to = target if target >= 0 else None
        key = self.kr.get(self.conn.engine.send_key_id)
        if key:
            prefix = self.config.get("crypto.prefix_text", "message is encrypted, this is not spam") \
                if self.config.get("crypto.prefix_on", True) else ""
            for chunk in crypto.split_text(text):
                token = self.kr.encrypt_text(key.id, chunk)
                self.conn.send_text(richtext.to_html(f"{prefix}\n{token}" if prefix else token), to)
        else:
            self.conn.send_text(richtext.to_html(text), to)
        self._add_message(self._v["username"] if target < 0 else f"{self._v['username']} → {self._v['chatTarget']}",
                          [("text", text)], True, target >= 0, text, "ok" if key else "", key.name if key else "")

    @pyqtSlot(int, str)
    def setChatTarget(self, session: int, name: str):
        self._set("chatTargetSession", session)
        self._set("chatTarget", name)

    def _notify(self, user: str, text: str, private: bool):
        mode = self.config.get("notify.chat", "all")
        me = self._v["username"]
        mentioned = bool(me) and re.search(rf"(?<!\w){re.escape(me)}(?!\w)", text, re.I) is not None
        wanted = mode == "all" or (mode == "mentions" and (private or mentioned))
        if not wanted:
            return
        away = not self._v["windowActive"] or self._v["page"] != "channel"
        if away:
            self._set("unread", self._v["unread"] + 1)
            if self.config.get("notify.tray", True) and self.tray and self.tray.isVisible():
                self.tray.showMessage(self.t("notify.private", user) if private else user, text[:200])
        if self.config.get("notify.sound", True):
            sounds.play(self.config, "message")

    @pyqtSlot()
    def markRead(self):
        self._set("unread", 0)

    def _on_sound(self, name: str):
        if name == "message":
            return                               # handled in _notify (respects notification settings)
        if name in ("join", "leave") and not self.config.get("notify.joinleave", True):
            return
        sounds.play(self.config, name)

    # ---------- embeds ----------

    @pyqtSlot(str, int, bool)
    def embedLoad(self, key: str, idx: int, trust: bool):
        i = self.chat.find("key", key)
        if i < 0:
            return
        embeds = [dict(e) for e in self.chat.rows()[i]["embeds"]]
        if not (0 <= idx < len(embeds)):
            return
        if trust:
            trusted = list(self.config.get("embed.trusted") or DEFAULT_TRUSTED)
            if embeds[idx]["domain"] not in trusted:
                trusted.append(embeds[idx]["domain"])
                self.config.set("embed.trusted", trusted)
                self._bump()
        embeds[idx].update(state="loading", error="")
        self.chat.update(i, {"embeds": embeds})
        self.embeds.fetch(key, idx, embeds[idx]["url"])

    @pyqtSlot(str, int)
    def embedHide(self, key: str, idx: int):
        self._patch_embed(key, idx, {"state": "hidden"})

    def _patch_embed(self, key: str, idx: int, patch: dict):
        i = self.chat.find("key", key)
        if i < 0:
            return
        embeds = [dict(e) for e in self.chat.rows()[i]["embeds"]]
        if 0 <= idx < len(embeds):
            embeds[idx].update(patch)
            self.chat.update(i, {"embeds": embeds})

    def _on_embed(self, key: str, idx: int, patch: dict):
        if patch.get("state") == "error":
            patch = dict(patch, error=self.t(patch.get("error", "embed.err_unknown")))
        self._patch_embed(key, idx, patch)
        self._set("cacheMb", round(self.embeds.size_mb(), 1))

    @pyqtSlot()
    def clearEmbedCache(self):
        self.embeds.clear()
        self._set("cacheMb", 0.0)

    # ---------- emoji packs ----------

    def _on_emoji_changed(self):
        self._set("packList", self.emoji.packs())
        self._set("emojiRev", self._v["emojiRev"] + 1)
        for i, row in enumerate(self.chat.rows()):       # history gets the new emoji too
            parts = self._raw.get(row["key"])
            if parts:
                tokens = richtext.tokenize(parts, self._resolve)[0]
                self.chat.update(i, {"tokens": tokens, "jumbo": richtext.is_jumbo(tokens)})

    @pyqtSlot(str, result="QVariantList")
    def emojiSearch(self, query: str):
        q = query.lower().strip(": ")
        return [e for e in self.emoji.names() if q in e["name"]][:200]

    @pyqtSlot(str, result=str)
    def importPack(self, path: str) -> str:
        ok, res = self.emoji.import_pack(QUrl(path).toLocalFile() if path.startswith("file:") else path)
        if ok:
            self.toast.emit(self.t("emoji.imported", res), "ok")
            return ""
        msg = res[6:] if res.startswith("error:") else self.t(res)
        self.toast.emit(msg, "error")
        return msg

    @pyqtSlot(str, int)
    def movePack(self, pack_id: str, delta: int):
        self.emoji.move(pack_id, delta)

    @pyqtSlot(str, bool)
    def setPackEnabled(self, pack_id: str, on: bool):
        self.emoji.set_enabled(pack_id, on)

    @pyqtSlot(str)
    def removePack(self, pack_id: str):
        self.emoji.remove(pack_id)

    @pyqtSlot()
    def openPacksFolder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.emoji.root)))

    # ---------- user / channel actions ----------

    @pyqtSlot(result="QVariantList")
    def channelList(self):
        return [{"id": c["id"], "name": c["name"] or "Root"} for c in self._channels]

    @pyqtSlot(int)
    def joinChannel(self, channel_id: int):
        self.conn.join_channel(channel_id)

    @pyqtSlot(int, int)
    def moveUser(self, session: int, channel_id: int):
        self.conn.move_user(session, channel_id)

    @pyqtSlot(int, str)
    def createChannel(self, parent: int, name: str):
        self.conn.create_channel(parent, name)

    @pyqtSlot(int, str)
    def renameChannel(self, channel_id: int, name: str):
        self.conn.rename_channel(channel_id, name)

    @pyqtSlot(int)
    def removeChannel(self, channel_id: int):
        self.conn.remove_channel(channel_id)

    @pyqtSlot(int, str)
    def kick(self, session: int, reason: str):
        self.conn.kick(session, reason)

    @pyqtSlot(int, bool)
    def serverMute(self, session: int, on: bool):
        self.conn.server_mute(session, on)

    @pyqtSlot(int, str)
    def banUser(self, session: int, reason: str):
        self.conn.ban(session, reason)

    @pyqtSlot()
    def loadBans(self):
        self.conn.query_bans()

    @pyqtSlot(int)
    def removeBan(self, idx: int):
        self.conn.remove_ban(idx)

    @pyqtSlot()
    def loadRegistered(self):
        self.conn.query_users()

    @pyqtSlot(int)
    def deleteRegistered(self, user_id: int):
        self.conn.delete_registered(user_id)

    def _on_admin_data(self, kind: str, rows: list):
        if kind == "bans":
            self.bans.set_rows([dict(r, idx=i, start=str(r["start"])[:10])
                                for i, r in enumerate(rows)])
        else:
            self.registered.set_rows([{"user_id": r["user_id"], "name": r["name"], "last_seen": r["last_seen"]}
                                      for r in rows if r["user_id"] != 0])

    @pyqtSlot()
    def backupServer(self):
        import shutil
        from mambo.core import server as srv
        db = srv.DIR / "murmur.sqlite"
        if not db.exists():
            self.toast.emit(self.t("server.backup_none"), "warn")
            return
        dest = srv.DIR / "backups"
        dest.mkdir(exist_ok=True)
        out = dest / f"murmur-{datetime.now():%Y%m%d-%H%M%S}.sqlite"
        shutil.copy2(db, out)
        self.toast.emit(self.t("server.backup_done", str(out)), "ok")

    @pyqtSlot()
    def registerSelf(self):
        self.conn.register_self()

    @pyqtSlot(str, result="QVariantMap")
    def userAudio(self, name: str):
        return self.conn.user_audio(name)

    @pyqtSlot(str, float)
    def setUserVolume(self, name: str, volume: float):
        self.conn.set_user_audio(name, volume=volume)
        self._rebuild()

    @pyqtSlot(str, bool)
    def setUserLocalMute(self, name: str, muted: bool):
        self.conn.set_user_audio(name, muted=muted)
        self._rebuild()

    @pyqtSlot()
    def toggleMute(self):
        self._set("muted", not self._v["muted"])
        self.conn.set_mute(self._v["muted"])
        self._sync_tray()
        sounds.play(self.config, "mute" if self._v["muted"] else "unmute")

    @pyqtSlot()
    def toggleDeafen(self):
        self._set("deafened", not self._v["deafened"])
        self.conn.set_deafen(self._v["deafened"])
        self._sync_tray()
        sounds.play(self.config, "mute" if self._v["deafened"] else "unmute")

    # ---------- local server ----------

    def _on_server_state(self, running: bool):
        self._set("localRunning", running)

    @pyqtSlot()
    def startServer(self):
        if not self.server.start():
            self.toast.emit(self.t("server.not_found"), "error")
        self._set("serverBinary", str(self.server.binary() or ""))

    @pyqtSlot()
    def stopServer(self):
        self.server.stop()
        self._set("localRunning", self.server.running)

    @pyqtSlot(result="QVariantList")
    def localIps(self):
        return self._local_ips()

    @pyqtSlot()
    def fetchExternalIp(self):
        def run():
            try:
                import requests
                ip = requests.get("https://api.ipify.org", timeout=6).text.strip()
            except Exception:
                ip = ""
            self._ipDone.emit(ip)
        threading.Thread(target=run, daemon=True).start()

    def _on_ip(self, ip: str):
        self._set("externalIp", ip)
        if not ip:
            self.toast.emit(self.t("server.ip_failed"), "warn")

    # ---------- favorites / browser ----------

    @pyqtSlot(str, str, int)
    def addFavorite(self, name: str, host: str, port: int):
        favs = [f for f in self.config.get("favorites") or [] if (f["host"], int(f["port"])) != (host, port)]
        favs.append({"name": name or host, "host": host, "port": port})
        self.config.set("favorites", favs)
        self.favorites.set_rows(favs)
        self.toast.emit(self.t("browser.added"), "ok")

    @pyqtSlot(str, int)
    def removeFavorite(self, host: str, port: int):
        favs = [f for f in self.config.get("favorites") or [] if (f["host"], int(f["port"])) != (host, port)]
        self.config.set("favorites", favs)
        self.favorites.set_rows(favs)

    @pyqtSlot()
    def loadBrowser(self):
        self._set("browserState", "loading")

        def run():
            try:
                self._browserDone.emit(publist.fetch(), "")
            except Exception as e:
                self._browserDone.emit([], str(e))
        threading.Thread(target=run, daemon=True).start()

    @pyqtSlot()
    def scanLan(self):
        if self._v["lanState"] == "loading":
            return
        self._set("lanState", "loading")
        extra = [("127.0.0.1", self.server.port, self.t("browser.lan_local"))] if self._v.get("localRunning") else []

        def run():
            try:
                self._lanDone.emit(lan.scan(extra=extra))
            except Exception as e:
                logger.warning("LAN scan failed: %s", e)
                self._lanDone.emit([])
        threading.Thread(target=run, daemon=True).start()

    def _on_lan(self, servers: list):
        self.lan.set_rows(servers)
        self._set("lanState", "ready")

    def _on_browser(self, servers: list, err: str):
        self.browser.set_rows(servers)
        self._set("browserState", "error" if err else "ready")

    # ---------- audio test ----------

    def _watch_devices(self):
        """Keep audioInputs/audioOutputs current: rescan (debounced) whenever Qt reports a device change."""
        self._scanning = self._rescan = False
        self._dev_timer = QTimer(self)
        self._dev_timer.setSingleShot(True)
        self._dev_timer.setInterval(700)             # plugging in a headset fires several events
        self._dev_timer.timeout.connect(self.refreshDevices)
        try:
            from PyQt6.QtMultimedia import QMediaDevices
            self._media_devices = QMediaDevices(self)
            self._media_devices.audioInputsChanged.connect(lambda: self._dev_timer.start())
            self._media_devices.audioOutputsChanged.connect(lambda: self._dev_timer.start())
        except Exception:
            logger.warning("QMediaDevices unavailable, polling audio devices")
            self._dev_poll = QTimer(self)
            self._dev_poll.timeout.connect(self.refreshDevices)
            self._dev_poll.start(5000)
        self.refreshDevices()

    @pyqtSlot()
    def refreshDevices(self):
        if self._scanning:
            self._rescan = True
            return
        self._scanning = True

        def run():
            from mambo.audio import devices
            self._devsDone.emit(devices.scan_fresh())
        threading.Thread(target=run, daemon=True).start()

    def _on_devices(self, found: dict):
        self._scanning = False
        self._set("audioInputs", found["inputs"])
        self._set("audioOutputs", found["outputs"])
        for key, names in (("audio.input_device", found["inputs"]), ("audio.output_device", found["outputs"])):
            cur = self.config.get(key)
            if cur and cur not in names:             # old format "Name (3)" -> "Name"
                from mambo.audio.devices import LEGACY
                plain = LEGACY.sub("", cur)
                if plain != cur and plain in names:
                    self.config.set(key, plain)
                    self._bump()
        if self._rescan:
            self._rescan = False
            self.refreshDevices()

    @pyqtSlot(bool)
    def micTest(self, on: bool):
        self._stop_monitor()
        if on:
            try:
                from mambo.audio.engine import LevelMonitor
                self._monitor = LevelMonitor(self.config.get("audio.input_device"), self.config.get("audio.input_volume", 1.0))
            except Exception as e:
                self.toast.emit(self.t("audio.test_failed", e), "error")
                return
        self._set("testing", on)

    def _stop_monitor(self):
        if self._monitor:
            try:
                self._monitor.stop()
            except Exception:
                pass
            self._monitor = None
        self._set("testing", False)

    @pyqtSlot()
    def speakerTest(self):
        try:
            from mambo.audio.engine import beep
            beep(self.config.get("audio.output_device"), self.config.get("audio.output_volume", 1.0))
        except Exception as e:
            self.toast.emit(self.t("audio.test_failed", e), "error")

    def _tick(self):
        if self._monitor:
            self._set("micLevel", self._monitor.level)
        elif self.conn.is_connected:
            self._set("micLevel", self.conn.engine.level)
            self._tick_n += 1
            if self._tick_n % 20 == 0:
                rtt, _ = self.conn.stats()
                self._set("rtt", rtt if rtt is not None else -1.0)
        elif self._v["micLevel"]:
            self._set("micLevel", 0.0)

    # ---------- encryption ----------

    def _load_keys(self):
        for entry in self.config.get("crypto.keys") or []:
            pw = self.passwords.get(f"key:{entry['id']}") if self.passwords.secure else None
            pw = pw or entry.get("pw")
            if pw:
                self.kr.add(entry["name"], pw, key_id=entry["id"])
        self._set("encryptOn", bool(self.config.get("crypto.on", False)))
        self._apply_crypto()

    def _apply_crypto(self):
        active = self.config.get("crypto.active", crypto.BUILTIN_ID)
        key = self.kr.get(active) or self.kr.get(crypto.BUILTIN_ID)
        self._set("sendKeyId", key.id)
        self._set("sendKeyName", key.name)
        self.conn.engine.send_key_id = key.id if self._v["encryptOn"] else None
        self._refresh_keys()
        self._apply_meme()

    def _refresh_keys(self):
        self._set("cryptoKeys", [{"id": k.id, "name": k.name, "builtin": k.builtin, "kid": k.kid.hex(),
                                  "active": k.id == self._v["sendKeyId"]} for k in self.kr.all()])

    def _apply_meme(self):
        from mambo.audio import sounds
        path = next(iter(sorted(CUSTOM_DIR.glob("noise.*"))), None) if CUSTOM_DIR.exists() else None
        self.conn.engine.meme = sounds.load_clip(path) if path and self.config.get("crypto.meme", False) else None
        self._set("memeFound", path is not None)

    @pyqtSlot()
    def toggleEncrypt(self):
        self._set("encryptOn", not self._v["encryptOn"])
        self.config.set("crypto.on", self._v["encryptOn"])
        self._apply_crypto()

    @pyqtSlot(str)
    def setSendKey(self, key_id: str):
        if self.kr.get(key_id):
            self.config.set("crypto.active", key_id)
            self._set("encryptOn", True)
            self.config.set("crypto.on", True)
            self._apply_crypto()

    @pyqtSlot(str, str, result=str)
    def addKey(self, name: str, passphrase: str) -> str:
        name, passphrase = name.strip(), passphrase.strip()
        err = self.t("crypto.err_empty") if not name or not passphrase else (
            self.t("crypto.err_name") if any(k.name.lower() == name.lower() for k in self.kr.all()) else "")
        if err:
            self.toast.emit(err, "error")
            return err
        key = self.kr.add(name, passphrase)
        entry = {"id": key.id, "name": name}
        if not (self.passwords.secure and self.passwords.set(f"key:{key.id}", passphrase)):
            entry["pw"] = passphrase
        self.config.set("crypto.keys", (self.config.get("crypto.keys") or []) + [entry])
        self._refresh_keys()
        return ""

    @pyqtSlot(str)
    def removeKey(self, key_id: str):
        self.kr.remove(key_id)
        self.passwords.delete(f"key:{key_id}")
        self.config.set("crypto.keys", [e for e in self.config.get("crypto.keys") or [] if e["id"] != key_id])
        if self.config.get("crypto.active") == key_id:
            self.config.set("crypto.active", crypto.BUILTIN_ID)
        self._apply_crypto()

    @pyqtSlot(str, result=str)
    def keyPassphrase(self, key_id: str) -> str:
        entry = next((e for e in self.config.get("crypto.keys") or [] if e["id"] == key_id), None)
        if not entry:
            return ""
        return (self.passwords.get(f"key:{key_id}") if self.passwords.secure else None) or entry.get("pw", "")

    @pyqtSlot(result=str)
    def generatePassphrase(self) -> str:
        return crypto.generate_passphrase()

    @pyqtSlot(str, result=int)
    def passphraseStrength(self, passphrase: str) -> int:
        return crypto.strength(passphrase)

    def _on_crypto_state(self, session: int, state: str, name: str):
        self._crypto_by_session[session] = state
        i = self.speakers.find("session", session)
        if i >= 0:
            self.speakers.update(i, {"crypto": state})

    # ---------- statistics ----------

    def _stats_tick(self):
        if not self.conn.is_connected:
            return
        me = next((u for u in self._users if u.get("me")), None)
        if not me:
            return
        others = [u for u in self._users if u["channel_id"] == me["channel_id"] and not u.get("me")]
        self.stats.tick(self._v["serverLabel"], self._v["channelName"], [u["name"] for u in others],
                        self.conn.engine._sending, any(u["session"] in self._talking for u in others),
                        bool(self.conn.engine.send_key_id))

    @pyqtSlot(int, result="QVariantMap")
    def statsSummary(self, days: int):
        return self.stats.summary(days)

    @pyqtSlot()
    def clearStats(self):
        self.stats.clear()
        self.toast.emit(self.t("stats.cleared"), "ok")

    @pyqtSlot(str, result=str)
    def emojiPath(self, name: str) -> str:
        return self.emoji.resolve(name)

    # ---------- achievements (framework only: list, state, grant) ----------

    def _refresh_ach(self):
        items = self.achievements.listing(self.loc.lang)
        self._set("achievementList", items)
        self._set("achievementsTotal", len(items))
        self._set("achievementsDone", sum(1 for i in items if i["unlocked"]))

    def _on_ach_unlocked(self, d: dict):
        name, desc = self.achievements.text(d, self.loc.lang)
        self.achievementUnlocked.emit(name, desc, d["icon"], d["rarity"])

    @pyqtSlot(str)
    def grantAchievement(self, ach_id: str):
        self.achievements.grant(ach_id)

    # ---------- easter egg ----------

    @staticmethod
    def _custom_file(stem: str):
        return next(iter(sorted(CUSTOM_DIR.glob(f"{stem}.*"))), None) if CUSTOM_DIR.exists() else None

    @pyqtSlot()
    def logoClicked(self):
        now = time.monotonic()
        if now - self._egg_last > 2.0:
            self._egg_clicks = 0
        self._egg_last = now
        self._egg_clicks += 1
        if self._egg_clicks >= 20:
            self._egg_clicks = 0
            on = not self.config.get("egg.on", False)
            self.config.set("egg.on", on)
            self._apply_egg(play=on)
            if on:
                self.achievements.grant("easter_egg")

    def _apply_egg(self, play: bool):
        on = bool(self.config.get("egg.on", False))
        img = self._custom_file("logo") if on else None
        snd = self._custom_file("sound") if on else None
        if on and not img:
            logger.warning("easter egg is on but custom/logo.* was not found")
        self._set("eggOn", on)
        self._set("eggImage", QUrl.fromLocalFile(str(img)).toString() if img else "")
        if play and on:
            if snd:
                sounds.play_clip(self.config, sounds.load_clip(snd))
            else:
                logger.warning("easter egg is on but custom/sound.* was not found")

    # ---------- updates ----------

    def _repo(self) -> str:
        return (self.config.get("updates.repo") or updater.DEFAULT_REPO or "").strip()

    def _token(self) -> str:
        return (self.passwords.get("updates:token") if self.passwords.secure else None) or self.config.get("updates.token", "") or ""

    @pyqtSlot(str)
    def setUpdateToken(self, token: str):
        token = token.strip()
        if token:
            if not (self.passwords.secure and self.passwords.set("updates:token", token)):
                self.config.set("updates.token", token)
        else:
            self.passwords.delete("updates:token")
            self.config.set("updates.token", "")
        self._set("updateTokenSet", bool(token))

    def _upd_tick(self):
        hours = float(self.config.get("updates.interval_h", 6))
        if self._repo() and time.time() - float(self.config.get("updates.last_check", 0)) >= hours * 3600:
            self._check(manual=False)

    @pyqtSlot()
    def checkUpdates(self):
        self._check(manual=True)

    def _check(self, manual: bool):
        if self._v["updateState"] in ("checking", "downloading"):
            return
        repo = self._repo()
        if not repo:
            if manual:
                self.toast.emit(self.t("update.err_no_repo"), "warn")
            return
        self._set("updateState", "checking")
        token, pre = self._token(), bool(self.config.get("updates.prerelease", False))

        def run():
            try:
                items, err = updater.fetch_versions(repo, token, pre), ""
            except updater.UpdateError as e:
                logger.info(f"update check: {e.key} {e.detail}")
                items, err = [], e.key
            except Exception:
                logger.exception("update check failed")
                items, err = [], "update.err_network"
            self._updChecked.emit(items, err, manual)
        threading.Thread(target=run, daemon=True).start()

    def _on_upd_checked(self, items: list, err: str, manual: bool):
        if self._v["updateState"] == "checking":
            self._set("updateState", "idle")
        self._set("updateChecked", time.time())
        self.config.set("updates.last_check", time.time())
        if err:
            self._set("updateErrorText", self.t(err))
            if manual:
                self.toast.emit(self.t(err), "error")
            return
        self._set("updateErrorText", "")
        self.config.set("updates.known", [i["version"] for i in items])
        newest = updater.newest_after(items, __version__)
        self._set("updateAvailable", newest["version"] if newest else "")
        if manual and not newest:
            self.toast.emit(self.t("update.up_to_date"), "ok")

    @pyqtSlot()
    def updateNow(self):
        """Check, download and stage the newest version (it is applied on the next start)."""
        if self._v["updateState"] in ("checking", "downloading"):
            return
        repo = self._repo()
        if not repo:
            self.toast.emit(self.t("update.err_no_repo"), "warn")
            return
        self._set("updateState", "checking")
        token, pre = self._token(), bool(self.config.get("updates.prerelease", False))

        def run():
            try:
                items = updater.fetch_versions(repo, token, pre)
                self._updChecked.emit(items, "", False)
                newest = updater.newest_after(items, __version__)
                if not newest:
                    self._updDone.emit("", "")
                    return
                self._updProgress.emit(0.0)
                info = updater.stage_download(newest, token, lambda p: self._updProgress.emit(p))
                self._updDone.emit(info["version"], "")
            except updater.UpdateError as e:
                logger.info(f"update: {e.key} {e.detail}")
                self._updDone.emit("", e.key)
            except Exception:
                logger.exception("update failed")
                self._updDone.emit("", "update.err_unknown")
        threading.Thread(target=run, daemon=True).start()

    def _on_upd_progress(self, p: float):
        self._set("updateState", "downloading")
        self._set("updateProgress", p)

    def _on_upd_done(self, version: str, err: str):
        self._set("updateProgress", -1.0)
        self._set("updateState", "idle")
        if err:
            self._set("updateErrorText", self.t(err))
            self.toast.emit(self.t(err), "error")
        elif version:
            self._set("updatePending", version)
            self.updateStaged.emit(version)
        else:
            self.toast.emit(self.t("update.up_to_date"), "ok")

    @pyqtSlot()
    def restartNow(self):
        self.restartRequested.emit()

    def _report_update_result(self):
        res = updater.take_result()
        if "applied" in res:
            self.toast.emit(self.t("update.applied", res["applied"]["from"], res["applied"]["to"]), "ok")
        if "error" in res:
            self.toast.emit(self.t(res["error"].get("error", "update.err_apply")), "error")

    def _known_versions(self) -> list:
        return self.config.get("updates.known") or []

    def _maybe_whats_new(self):
        """Once per update: remember the previous version and open the window if there is a changelog."""
        seen = self.config.get("updates.seen_version", "") or ""
        if seen == __version__:
            return
        self.config.set("updates.prev_version", seen)
        self.config.set("updates.seen_version", __version__)
        if updater.whats_new(updater.CHANGELOG_DIR, __version__, seen, self._known_versions(), self.loc.lang):
            QTimer.singleShot(700, self.showWhatsNew.emit)

    @pyqtSlot(str, result="QVariantMap")
    def whatsNew(self, version: str):
        return updater.whats_new(updater.CHANGELOG_DIR, __version__, self.config.get("updates.prev_version", "") or "",
                                 self._known_versions(), self.loc.lang, version)

    @pyqtSlot(result="QVariantList")
    def changelogList(self):
        return updater.changelog_index(updater.CHANGELOG_DIR, __version__, self.config.get("updates.prev_version", "") or "",
                                       self._known_versions(), self.loc.lang)

    # ---------- misc ----------

    @pyqtSlot(str)
    def copyText(self, text: str):
        QGuiApplication.clipboard().setText(text)
        self.toast.emit(self.t("common.copied"), "ok")

    @pyqtSlot(str)
    def openUrl(self, url: str):
        if url.startswith(("http://", "https://", "mumble://")):
            QDesktopServices.openUrl(QUrl(url))

    @pyqtSlot(str, result=str)
    def pickFile(self, flt: str) -> str:
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(None, "", "", flt)
        return path

    @pyqtSlot(result=str)
    def pickFolder(self) -> str:
        from PyQt6.QtWidgets import QFileDialog
        return QFileDialog.getExistingDirectory(None, "")

    @pyqtSlot(str, result=str)
    def pickExe(self, _title: str) -> str:
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(None, "", "", "Executable (*.exe);;All (*.*)")
        return path

    @pyqtSlot()
    def regenerateCert(self):
        security.ensure_client_cert(self._v["username"] or "Mambo user", force=True)
        self._set("certHash", security.client_cert_hash())
        self.toast.emit(self.t("security.cert_created"), "ok")

    @pyqtSlot(str)
    def forgetServer(self, hostport: str):
        pinned = dict(self.config.get("trusted_servers") or {})
        pinned.pop(hostport, None)
        self.config.set("trusted_servers", pinned)
        self._refresh_static()

    @pyqtSlot(result=str)
    def diagnostics(self) -> str:
        from mambo.core import server as srv
        lines = [f"Mambo {__version__}", f"Python {platform.python_version()} on {platform.platform()}",
                 f"Keyring: {self.passwords.secure}", f"Server binary: {srv.find_binary(self.config.get('server.binary'))}",
                 f"Packs: {[p['id'] for p in self.emoji.packs()]}", f"Language: {self.loc.lang}",
                 f"Connected: {self.conn.is_connected} ({self._v['serverLabel']})"]
        try:
            import sounddevice as sd
            lines.append(f"Audio: {sd.default.device}")
        except Exception as e:
            lines.append(f"Audio unavailable: {e}")
        try:
            lines += ["--- log tail ---"] + (security.HOME / "mambo.log").read_text(encoding="utf-8").splitlines()[-40:]
        except OSError:
            pass
        return "\n".join(lines)

    @pyqtSlot()
    def openLog(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(security.HOME / "mambo.log")))

    def _sync_tray(self):
        if self.tray:
            self.tray.set_state(self._v["muted"], self._v["deafened"])

    # model accessors for QML
    treeModel = pyqtProperty(QObject, lambda s: s.tree, constant=True)
    speakersModel = pyqtProperty(QObject, lambda s: s.speakers, constant=True)
    chatModel = pyqtProperty(QObject, lambda s: s.chat, constant=True)
    recentModel = pyqtProperty(QObject, lambda s: s.recents, constant=True)
    favoritesModel = pyqtProperty(QObject, lambda s: s.favorites, constant=True)
    browserModel = pyqtProperty(QObject, lambda s: s.browser, constant=True)
    lanModel = pyqtProperty(QObject, lambda s: s.lan, constant=True)
    bansModel = pyqtProperty(QObject, lambda s: s.bans, constant=True)
    registeredModel = pyqtProperty(QObject, lambda s: s.registered, constant=True)
