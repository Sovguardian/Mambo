"""Client-side emoji packs (~/.mambo/packs/<id>/ with images + optional pack.json).

Several packs can be active; their order is the priority (first wins a name conflict),
like Minecraft resource packs.
"""

import re
import json
import shutil
import zipfile
import logging
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)

ROOT = Path.home() / ".mambo" / "packs"
EXTS = {".png", ".gif", ".webp", ".jpg", ".jpeg"}
MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES = 3000, 2_000_000, 120_000_000
NAME_OK = re.compile(r"[^a-z0-9_+\-]")


def slug(text: str) -> str:
    return NAME_OK.sub("_", text.lower()).strip("_")[:32]


class EmojiPacks(QObject):
    changed = pyqtSignal()

    def __init__(self, config, root: Path | None = None, parent=None):
        super().__init__(parent)
        self.config = config
        self.root = root or ROOT
        self.root.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, str] = {}
        self._packs: list[dict] = []
        self.rescan()

    # --- reading ---

    def _read_pack(self, d: Path) -> dict | None:
        meta = {}
        for fn in ("pack.json", "manifest.json"):
            if (d / fn).exists():
                try:
                    meta = json.loads((d / fn).read_text(encoding="utf-8"))
                except Exception:
                    logger.warning(f"Bad manifest in {d}")
                break
        files = {}
        mapping = meta.get("emoji") if isinstance(meta.get("emoji"), dict) else None
        if mapping:
            for name, fname in mapping.items():
                f = d / str(fname)
                if f.suffix.lower() in EXTS and f.is_file() and d in f.resolve().parents:
                    files[slug(name)] = str(f)
        else:
            for f in sorted(d.iterdir()):
                if f.is_file() and f.suffix.lower() in EXTS and slug(f.stem):
                    files[slug(f.stem)] = str(f)
        if not files:
            return None
        return {"id": d.name, "name": str(meta.get("name") or d.name), "author": str(meta.get("author") or ""),
                "version": str(meta.get("version") or ""), "path": str(d), "files": files}

    def rescan(self):
        found = {}
        for d in sorted(self.root.iterdir()) if self.root.exists() else []:
            if d.is_dir():
                p = self._read_pack(d)
                if p:
                    found[p["id"]] = p
        order = [i for i in (self.config.get("emoji.order") or []) if i in found]
        order += [i for i in found if i not in order]
        disabled = set(self.config.get("emoji.disabled") or [])
        self._packs = [found[i] for i in order]
        self._index = {}
        seen: dict[str, str] = {}
        for p in self._packs:
            p["enabled"] = p["id"] not in disabled
            p["conflicts"] = 0
        for p in self._packs:
            if not p["enabled"]:
                continue
            for name, path in p["files"].items():
                if name in seen:
                    p["conflicts"] += 1           # shadowed by a higher-priority pack
                else:
                    seen[name] = p["id"]
                    self._index[name] = path
        self.changed.emit()

    def packs(self) -> list[dict]:
        return [{"id": p["id"], "name": p["name"], "author": p["author"], "version": p["version"],
                 "count": len(p["files"]), "enabled": p["enabled"], "conflicts": p["conflicts"],
                 "preview": [Path(v).as_uri() for v in list(p["files"].values())[:6]], "path": p["path"]}
                for p in self._packs]

    def resolve(self, name: str) -> str:
        path = self._index.get(name.lower())
        return Path(path).as_uri() if path else ""

    def names(self) -> list[dict]:
        return [{"name": n, "path": Path(p).as_uri()} for n, p in sorted(self._index.items())]

    # --- editing ---

    def _save_order(self):
        self.config.set("emoji.order", [p["id"] for p in self._packs])

    def move(self, pack_id: str, delta: int):
        ids = [p["id"] for p in self._packs]
        if pack_id in ids:
            i = ids.index(pack_id)
            j = max(0, min(len(ids) - 1, i + delta))
            ids.insert(j, ids.pop(i))
            self.config.set("emoji.order", ids)
            self.rescan()

    def set_enabled(self, pack_id: str, on: bool):
        dis = set(self.config.get("emoji.disabled") or [])
        (dis.discard if on else dis.add)(pack_id)
        self.config.set("emoji.disabled", sorted(dis))
        self.rescan()

    def remove(self, pack_id: str):
        d = self.root / pack_id
        if d.is_dir() and d.parent == self.root:
            shutil.rmtree(d, ignore_errors=True)
        self.rescan()

    def import_pack(self, src: str) -> tuple[bool, str]:
        """src: a .zip or a folder. Returns (ok, pack id | error key)."""
        p = Path(src)
        try:
            if p.is_dir():
                return self._import_dir(p)
            if p.suffix.lower() == ".zip":
                return self._import_zip(p)
        except Exception as e:
            logger.exception("Pack import failed")
            return False, f"error:{e}"
        return False, "emoji.err_format"

    def _import_zip(self, z: Path) -> tuple[bool, str]:
        tmp = self.root / f".import_{slug(z.stem) or 'pack'}"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        try:
            with zipfile.ZipFile(z) as zf:
                infos = [i for i in zf.infolist() if not i.is_dir()]
                if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
                    return False, "emoji.err_limits"
                for i in infos:
                    target = (tmp / i.filename).resolve()
                    if tmp.resolve() not in target.parents:       # zip-slip
                        return False, "emoji.err_unsafe"
                    ext = target.suffix.lower()
                    if (ext in EXTS or target.name in ("pack.json", "manifest.json")) and i.file_size <= MAX_FILE_BYTES:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with zf.open(i) as s, open(target, "wb") as d:
                            shutil.copyfileobj(s, d)
            # a single top-level folder inside the zip is common
            entries = [e for e in tmp.iterdir()]
            root = entries[0] if len(entries) == 1 and entries[0].is_dir() else tmp
            return self._finish(root, z.stem)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _import_dir(self, d: Path) -> tuple[bool, str]:
        files = [f for f in d.iterdir() if f.is_file()]
        if len(files) > MAX_FILES:
            return False, "emoji.err_limits"
        return self._finish(d, d.name)

    def _finish(self, src: Path, fallback_name: str) -> tuple[bool, str]:
        meta = {}
        for fn in ("pack.json", "manifest.json"):
            if (src / fn).exists():
                try:
                    meta = json.loads((src / fn).read_text(encoding="utf-8"))
                except Exception:
                    pass
        pid = slug(str(meta.get("id") or meta.get("name") or fallback_name)) or "pack"
        dest = self.root / pid
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True)
        n = 0
        for f in src.rglob("*") if meta.get("emoji") else src.iterdir():
            if f.is_file() and f.stat().st_size <= MAX_FILE_BYTES and (
                    f.suffix.lower() in EXTS or f.name in ("pack.json", "manifest.json")):
                rel = f.relative_to(src)
                (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dest / rel)
                n += f.suffix.lower() in EXTS
        if not n or not self._read_pack(dest):
            shutil.rmtree(dest, ignore_errors=True)
            return False, "emoji.err_empty"
        order = [i for i in (self.config.get("emoji.order") or []) if i != pid]
        self.config.set("emoji.order", [pid] + order)   # new packs go on top
        self.rescan()
        return True, pid

    # --- built-in starter pack (generated, so there is something to try) ---

    def ensure_starter(self):
        if any(self.root.iterdir()) or self.config.get("emoji.starter_done"):
            return
        try:
            self._make_starter()
        except Exception:
            logger.exception("Starter pack failed")
        self.config.set("emoji.starter_done", True)
        self.rescan()

    def _make_starter(self):
        from PIL import Image, ImageDraw, ImageFont
        d = self.root / "mambo-starter"
        d.mkdir(parents=True, exist_ok=True)
        S = 128

        def face(name, mouth, color=(255, 200, 40, 255)):
            im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            g = ImageDraw.Draw(im)
            g.ellipse((4, 4, S - 4, S - 4), fill=color, outline=(120, 80, 0, 255), width=4)
            g.ellipse((38, 40, 54, 62), fill=(40, 30, 10, 255))
            g.ellipse((74, 40, 90, 62), fill=(40, 30, 10, 255))
            mouth(g)
            im.save(d / f"{name}.png")

        face("smile", lambda g: g.arc((32, 52, 96, 100), 15, 165, fill=(40, 30, 10, 255), width=6))
        face("sad", lambda g: g.arc((32, 80, 96, 124), 195, 345, fill=(40, 30, 10, 255), width=6))
        face("wow", lambda g: g.ellipse((52, 78, 76, 108), fill=(40, 30, 10, 255)))
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        g.ellipse((10, 14, 70, 74), fill=(255, 59, 78, 255))
        g.ellipse((58, 14, 118, 74), fill=(255, 59, 78, 255))
        g.polygon([(12, 55), (116, 55), (64, 118)], fill=(255, 59, 78, 255))
        im.save(d / "heart.png")
        star = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        g = ImageDraw.Draw(star)
        import math
        pts = [(64 + (58 if i % 2 == 0 else 24) * math.sin(i * math.pi / 5),
                68 - (58 if i % 2 == 0 else 24) * math.cos(i * math.pi / 5)) for i in range(10)]
        g.polygon(pts, fill=(255, 214, 10, 255))
        star.save(d / "star.png")
        frames = [star.rotate(a, resample=Image.BICUBIC) for a in range(0, 360, 30)]
        frames[0].save(d / "spin.webp", save_all=True, append_images=frames[1:], duration=70, loop=0, lossless=True)
        wide = Image.new("RGBA", (S * 2, S), (0, 0, 0, 0))
        g = ImageDraw.Draw(wide)
        g.rounded_rectangle((4, 24, S * 2 - 4, S - 24), 14, fill=(255, 59, 78, 255))
        try:
            font = ImageFont.load_default(size=56)
        except TypeError:
            font = ImageFont.load_default()
        g.text((S, S // 2), "GG", fill="white", font=font, anchor="mm")
        wide.save(d / "gg.png")
        (d / "pack.json").write_text(json.dumps(
            {"name": "Mambo Starter", "author": "Mambo", "version": "1"}, ensure_ascii=False), encoding="utf-8")
