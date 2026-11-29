"""Configuration management for Mambo."""

from pathlib import Path
import json
from typing import Any


class Config:
    def __init__(self, path: Path | None = None):
        if path is None:
            self.path = Path.home() / ".mambo" / "config.json"
        else:
            self.path = path

        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = {}
        self.load()

    def load(self):
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}
        else:
            self._data = self.defaults()
            self.save()

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def defaults(self) -> dict[str, Any]:
        return {
            "theme": "valorant",
            "accent": "#ff4655",
            "window": {
                "width": 1280,
                "height": 800,
                "maximized": False,
            },
            "audio": {
                "input_device": None,
                "output_device": None,
                "input_volume": 1.0,
                "output_volume": 1.0,
                "ptt_key": "v",
                "vad_enabled": False,
                "vad_threshold": 0.015,
                "noise_suppression": True,
                "noise_suppression_level": 3,
                "echo_cancellation": False,
                "agc": False,
                "bitrate": 40000,
                "sample_rate": 48000,
                "frame_ms": 20,
            },
            "hotkeys": {
                "ptt": "v",
                "mute": "ctrl+shift+m",
                "deafen": "ctrl+shift+d",
                "disconnect": None,
            },
            "favorites": [],
            "last_server": None,
            "server": {
                "port": 64738,
                "name": "Mambo",
                "password": "",
                "welcome": "Welcome to Mambo!",
                "max_users": 20,
                "autostart": False,
            },
            "ui": {
                "show_member_list": True,
                "sounds": True,
                "close_to_tray": False,
                "auto_reconnect": True,
                "autoconnect": False,
            },
        }

    def get(self, key: str, default=None):
        keys = key.split(".")
        data = self._data
        for k in keys:
            if isinstance(data, dict) and k in data:
                data = data[k]
            else:
                return default
        return data

    def set(self, key: str, value):
        keys = key.split(".")
        data = self._data
        for k in keys[:-1]:
            if k not in data or not isinstance(data[k], dict):
                data[k] = {}
            data = data[k]
        data[keys[-1]] = value
        self.save()
