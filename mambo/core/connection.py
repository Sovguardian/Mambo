"""
Connection layer — real Mumble via pymumble-rev.

UI talks only to ConnectionManager. The pymumble-rev client runs in its own thread;
Qt signals are emitted straight from it (Qt queues them to the main thread).
"""

from __future__ import annotations

import ssl
import time
import threading
import logging
import ipaddress
import weakref
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal

from mambo.audio.engine import AudioEngine
from mambo.core import crypto

logger = logging.getLogger(__name__)

_SINKS: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()   # pymumble Connection -> ConnectionManager
_RAW_INSTALLED = False


def _install_raw_handlers():
    """pymumble-rev ignores ban/registered-user lists; hook them (admin tools only)."""
    global _RAW_INSTALLED
    if _RAW_INSTALLED:
        return
    try:
        from pymumble_rev import connection as pc
        from pymumble_rev.messages import TcpType

        def make(kind):
            def handler(conn, msg, out):
                mgr = _SINKS.get(conn)
                if mgr:
                    mgr._on_raw(kind, msg)
            return handler
        for t in (TcpType.BanList, TcpType.UserList):
            pc._HANDLERS[t] = make(t.name)
        _RAW_INSTALLED = True
    except Exception:
        logger.exception("could not install raw handlers")


def _ip(raw: bytes) -> str:
    try:
        ip = ipaddress.ip_address(raw if len(raw) in (4, 16) else raw[-4:])
        return str(ip.ipv4_mapped or ip) if isinstance(ip, ipaddress.IPv6Address) else str(ip)
    except Exception:
        return raw.hex()


def _import_pymumble_rev():
    try:
        from pymumble_rev import ClientConfig, ThreadedClient, events
        from pymumble_rev.messages import pb
        from pymumble_rev.opus import Application
        return ClientConfig, ThreadedClient, events, Application, pb
    except ImportError as e:
        raise ImportError("pymumble-rev не установлен. Выполни: pip install pymumble-rev") from e


class ConnectionManager(QObject):
    """High-level connection API for the UI (main thread)."""

    connected = pyqtSignal(str)             # username
    disconnected = pyqtSignal()
    connection_lost = pyqtSignal()          # dropped without us asking (-> auto-reconnect)
    error = pyqtSignal(str)
    users_updated = pyqtSignal(list)        # list[dict]
    channels_updated = pyqtSignal(list)     # list[dict]
    text_message = pyqtSignal(str, str, bool)  # user, text, private
    user_talking = pyqtSignal(int, bool)    # session, talking
    my_channel = pyqtSignal(str)            # name of the channel we are in
    sound = pyqtSignal(str)                 # event sound name
    status = pyqtSignal(str)
    admin_data = pyqtSignal(str, list)      # 'bans' | 'users', rows
    crypto_state = pyqtSignal(int, str, str)   # session, 'ok'|'locked'|'plain', key name

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.keyring = crypto.KeyRing()
        self.engine = AudioEngine(config, on_talking=self.user_talking.emit, on_error=self.error.emit,
                                  keyring=self.keyring, on_crypto=self.crypto_state.emit)
        self._client = None
        self._thread: Optional[threading.Thread] = None
        self._connected = False
        self._params: dict | None = None
        self._user_closed = True
        self._ever_connected = False
        self._pb = None
        self._bans_raw: list = []

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def my_session(self):
        return self._client.state.session if self._client else None

    # --- connect / disconnect ---

    def connect_to(self, host: str, port: int = 64738, username: str = "MamboUser",
                   password: str = "", certfile: str | None = None, keyfile: str | None = None):
        self._params = dict(host=host, port=port, username=username, password=password,
                            certfile=certfile, keyfile=keyfile)
        self._ever_connected = False
        self._start()

    def reconnect(self):
        if self._params and not self._connected and self._user_closed is False:
            self._start()

    def _start(self):
        p = self._params
        logger.info(f"Connecting to {p['host']}:{p['port']} as {p['username']}")
        self._stop_thread()
        self._user_closed = False

        try:
            ClientConfig, ThreadedClient, events, Application, pb = _import_pymumble_rev()
        except ImportError as e:
            self.error.emit(str(e))
            return
        self._pb = pb
        self.status.emit(f"Connecting to {p['host']}:{p['port']}...")
        self.engine.reload()

        def run():
            client = None
            try:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                if p["certfile"]:
                    ctx.load_cert_chain(p["certfile"], p["keyfile"])

                client = ThreadedClient(
                    p["host"],
                    ClientConfig(username=p["username"], password=p["password"] or None),
                    port=p["port"],
                    ssl_context=ctx,
                    command_timeout=10.0,
                    receive_audio=True,
                    bitrate=self.config.get("audio.bitrate", 40000),
                    frame_ms=int(self.config.get("audio.frame_ms", 20)),
                    opus_application=Application.VOIP,
                )
                client.connect()
                _install_raw_handlers()
                _SINKS[client._client._conn] = self
                self._client = client
                self._connected = True
                self._ever_connected = True

                self.connected.emit(p["username"])
                self.status.emit(f"Connected as {p['username']}")
                self._sync_users()
                self._sync_channels()
                self._push_self_state()

                self.engine.start(client.state.session)
                client.play(self.engine)
                self._hook_voice_encryption(client)

                for event in client.events():
                    self._handle_event(event, events)
            except Exception as e:
                logger.exception("Connection error")
                self.error.emit(f"Connection error: {e}")
            finally:
                self.engine.stop()
                was_connected = self._connected
                self._connected = False
                self._client = None
                if client:
                    try:
                        client.close()
                    except Exception as e:
                        logger.warning(f"Error closing client: {e}")
                if was_connected:
                    self.disconnected.emit()
                self.status.emit("Disconnected")
                if not self._user_closed and self._ever_connected:
                    self.connection_lost.emit()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def _hook_voice_encryption(self, client):
        """Wrap the sender's transmit function: Opus frame -> encrypted frame (when a send key is chosen)."""
        sender = None
        for _ in range(50):
            sender = client.audio
            if sender:
                break
            time.sleep(0.02)
        if not sender:
            logger.warning("audio sender not available; voice encryption disabled")
            return
        original = sender._send
        engine, keyring = self.engine, self.keyring

        async def send(packet, frame_number, is_terminator, target):
            key_id = engine.send_key_id
            if packet and key_id:
                try:
                    packet = keyring.encrypt_voice(key_id, packet)
                except KeyError:
                    pass
            await original(packet, frame_number, is_terminator, target)
        sender._send = send

    def disconnect(self):
        self._user_closed = True
        self._stop_thread()

    def _stop_thread(self):
        client, thread = self._client, self._thread
        if client:
            try:
                client.close()  # ends client.events() -> thread cleans up
            except Exception as e:
                logger.warning(f"Error closing client: {e}")
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=3.0)
        self._thread = None

    # --- commands ---

    def _call(self, what: str, fn, *args, **kwargs):
        if not (self._client and self._connected):
            return
        try:
            fn(*args, **kwargs)
        except Exception as e:
            self.error.emit(f"{what} failed: {e}")

    def _raw(self, what: str, message):
        """Send a control message pymumble-rev has no helper for (admin actions)."""
        client = self._client

        async def go():
            client._client._conn._send(message)
            await client._client._flush()
        self._call(what, lambda: client._command(go()))

    def send_text(self, text: str, session: int | None = None):
        me = self._client.state.myself if self._client else None
        if not me:
            return
        if session is None:
            self._call("Send", self._client.send_text, text, channel_ids=[me.channel_id])
        else:
            self._call("Send", self._client.send_text, text, sessions=[session])

    def join_channel(self, channel_id: int):
        if self._client:
            self._call("Join channel", self._client.move, channel_id)

    def set_mute(self, muted: bool):
        self.engine.muted = muted
        self._push_self_state()

    def set_deafen(self, deafened: bool):
        self.engine.deafened = deafened
        self._push_self_state()

    def set_ptt(self, pressed: bool):
        self.engine.ptt = pressed

    def set_ptm(self, pressed: bool):
        self.engine.ptm = pressed

    def move_user(self, session: int, channel_id: int):
        self._raw("Move user", self._pb.UserState(session=session, channel_id=channel_id))

    def register_self(self):
        if self._client:
            self._raw("Register", self._pb.UserState(session=self._client.state.session, user_id=0))

    def _push_self_state(self):
        e = self.engine
        if self._client:
            # Mumble convention: deaf implies mute
            self._call("Mute", self._client.set_self_state,
                       self_mute=e.muted or e.deafened, self_deaf=e.deafened)

    # per-user (local) audio settings, remembered by name
    def set_user_audio(self, name: str, volume: float | None = None, muted: bool | None = None):
        saved = dict(self.config.get("user_audio") or {})
        cur = saved.get(name, {"volume": 1.0, "muted": False})
        if volume is not None:
            cur["volume"] = volume
        if muted is not None:
            cur["muted"] = muted
        saved[name] = cur
        self.config.set("user_audio", saved)
        if self._client:
            self._apply_user_audio()

    def user_audio(self, name: str) -> dict:
        return (self.config.get("user_audio") or {}).get(name, {"volume": 1.0, "muted": False})

    def _apply_user_audio(self):
        saved = self.config.get("user_audio") or {}
        gain, muted = {}, set()
        for u in self._client.state.users.values():
            s = saved.get(u.name)
            if s:
                gain[u.session] = s.get("volume", 1.0)
                if s.get("muted"):
                    muted.add(u.session)
        self.engine.user_gain, self.engine.user_muted = gain, muted

    # admin actions (server answers PermissionDenied if we lack rights)
    def create_channel(self, parent_id: int, name: str):
        self._raw("Create channel", self._pb.ChannelState(parent=parent_id, name=name))

    def rename_channel(self, channel_id: int, name: str):
        self._raw("Rename channel", self._pb.ChannelState(channel_id=channel_id, name=name))

    def remove_channel(self, channel_id: int):
        self._raw("Remove channel", self._pb.ChannelRemove(channel_id=channel_id))

    def kick(self, session: int, reason: str = ""):
        self._raw("Kick", self._pb.UserRemove(session=session, reason=reason))

    def server_mute(self, session: int, muted: bool):
        self._raw("Mute user", self._pb.UserState(session=session, mute=muted))

    def ban(self, session: int, reason: str = ""):
        self._raw("Ban", self._pb.UserRemove(session=session, reason=reason, ban=True))

    def query_bans(self):
        self._raw("Ban list", self._pb.BanList(query=True))

    def remove_ban(self, index: int):
        keep = [b for i, b in enumerate(self._bans_raw) if i != index]
        self._raw("Ban list", self._pb.BanList(bans=keep))
        self.query_bans()

    def query_users(self):
        self._raw("Registered users", self._pb.UserList())

    def delete_registered(self, user_id: int):
        self._raw("Registered users", self._pb.UserList(users=[self._pb.UserList.User(user_id=user_id)]))
        self.query_users()

    def _on_raw(self, kind: str, msg):
        if kind == "BanList":
            self._bans_raw = list(msg.bans)
            self.admin_data.emit("bans", [{"address": _ip(b.address), "mask": b.mask, "name": b.name, "reason": b.reason,
                                           "start": b.start, "duration": b.duration} for b in msg.bans])
        elif kind == "UserList":
            self.admin_data.emit("users", [{"user_id": u.user_id, "name": u.name, "last_seen": u.last_seen,
                                            "last_channel": u.last_channel} for u in msg.users])

    def stats(self):
        """(rtt ms | None, bitrate kbps | None)"""
        c = self._client
        if not c:
            return None, None
        rtt = c.rtt * 1000 if c.rtt is not None else None
        return rtt, (c.audio.bitrate / 1000 if c.audio else None)

    # --- events ---

    def _handle_event(self, event, ev):
        try:
            state = self._client.state
            me = state.myself
            if isinstance(event, ev.AudioReceived):
                self.engine.on_audio(event)
            elif isinstance(event, ev.TextMessage):
                user = state.users.get(event.actor)
                self.text_message.emit(user.name if user else "Server", event.message,
                                       bool(event.sessions))
                self.sound.emit("message")
            elif isinstance(event, (ev.UserJoined, ev.UserUpdated, ev.UserLeft)):
                self._user_sound(event, ev, me)
                self._sync_users()
                if isinstance(event, ev.UserLeft):
                    self.user_talking.emit(event.user.session, False)
            elif isinstance(event, (ev.ChannelCreated, ev.ChannelUpdated, ev.ChannelRemoved)):
                self._sync_channels()
            elif isinstance(event, ev.Rejected):
                self.error.emit(f"Сервер отклонил подключение: {event.reason or event.kind}")
            elif isinstance(event, ev.PermissionDenied):
                self.error.emit(f"Нет прав: {event.reason or event.kind}")
        except Exception:
            logger.exception(f"Error handling {type(event).__name__}")

    def _user_sound(self, event, ev, me):
        """join/leave sound when someone enters/leaves *our* channel."""
        if not me:
            return
        u = event.user
        if u.session == me.session:
            return
        if isinstance(event, ev.UserJoined) and u.channel_id == me.channel_id:
            self.sound.emit("join")
        elif isinstance(event, ev.UserLeft) and u.channel_id == me.channel_id:
            self.sound.emit("leave")
        elif isinstance(event, ev.UserUpdated) and "channel_id" in event.changed:
            if u.channel_id == me.channel_id:
                self.sound.emit("join")
            elif event.previous.channel_id == me.channel_id:
                self.sound.emit("leave")

    def _sync_users(self):
        state = self._client.state
        self._apply_user_audio()
        self.users_updated.emit([
            {
                "session": u.session,
                "me": u.session == state.session,
                "name": u.name,
                "muted": u.self_mute or u.mute,
                "srv_muted": u.mute,
                "deafened": u.self_deaf or u.deaf,
                "channel_id": u.channel_id,
            }
            for u in state.users.values()
        ])
        me = state.myself
        if me and me.channel_id in state.channels:
            self.my_channel.emit(state.channels[me.channel_id].name)

    def _sync_channels(self):
        self.channels_updated.emit([
            {"id": c.channel_id, "name": c.name, "position": c.position,
             "parent": -1 if c.parent is None else c.parent}
            for c in self._client.state.channels.values()
        ])
