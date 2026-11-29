"""Global hotkeys (pynput). Emits triggered(action, pressed) on the Qt thread.

Binding syntax: "v", "f1", "space", "ctrl+shift+m".
"""

import logging

from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)

MODS = {"ctrl", "shift", "alt", "cmd"}


def parse(text: str):
    parts = [p.strip().lower() for p in text.split("+") if p.strip()]
    if not parts:
        return None
    return frozenset(parts[:-1]), parts[-1]


def _name(key) -> str:
    vk = getattr(key, "vk", None)
    if vk and (48 <= vk <= 57 or 65 <= vk <= 90):  # also right with Ctrl held
        return chr(vk).lower()
    char = getattr(key, "char", None)
    if char:
        return char.lower()
    name = getattr(key, "name", "") or ""
    for suffix in ("_l", "_r", "_gr"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return {"cmd": "cmd", "esc": "esc"}.get(name, name)


class Hotkeys(QObject):
    triggered = pyqtSignal(str, bool)  # action, pressed

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bindings = {}
        self._held = set()
        self._active = set()
        self._listener = None

    def set_bindings(self, bindings: dict):
        """bindings: {'ptt': 'v', 'mute': 'ctrl+m', ...}; empty values are ignored."""
        self._bindings = {a: parse(k) for a, k in bindings.items() if k and parse(k)}

    def start(self):
        try:
            from pynput import keyboard
        except ImportError:
            logger.warning("pynput not installed, global hotkeys disabled")
            return
        self.stop()
        self._listener = keyboard.Listener(on_press=self._press, on_release=self._release)
        self._listener.daemon = True
        self._listener.start()

    def stop(self):
        if self._listener:
            self._listener.stop()
            self._listener = None
        self._held.clear()
        self._active.clear()

    def _press(self, key):
        n = _name(key)
        if n in MODS:
            self._held.add(n)
            return
        for action, (mods, k) in self._bindings.items():
            if k == n and mods == self._held and action not in self._active:
                self._active.add(action)
                self.triggered.emit(action, True)

    def _release(self, key):
        n = _name(key)
        if n in MODS:
            self._held.discard(n)
            return
        for action in list(self._active):
            if self._bindings.get(action, (None, None))[1] == n:
                self._active.discard(action)
                self.triggered.emit(action, False)
