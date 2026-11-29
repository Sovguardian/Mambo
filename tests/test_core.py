"""Portable unit tests (no server needed): pytest tests/"""

import io
import json
import re
import sys
import threading
import time
import zipfile
import http.server
import socketserver
from pathlib import Path

import pytest
from PIL import Image
from PyQt6.QtCore import QCoreApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mambo.config import Config                       # noqa: E402
from mambo.core import richtext                       # noqa: E402
from mambo.core.emoji import EmojiPacks               # noqa: E402
from mambo.core import embeds as emb                  # noqa: E402

app = QCoreApplication.instance() or QCoreApplication([])


# ---------- localization ----------

def used_keys() -> set[str]:
    keys = set()
    for f in (ROOT / "mambo" / "qml").glob("*.qml"):
        t = f.read_text(encoding="utf-8")
        keys |= set(re.findall(r'L\.t1?\("([^"]+)"', t))
        keys |= set(re.findall(r'(?:key|l): "([a-z]+\.[a-z_]+)"', t))
    for f in ("controller.py", "core/embeds.py", "core/emoji.py", "core/updater.py"):
        t = (ROOT / "mambo" / f).read_text(encoding="utf-8")
        keys |= set(re.findall(r'self\.t\("([^"]+)"', t))
        keys |= set(re.findall(r'"((?:emoji|embed|update)\.err_[a-z_]+)"', t))
    return {k for k in keys if not k.endswith("_")}          # "ach.r_" + rarity is built dynamically


@pytest.mark.parametrize("lang", ["ru", "en"])
def test_locale_covers_all_used_keys(lang):
    data = json.loads((ROOT / "mambo" / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
    assert not (used_keys() - set(data))


def test_locales_have_same_keys():
    ru = json.loads((ROOT / "mambo" / "locales" / "ru.json").read_text(encoding="utf-8"))
    en = json.loads((ROOT / "mambo" / "locales" / "en.json").read_text(encoding="utf-8"))
    assert set(ru) == set(en)


def test_qmldir_lists_every_component():
    d = ROOT / "mambo" / "qml"
    listed = set()
    for line in (d / "qmldir").read_text().splitlines():
        tok = line.split()
        listed.add(tok[1] if tok[0] == "singleton" else tok[0])
    for f in d.glob("*.qml"):
        assert f.stem in listed, f"{f.name} missing from qmldir (run tools_qmldir.py)"


# ---------- message parsing ----------

def test_tokenize_links_emoji_and_noise():
    resolve = lambda n: "/p/" + n if n == "smile" else ""
    parts = richtext.parse_html('hi :smile: <a href="http://a.b/x">l</a> see https://t.co/v-1, ok :nope: 10:30:45')
    tokens, links, _ = richtext.tokenize(parts, resolve)
    assert links == ["http://a.b/x", "https://t.co/v-1"]
    emoji = [t for t in tokens if t["t"] == "emoji"]
    assert [(e["name"], e["missing"]) for e in emoji] == [("smile", False), ("nope", True)]
    assert any(t.get("text") == "10:30:45" for t in tokens)          # clock times are not emoji


def test_jumbo_only_for_emoji_only_messages():
    resolve = lambda n: "/x"
    assert richtext.is_jumbo(richtext.tokenize(richtext.parse_html(":a1: :b2:"), resolve)[0])
    assert not richtext.is_jumbo(richtext.tokenize(richtext.parse_html("hi :a1:"), resolve)[0])


def test_outgoing_text_is_escaped():
    assert richtext.to_html("a<b>\nc") == "a&lt;b&gt;<br/>c"


# ---------- emoji packs ----------

def make_zip(path: Path, names, manifest=None):
    with zipfile.ZipFile(path, "w") as z:
        for n in names:
            buf = io.BytesIO()
            Image.new("RGBA", (20, 10), (0, 255, 0, 255)).save(buf, "PNG")
            z.writestr(f"inner/{n}.png", buf.getvalue())
        if manifest:
            z.writestr("inner/pack.json", json.dumps(manifest))


def test_pack_priority_conflicts_and_zip_slip(tmp_path):
    cfg = Config(tmp_path / "c.json")
    ep = EmojiPacks(cfg, tmp_path / "packs")
    make_zip(tmp_path / "a.zip", ["smile", "only_a"], {"name": "A"})
    make_zip(tmp_path / "b.zip", ["smile", "only_b"], {"name": "B"})
    assert ep.import_pack(str(tmp_path / "a.zip"))[0] and ep.import_pack(str(tmp_path / "b.zip"))[0]
    assert ep.packs()[0]["id"] == "b"                      # newest on top
    assert "/b/smile.png" in ep.resolve("smile")
    ep.move("b", 1)
    assert "/a/smile.png" in ep.resolve("smile")           # priority changed
    ep.set_enabled("a", False)
    assert "/b/smile.png" in ep.resolve("smile") and ep.resolve("only_a") == ""
    assert ep.resolve("missing") == ""
    with zipfile.ZipFile(tmp_path / "bad.zip", "w") as z:
        z.writestr("../../evil.png", b"x")
    assert ep.import_pack(str(tmp_path / "bad.zip")) == (False, "emoji.err_unsafe")
    assert not (tmp_path.parent / "evil.png").exists()


# ---------- embeds (local HTTP server) ----------

@pytest.fixture()
def http_server():
    png = io.BytesIO(); Image.new("RGB", (64, 32), (255, 0, 0)).save(png, "PNG")
    files = {"/a.png": png.getvalue(), "/big.gif": b"GIF89a" + b"\0" * 13_000_000,
             "/fake.png": b"<svg onload=alert(1)>" + b" " * 3000,
             "/page": b'<html><head><meta property="og:title" content="Card"><meta property="og:image" content="/a.png"></head></html>'}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = files.get(self.path)
            if body is None:
                self.send_response(404); self.end_headers(); return
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
            try:
                self.wfile.write(body)
            except OSError:
                pass

        def log_message(self, *a): pass

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


def fetch(em, url):
    got = {}
    em.patched.connect(lambda k, i, p: got.update(p))
    em.fetch("k", 0, url)
    end = time.time() + 15
    while not got and time.time() < end:
        app.processEvents(); time.sleep(0.02)
    return got


def test_embed_fetch_rules(tmp_path, http_server):
    allow = {"v": True}
    em = emb.EmbedManager(allow_private=lambda: allow["v"], cache_dir=tmp_path / "cache")
    base = f"http://127.0.0.1:{http_server}"
    r = fetch(em, base + "/a.png")
    assert r["state"] == "ready" and r["kind"] == "image" and (r["w"], r["h"]) == (64, 32)
    em2 = emb.EmbedManager(allow_private=lambda: True, cache_dir=tmp_path / "c2")
    assert fetch(em2, base + "/big.gif")["error"] == "embed.err_toobig"
    em3 = emb.EmbedManager(allow_private=lambda: True, cache_dir=tmp_path / "c3")
    assert fetch(em3, base + "/fake.png")["state"] == "error"                     # magic bytes, not extension
    em4 = emb.EmbedManager(allow_private=lambda: True, cache_dir=tmp_path / "c4")
    card = fetch(em4, base + "/page")
    assert card["kind"] == "card" and card["title"] == "Card" and card["thumb"]
    allow["v"] = False
    em5 = emb.EmbedManager(allow_private=lambda: False, cache_dir=tmp_path / "c5")
    assert fetch(em5, base + "/a.png")["error"] == "embed.err_blocked"            # loopback blocked
    em6 = emb.EmbedManager(allow_private=lambda: False, cache_dir=tmp_path / "c6")
    assert fetch(em6, "file:///etc/passwd")["error"] == "embed.err_blocked"
