"""Updater tests against a mock GitHub (no network): pytest tests/test_updater.py"""

import io
import json
import sys
import threading
import zipfile
import http.server
import socketserver
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mambo.core import updater as up  # noqa: E402


# ---------- helpers ----------

def make_release_zip(version: str, top="o-r-abc123/") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(top + "main.py", "print('new main')\n")
        z.writestr(top + "run.bat", "echo NEW BAT\n")
        z.writestr(top + "requirements.txt", "requests\n")
        z.writestr(top + "mambo/__init__.py", f'__version__ = "{version}"\n')
        z.writestr(top + "mambo/core/new.py", "NEW = 1\n")
        z.writestr(top + "mambo/custom/logo.png", "repo logo")
        z.writestr(top + "changelogs/0.6.0.html", "<h1>New</h1>")
        z.writestr(top + "tests/t.py", "x = 1\n")
    return buf.getvalue()


@pytest.fixture()
def github(tmp_path, monkeypatch):
    seen = {"auth": [], "accept": []}
    zip_bytes = make_release_zip("0.6.0")

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen["auth"].append((self.path, self.headers.get("Authorization")))
            seen["accept"].append((self.path, self.headers.get("Accept")))
            base = f"http://127.0.0.1:{self.server.server_address[1]}"
            if self.path.startswith("/repos/o/r/releases"):
                rel = [
                    {"tag_name": "v0.6.0", "name": "Six", "draft": False, "prerelease": False,
                     "assets": [{"name": "mambo-0.6.0.zip", "url": base + "/assets/1"}], "zipball_url": base + "/zip/v0.6.0"},
                    {"tag_name": "v0.5.0", "draft": False, "prerelease": False, "assets": [], "zipball_url": base + "/zip/v0.5.0"},
                    {"tag_name": "v0.7.0", "draft": True, "prerelease": False, "assets": [], "zipball_url": base + "/zip/v0.7.0"},
                    {"tag_name": "v0.8.0-rc1", "draft": False, "prerelease": True, "assets": [], "zipball_url": base + "/zip/x"},
                    {"tag_name": "nightly", "draft": False, "prerelease": False, "assets": []},
                ]
                return self._json(rel)
            if self.path.startswith("/repos/t/r/releases"):
                return self._json([])
            if self.path.startswith("/repos/t/r/tags"):
                return self._json([{"name": "v1.1.0", "zipball_url": base + "/zip/v1.1.0"}, {"name": "v1.0.0", "zipball_url": base + "/zip/v1.0.0"}])
            if self.path.startswith("/repos/limited/r"):
                self.send_response(403); self.send_header("X-RateLimit-Remaining", "0"); self.end_headers(); return
            if self.path.startswith("/repos/private/r"):
                if self.headers.get("Authorization") != "Bearer secret":
                    self.send_response(404); self.end_headers(); return
                return self._json([])
            if self.path in ("/assets/1", "/zip/v0.6.0"):
                self.send_response(200); self.send_header("Content-Length", str(len(zip_bytes))); self.end_headers(); self.wfile.write(zip_bytes); return
            if self.path == "/zip/evil":
                evil = io.BytesIO()
                with zipfile.ZipFile(evil, "w") as z:
                    z.writestr("../../evil.txt", "x")
                self.send_response(200); self.end_headers(); self.wfile.write(evil.getvalue()); return
            self.send_response(404); self.end_headers()

        def _json(self, obj):
            body = json.dumps(obj).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def log_message(self, *a): pass

    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    home = tmp_path / "home"
    monkeypatch.setattr(up, "API_BASE", f"http://127.0.0.1:{srv.server_address[1]}")
    monkeypatch.setattr(up, "HOME", home)
    monkeypatch.setattr(up, "STAGE", home / "update" / "staged")
    monkeypatch.setattr(up, "PENDING", home / "update" / "pending.json")
    monkeypatch.setattr(up, "APPLIED", home / "update" / "last_applied.json")
    monkeypatch.setattr(up, "ERROR", home / "update" / "last_error.json")
    monkeypatch.setattr(up, "BACKUPS", home / "backups")
    yield seen
    srv.shutdown()


def make_app(root: Path):
    (root / "mambo" / "custom").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "main.py").write_text("print('old main')\n")
    (root / "run.bat").write_text("echo OLD BAT\n")
    (root / "user_notes.txt").write_text("mine")
    (root / "mambo" / "__init__.py").write_text('__version__ = "0.4.0-dev"\n')
    (root / "mambo" / "old_module.py").write_text("OLD = 1\n")
    (root / "mambo" / "custom" / "logo.png").write_text("my logo")
    (root / "mambo" / "custom" / "sound.mp3").write_text("my sound")
    (root / "tests" / "old_test.py").write_text("old\n")
    (root / "mambo" / "__pycache__").mkdir()
    (root / "mambo" / "__pycache__" / "x.pyc").write_text("c")
    return root


# ---------- versions ----------

def test_version_ordering():
    assert up.is_newer("0.5.0", "0.4.0-dev") and up.is_newer("0.4.0", "0.4.0-dev") and not up.is_newer("0.4.0-dev", "0.4.0")
    assert up.is_newer("v0.10.0", "0.9.9") and not up.is_newer("0.5", "0.5.0") and up.norm_version("v1.2") == "1.2.0"
    assert up.parse_version("nightly") is None and up.norm_version("v1.2.3-rc.1") == "1.2.3-rc.1"


# ---------- GitHub ----------

def test_fetch_versions_filters_and_sorts(github):
    items = up.fetch_versions("o/r")
    assert [i["version"] for i in items] == ["0.6.0", "0.5.0"]          # draft, prerelease and 'nightly' are skipped
    assert items[0]["asset"] and items[0]["zip_url"].endswith("/assets/1") and not items[1]["asset"]
    assert [i["version"] for i in up.fetch_versions("o/r", prerelease=True)][0] == "0.8.0-rc1"
    assert up.newest_after(items, "0.4.0-dev")["version"] == "0.6.0" and up.newest_after(items, "0.6.0") is None


def test_tags_fallback_and_errors(github):
    assert [i["version"] for i in up.fetch_versions("t/r")] == ["1.1.0", "1.0.0"]
    for repo, key in (("nope/x", "update.err_repo"), ("limited/r", "update.err_rate"), ("", "update.err_no_repo"), ("bad repo", "update.err_no_repo")):
        with pytest.raises(up.UpdateError) as e:
            up.fetch_versions(repo)
        assert e.value.key == key


def test_private_repo_needs_token_and_is_sent(github):
    with pytest.raises(up.UpdateError) as e:
        up.fetch_versions("private/r")
    assert e.value.key == "update.err_repo"
    assert up.fetch_versions("private/r", token="secret") == []
    assert any(a == "Bearer secret" for p, a in github["auth"] if p.startswith("/repos/private"))


# ---------- download / stage / apply ----------

def test_full_update_cycle_preserves_user_files(github, tmp_path):
    app = make_app(tmp_path / "app")
    item = up.fetch_versions("o/r")[0]
    progress = []
    info = up.stage_download(item, "", progress.append)
    assert info["version"] == "0.6.0" and progress and progress[-1] == 1.0
    assert any(p == "/assets/1" and a == "application/octet-stream" for p, a in github["accept"])
    assert (app / "main.py").read_text().startswith("print('old")        # nothing changed before apply()
    res = up.apply_pending(app)
    assert res["from"] == "0.4.0-dev" and res["to"] == "0.6.0"
    assert "new main" in (app / "main.py").read_text() and (app / "mambo" / "core" / "new.py").exists()
    assert not (app / "mambo" / "old_module.py").exists() and not (app / "tests" / "old_test.py").exists()   # stale files gone
    assert (app / "run.bat").read_text() == "echo OLD BAT\n"                                              # never replaced
    assert (app / "user_notes.txt").read_text() == "mine"
    assert (app / "mambo" / "custom" / "logo.png").read_text() == "my logo"                              # not overwritten
    assert (app / "mambo" / "custom" / "sound.mp3").exists()
    assert (app / "changelogs" / "0.6.0.html").exists()
    with zipfile.ZipFile(res["backup"]) as z:
        assert "mambo/old_module.py" in z.namelist() and "run.bat" in z.namelist()
    assert not up.PENDING.exists() and not up.STAGE.exists() and up.APPLIED.exists()
    assert up.apply_pending(app) is None


def test_failed_apply_restores_the_backup(github, tmp_path, monkeypatch):
    app = make_app(tmp_path / "app")
    up.stage_download(up.fetch_versions("o/r")[0], "")
    calls = {"n": 0}
    real = up.shutil.copy2

    def flaky(src, dst, *a, **k):
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError("disk full")
        return real(src, dst, *a, **k)
    monkeypatch.setattr(up.shutil, "copy2", flaky)
    with pytest.raises(up.UpdateError) as e:
        up.apply_pending(app)
    assert e.value.key == "update.err_apply"
    assert "old main" in (app / "main.py").read_text() and (app / "mambo" / "old_module.py").exists()
    assert not up.PENDING.exists()


def test_unsafe_and_broken_archives_are_rejected(github, tmp_path):
    with pytest.raises(up.UpdateError) as e:
        up.stage_download({"zip_url": up.API_BASE + "/zip/evil", "asset": False, "version": "9.9.9"}, "")
    assert e.value.key == "update.err_unsafe" and not (tmp_path / "evil.txt").exists()
    bad = tmp_path / "bad.zip"; bad.write_bytes(b"not a zip")
    with pytest.raises(up.UpdateError) as e:
        up.stage(bad)
    assert e.value.key == "update.err_zip"
    only = tmp_path / "only.zip"
    with zipfile.ZipFile(only, "w") as z:
        z.writestr("readme.txt", "x")
    with pytest.raises(up.UpdateError) as e:
        up.stage(only)
    assert e.value.key == "update.err_layout"


def test_preflight_auto_update_and_loop_guard(github, tmp_path, monkeypatch):
    app = make_app(tmp_path / "app")
    monkeypatch.setattr(up, "APP_ROOT", app)
    monkeypatch.setattr(up, "ensure_requirements", lambda *a, **k: True)
    up.HOME.mkdir(parents=True, exist_ok=True)
    (up.HOME / "config.json").write_text(json.dumps({"updates": {"auto": False, "repo": "o/r"}}))
    assert up.preflight(log=lambda *a: None) is False                      # auto-update off: nothing happens
    (up.HOME / "config.json").write_text(json.dumps({"updates": {"auto": True, "repo": "o/r"}}))
    monkeypatch.setenv("MAMBO_RELAUNCHED", "1")
    assert up.preflight(log=lambda *a: None) is False                      # just relaunched: no second update check
    monkeypatch.delenv("MAMBO_RELAUNCHED")
    assert up.preflight(log=lambda *a: None) is True
    assert up.current_version() == "0.6.0"
    assert up.preflight(log=lambda *a: None) is False                      # already current


def test_requirements_pip_runs_only_when_changed(tmp_path, monkeypatch):
    monkeypatch.setattr(up, "HOME", tmp_path / "h")
    (tmp_path / "requirements.txt").write_text("requests\n")
    calls = []
    monkeypatch.setattr(up.subprocess, "call", lambda args, **k: calls.append(args) or 0)
    assert up.ensure_requirements(tmp_path, log=lambda *a: None) and len(calls) == 1
    assert up.ensure_requirements(tmp_path, log=lambda *a: None) and len(calls) == 1
    (tmp_path / "requirements.txt").write_text("requests\nscipy\n")
    up.ensure_requirements(tmp_path, log=lambda *a: None)
    assert len(calls) == 2


# ---------- changelogs ----------

def test_changelog_listing_picking_and_languages(tmp_path):
    d = tmp_path / "changelogs"; d.mkdir()
    for n, body in (("0.4.0.html", "<h1>Four</h1>"), ("0.5.0.html", "<h1>Пять</h1>"), ("0.5.0.en.html", "<h1>Five</h1>"),
                    ("v0.6.0.html", "<h2>Six</h2>"), ("notes.txt", "x"), ("0.7.0-beta.html", "<h1>Beta</h1>")):
        (d / n).write_text(body, encoding="utf-8")
    entries = up.list_changelogs(d)
    assert [e["version"] for e in entries] == ["0.7.0-beta", "0.6.0", "0.5.0", "0.4.0"]
    assert up.pick_latest(entries, "0.6.0")["version"] == "0.6.0"          # newest that is not newer than the running version
    assert up.pick_latest(entries, "0.5.5")["version"] == "0.5.0"
    assert up.pick_latest(entries, "0.1.0")["version"] == "0.7.0-beta"
    five = next(e for e in entries if e["version"] == "0.5.0")
    assert up.read_changelog(five, "en")["title"] == "Five" and up.read_changelog(five, "ru")["title"] == "Пять"
    assert up.read_changelog(five, "de")["title"] == "Пять"                # falls back to the default file
    assert up.read_changelog(entries[1], "en")["title"] == "Six"           # only one language available
    assert up.pick_latest([], "1.0.0") is None


def test_banner_present_missing_and_broken(tmp_path):
    from PIL import Image
    d = tmp_path / "c"; d.mkdir()
    (d / "0.5.0.html").write_text("<h1>a</h1>"); (d / "0.6.0.html").write_text("<h1>b</h1>"); (d / "0.7.0.html").write_text("<h1>c</h1>")
    Image.new("RGB", (40, 10)).save(d / "0.5.0.png")
    (d / "0.6.0.jpg").write_bytes(b"garbage, not an image")
    by = {e["version"]: e for e in up.list_changelogs(d)}
    assert up.read_changelog(by["0.5.0"], "ru")["banner"].startswith("file://")
    assert up.read_changelog(by["0.6.0"], "ru")["banner"] == ""            # broken file -> as if there were no banner
    assert up.read_changelog(by["0.7.0"], "ru")["banner"] == ""            # missing -> same


def test_sanitizer_keeps_formatting_and_strips_danger(tmp_path):
    from PIL import Image
    Image.new("RGB", (4, 4)).save(tmp_path / "pic.png")
    raw = ('<h1>Title</h1><p><b>bold</b> <i>it</i> <font color="#ff0000">red</font> <span style="color:#0f0;position:absolute">g</span></p>'
           '<script>alert(1)</script><style>p{}</style><iframe src="http://x"></iframe>'
           '<a href="javascript:alert(1)">bad</a> <a href="https://github.com/x">ok</a>'
           '<img src="pic.png" width="50"><img src="http://evil/x.png"><img src="../secret.png"><ul><li>one</li></ul><div onclick="x()">plain</div>')
    out = up.sanitize(raw, tmp_path)
    assert "<b>bold</b>" in out and "<i>it</i>" in out and 'color="#ff0000"' in out and "color:#0f0" in out
    assert "script" not in out and "alert" not in out and "iframe" not in out and "javascript" not in out and "onclick" not in out
    assert "position" not in out and "evil" not in out and "secret" not in out
    assert 'href="https://github.com/x"' in out and out.count("<img") == 1 and "pic.png" in out and "<li>one</li>" in out
    assert "plain" in out and "<div" not in out


def test_skipped_versions_from_github_or_folder():
    gh = ["0.7.0", "0.6.0", "0.5.0", "0.4.0", "0.3.0"]
    assert up.skipped_versions("0.4.0", "0.7.0", gh, []) == ["0.5.0", "0.6.0"]
    assert up.skipped_versions("0.4.0", "0.7.0", [], ["0.4.0", "0.6.0", "0.7.0"]) == ["0.6.0"]       # GitHub unreachable
    assert up.skipped_versions("", "0.7.0", gh, []) == [] and up.skipped_versions("0.6.0", "0.7.0", gh, []) == []
    assert up.skipped_versions("0.4.0-dev", "0.5.0", ["0.4.0", "0.5.0"], []) == ["0.4.0"]
