"""Localization: flat JSON files {key: text}. Built-in in mambo/locales, user files in ~/.mambo/locales."""

import json
import logging
from pathlib import Path

from PyQt6.QtCore import QLocale

logger = logging.getLogger(__name__)
BUILTIN = Path(__file__).resolve().parents[1] / "locales"
USER = Path.home() / ".mambo" / "locales"


class Localizer:
    def __init__(self, user_dir: Path | None = None):
        self.dirs = [BUILTIN, user_dir or USER]
        self.langs: dict[str, dict] = {}
        self.lang = "ru"
        self.reload()

    def reload(self):
        self.langs = {}
        for d in self.dirs:
            for f in sorted(d.glob("*.json")) if d.exists() else []:
                try:
                    self.langs[f.stem] = json.loads(f.read_text(encoding="utf-8"))
                except Exception as e:
                    logger.warning(f"Bad locale file {f}: {e}")

    def available(self) -> list[dict]:
        return [{"code": c, "name": d.get("_name", c)} for c, d in self.langs.items()]

    def default_code(self) -> str:
        sys_lang = QLocale.system().name().split("_")[0]
        return sys_lang if sys_lang in self.langs else ("ru" if "ru" in self.langs else "en")

    def set_lang(self, code: str | None):
        self.lang = code if code in self.langs else self.default_code()

    def t(self, key: str, *args) -> str:
        text = self.langs.get(self.lang, {}).get(key)
        if text is None:
            text = self.langs.get("en", {}).get(key, key)
        if args:
            try:
                return text.format(*args)
            except (IndexError, KeyError):
                return text
        return text
