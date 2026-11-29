"""Achievements framework: definitions from JSON, unlocked state on disk, grant(id). No condition engine (yet).

Definition (mambo/data/achievements.json):
  {"id": "night_owl", "name": {"ru": "Сова", "en": "Night owl"}, "desc": {"ru": "...", "en": "..."},
   "icon": "dark_mode", "rarity": "rare", "hidden": false}
`name`/`desc` may also be a plain string. Unknown keys (e.g. a future "when") are ignored.
"""

import json
import logging
import time
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)
DEFS = Path(__file__).resolve().parents[1] / "data" / "achievements.json"
STATE = Path.home() / ".mambo" / "achievements_state.json"
RARITIES = ("common", "rare", "epic", "legendary")


def _pick(value, lang: str) -> str:
    if isinstance(value, dict):
        return str(value.get(lang) or value.get("en") or next(iter(value.values()), ""))
    return str(value or "")


class Achievements(QObject):
    unlocked = pyqtSignal(dict)       # a definition that was just granted
    changed = pyqtSignal()

    def __init__(self, defs_path: Path | None = None, state_path: Path | None = None, parent=None):
        super().__init__(parent)
        self.defs_path = defs_path or DEFS
        self.state_path = state_path or STATE
        self.defs: list[dict] = []
        self.state: dict[str, float] = {}
        self.reload()

    def reload(self):
        self.defs = []
        try:
            raw = json.loads(self.defs_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raw = []
        except Exception as e:
            logger.warning(f"bad achievements file: {e}")
            raw = []
        seen = set()
        for d in raw if isinstance(raw, list) else []:
            if not isinstance(d, dict) or not d.get("id") or d["id"] in seen or not d.get("name"):
                continue
            seen.add(d["id"])
            self.defs.append({"id": str(d["id"]), "name": d["name"], "desc": d.get("desc", ""), "icon": str(d.get("icon") or "emoji_events"),
                              "rarity": d.get("rarity") if d.get("rarity") in RARITIES else "common", "hidden": bool(d.get("hidden", False))})
        try:
            self.state = {k: float(v) for k, v in json.loads(self.state_path.read_text(encoding="utf-8")).items()}
        except Exception:
            self.state = {}
        self.changed.emit()

    def _save(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(self.state), encoding="utf-8")

    def grant(self, ach_id: str) -> bool:
        d = next((d for d in self.defs if d["id"] == ach_id), None)
        if not d or ach_id in self.state:
            return False
        self.state[ach_id] = time.time()
        self._save()
        self.unlocked.emit(d)
        self.changed.emit()
        return True

    def reset(self):
        self.state = {}
        self._save()
        self.changed.emit()

    def listing(self, lang: str) -> list[dict]:
        out = []
        for d in self.defs:
            got = d["id"] in self.state
            hide = d["hidden"] and not got
            out.append({"id": d["id"], "name": "???" if hide else _pick(d["name"], lang), "desc": "" if hide else _pick(d["desc"], lang),
                        "icon": "help" if hide else d["icon"], "rarity": d["rarity"], "hidden": hide, "unlocked": got,
                        "date": time.strftime("%Y-%m-%d", time.localtime(self.state[d["id"]])) if got else ""})
        return out

    def text(self, d: dict, lang: str) -> tuple[str, str]:
        return _pick(d["name"], lang), _pick(d["desc"], lang)
