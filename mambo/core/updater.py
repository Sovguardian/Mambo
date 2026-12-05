"""Self-updater (GitHub Releases) and changelog helpers.

Deliberately free of Qt: main.py uses it before the interface exists.
Flow: fetch versions -> download -> stage (safe extract) -> apply on the next start (before any module is loaded,
so no file is locked) -> relaunch.  run.bat, mambo/custom/ and user data in ~/.mambo are never touched.
"""

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from html.parser import HTMLParser
from pathlib import Path

import requests

APP_ROOT = Path(__file__).resolve().parents[2]            # <root>/mambo/core/updater.py
HOME = Path.home() / ".mambo"
STAGE = HOME / "update" / "staged"
PENDING = HOME / "update" / "pending.json"
APPLIED = HOME / "update" / "last_applied.json"
ERROR = HOME / "update" / "last_error.json"
BACKUPS = HOME / "backups"
API_BASE = os.environ.get("MAMBO_GITHUB_API", "https://api.github.com")      # env override is for tests
DEFAULT_REPO = ""                                          # "owner/name": set here or in Settings > About
CHANGELOG_DIR = APP_ROOT / "changelogs"

PROTECTED_FILES = {"run.bat"}                              # cmd re-reads a running .bat by offset: never replace it
PROTECTED_DIRS = ("mambo/custom",)                         # the author's own files: only added, never overwritten/deleted
MANAGED_DIRS = ("mambo", "changelogs", "tests")            # stale files are removed here
SKIP_PARTS = {"__pycache__", ".git", ".venv", "venv", ".pytest_cache"}
MAX_DOWNLOAD = 300_000_000
KEEP_BACKUPS = 3


class UpdateError(Exception):
    """key is a localization key (update.err_*), detail is for the log."""

    def __init__(self, key: str, detail: str = ""):
        super().__init__(key)
        self.key, self.detail = key, detail


# ---------------------------------------------------------------- versions

_VER = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(?:[-.+]?([0-9A-Za-z][0-9A-Za-z.\-]*))?$")


def parse_version(text: str):
    m = _VER.match((text or "").strip())
    if not m:
        return None
    pre = m.group(4) or ""
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), 0 if pre else 1, pre   # a release outranks its pre-releases


def norm_version(text: str) -> str:
    m = _VER.match((text or "").strip())
    if not m:
        return ""
    base = f"{int(m.group(1))}.{int(m.group(2))}.{int(m.group(3) or 0)}"
    return base + (f"-{m.group(4)}" if m.group(4) else "")


def is_newer(a: str, b: str) -> bool:
    pa, pb = parse_version(a), parse_version(b)
    return bool(pa and pb and pa > pb)


def current_version() -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (APP_ROOT / "mambo" / "__init__.py").read_text(encoding="utf-8"))
    return m.group(1) if m else "0.0.0"


# ---------------------------------------------------------------- GitHub

def _headers(token: str = "") -> dict:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "Mambo-updater"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _get(url: str, token: str = ""):
    try:
        r = requests.get(url, headers=_headers(token), timeout=(4, 10))
    except requests.RequestException as e:
        raise UpdateError("update.err_network", str(e))
    if r.status_code == 404:
        raise UpdateError("update.err_repo", url)
    if r.status_code in (401, 403):
        limited = r.headers.get("X-RateLimit-Remaining") == "0"
        raise UpdateError("update.err_rate" if limited else "update.err_auth", r.text[:200])
    if r.status_code >= 400:
        raise UpdateError("update.err_network", f"HTTP {r.status_code}")
    return r.json()


def fetch_versions(repo: str, token: str = "", prerelease: bool = False) -> list[dict]:
    """Published versions, newest first: {version, tag, name, zip_url, asset}."""
    if not re.fullmatch(r"[\w.\-]+/[\w.\-]+", repo or ""):
        raise UpdateError("update.err_no_repo")
    items = []
    for rel in _get(f"{API_BASE}/repos/{repo}/releases?per_page=100", token):
        v = norm_version(rel.get("tag_name", ""))
        if not v or rel.get("draft") or (rel.get("prerelease") and not prerelease):
            continue
        zips = [a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".zip")]
        zips.sort(key=lambda a: "mambo" not in a["name"].lower())
        if zips:
            url, asset = zips[0]["url"], True
        else:
            url, asset = rel.get("zipball_url") or f"{API_BASE}/repos/{repo}/zipball/{rel['tag_name']}", False
        items.append({"version": v, "tag": rel["tag_name"], "name": rel.get("name") or rel["tag_name"], "zip_url": url, "asset": asset})
    if not items:                                           # no releases: fall back to plain tags
        for tag in _get(f"{API_BASE}/repos/{repo}/tags?per_page=100", token):
            v = norm_version(tag.get("name", ""))
            if v and (prerelease or "-" not in v):
                items.append({"version": v, "tag": tag["name"], "name": tag["name"],
                              "zip_url": tag.get("zipball_url") or f"{API_BASE}/repos/{repo}/zipball/{tag['name']}", "asset": False})
    items.sort(key=lambda i: parse_version(i["version"]), reverse=True)
    return items


def newest_after(items: list[dict], current: str) -> dict | None:
    return items[0] if items and is_newer(items[0]["version"], current) else None


def download(item: dict, token: str, dest: Path, progress=None) -> Path:
    headers = _headers(token)
    if item.get("asset"):
        headers["Accept"] = "application/octet-stream"
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with requests.get(item["zip_url"], headers=headers, stream=True, timeout=(5, 30), allow_redirects=True) as r:
            if r.status_code in (401, 403, 404):
                raise UpdateError("update.err_auth" if token or r.status_code != 404 else "update.err_repo", f"HTTP {r.status_code}")
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0)
            if total > MAX_DOWNLOAD:
                raise UpdateError("update.err_toobig")
            done = 0
            with open(dest, "wb") as f:
                for chunk in r.iter_content(262144):
                    done += len(chunk)
                    if done > MAX_DOWNLOAD:
                        raise UpdateError("update.err_toobig")
                    f.write(chunk)
                    if progress and total:
                        progress(done / total)
    except requests.RequestException as e:
        raise UpdateError("update.err_network", str(e))
    if progress:
        progress(1.0)
    return dest


# ---------------------------------------------------------------- staging / applying

def find_root(base: Path) -> Path | None:
    for depth in (0, 1, 2):
        for p in [base] if depth == 0 else [q for q in base.glob("/".join(["*"] * depth)) if q.is_dir()]:
            if (p / "main.py").exists() and (p / "mambo" / "__init__.py").exists():
                return p
    return None


def stage(zip_path: Path, expected_version: str = "") -> dict:
    """Validate and safely extract the archive; record it as pending. Nothing in the app folder changes yet."""
    if not zipfile.is_zipfile(zip_path):
        raise UpdateError("update.err_zip")
    shutil.rmtree(STAGE, ignore_errors=True)
    STAGE.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None:
            raise UpdateError("update.err_zip")
        base = STAGE.resolve()
        for info in z.infolist():
            target = (STAGE / info.filename).resolve()
            if base not in target.parents and target != base:
                shutil.rmtree(STAGE, ignore_errors=True)
                raise UpdateError("update.err_unsafe", info.filename)
        z.extractall(STAGE)
    root = find_root(STAGE)
    if not root:
        shutil.rmtree(STAGE, ignore_errors=True)
        raise UpdateError("update.err_layout")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (root / "mambo" / "__init__.py").read_text(encoding="utf-8"))
    version = norm_version(m.group(1)) if m else norm_version(expected_version)
    info = {"version": version, "root": str(root), "created": time.time()}
    PENDING.parent.mkdir(parents=True, exist_ok=True)
    PENDING.write_text(json.dumps(info), encoding="utf-8")
    return info


def _files(root: Path):
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if p.is_file() and not (set(rel.parts) & SKIP_PARTS) and p.suffix != ".pyc":
            yield rel.as_posix(), p


def make_backup(app_root: Path, version: str) -> Path:
    BACKUPS.mkdir(parents=True, exist_ok=True)
    out = BACKUPS / f"app-{version}-{time.strftime('%Y%m%d-%H%M%S')}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, p in _files(app_root):
            z.write(p, rel)
    for old in sorted(BACKUPS.glob("app-*.zip"), key=lambda f: f.stat().st_mtime)[:-KEEP_BACKUPS]:
        old.unlink(missing_ok=True)
    return out


def _in_protected(rel: str) -> bool:
    return any(rel == d or rel.startswith(d + "/") for d in PROTECTED_DIRS)


def _copy_tree(src_root: Path, app_root: Path):
    new = dict(_files(src_root))
    for rel, p in new.items():
        if rel in PROTECTED_FILES:
            continue
        dest = app_root / rel
        if _in_protected(rel) and dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    for d in MANAGED_DIRS:                                  # remove files the new version no longer has
        base = app_root / d
        if not base.is_dir():
            continue
        for rel, p in list(_files(app_root)):
            if rel.startswith(d + "/") and rel not in new and not _in_protected(rel) and rel not in PROTECTED_FILES:
                p.unlink(missing_ok=True)
        for sub in sorted((q for q in base.rglob("*") if q.is_dir()), reverse=True):
            if not any(sub.iterdir()) and sub.name != "custom":
                sub.rmdir()


def apply_pending(app_root: Path | None = None) -> dict | None:
    """Apply a staged update. Backs the app up first and restores it if copying fails half-way."""
    app_root = app_root or APP_ROOT
    if not PENDING.exists():
        return None
    info = json.loads(PENDING.read_text(encoding="utf-8"))
    root = Path(info["root"])
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (app_root / "mambo" / "__init__.py").read_text(encoding="utf-8"))
    old_version = norm_version(m.group(1)) if m else "0.0.0"
    if not root.is_dir():
        PENDING.unlink(missing_ok=True)
        return None
    backup = make_backup(app_root, old_version)
    try:
        _copy_tree(root, app_root)
    except Exception as e:
        with zipfile.ZipFile(backup) as z:
            z.extractall(app_root)
        raise UpdateError("update.err_apply", str(e))
    finally:
        shutil.rmtree(STAGE, ignore_errors=True)
        PENDING.unlink(missing_ok=True)
    result = {"from": old_version, "to": info["version"], "backup": str(backup), "ts": time.time()}
    APPLIED.write_text(json.dumps(result), encoding="utf-8")
    return result


def stage_download(item: dict, token: str, progress=None) -> dict:
    """Download + stage in one go (used by both the startup path and the 'update now' button)."""
    tmp = HOME / "update" / "download.zip"
    try:
        download(item, token, tmp, progress)
        return stage(tmp, item["version"])
    finally:
        tmp.unlink(missing_ok=True)


# ---------------------------------------------------------------- dependencies

def ensure_requirements(app_root: Path | None = None, log=print) -> bool:
    """Run pip only when requirements.txt changed since the last successful install."""
    req = (app_root or APP_ROOT) / "requirements.txt"
    if not req.exists():
        return True
    digest = hashlib.sha256(req.read_bytes()).hexdigest()
    marker = HOME / ".deps_hash"
    if marker.exists() and marker.read_text().strip() == digest:
        return True
    failed = HOME / ".deps_failed"
    if failed.exists() and time.time() - failed.stat().st_mtime < 6 * 3600:
        return False                                        # offline / broken index: do not retry on every launch
    log("Mambo: installing dependencies...")
    try:
        code = subprocess.call([sys.executable, "-m", "pip", "install", "-r", str(req)])
    except OSError as e:
        log(f"Mambo: pip failed: {e}")
        return False
    HOME.mkdir(parents=True, exist_ok=True)
    if code == 0:
        marker.write_text(digest)
        failed.unlink(missing_ok=True)
        return True
    failed.write_text(str(time.time()))
    log("Mambo: dependency installation failed; continuing anyway")
    return False


# ---------------------------------------------------------------- start-up path (called from main.py, before the app loads)

def _cfg(path: str, default=None):
    node = None
    try:
        node = json.loads((HOME / "config.json").read_text(encoding="utf-8"))
        for part in path.split("."):
            node = node[part]
        return node
    except Exception:
        return default


def saved_token() -> str:
    try:
        import keyring
        t = keyring.get_password("Mambo", "updates:token")
        if t:
            return t
    except Exception:
        pass
    return _cfg("updates.token", "") or ""


def preflight(log=print) -> bool:
    """Apply a staged update / update automatically, then fix dependencies. True = restart the process."""
    relaunched = bool(os.environ.get("MAMBO_RELAUNCHED"))
    applied = None
    try:
        applied = apply_pending()
    except Exception as e:
        _record_error(e)
        log(f"Mambo: could not apply the update: {e}")
    if not applied and not relaunched and _cfg("updates.auto", False):
        repo = _cfg("updates.repo", "") or DEFAULT_REPO
        if repo:
            try:
                newest = newest_after(fetch_versions(repo, saved_token(), bool(_cfg("updates.prerelease", False))), current_version())
                if newest:
                    log(f"Mambo: updating to {newest['version']}...")
                    stage_download(newest, saved_token(), lambda p: print(f"\r  {int(p * 100)}%", end="", flush=True))
                    print()
                    applied = apply_pending()
            except Exception as e:
                _record_error(e)
                log(f"Mambo: update skipped: {e}")
    ensure_requirements(log=log)
    if applied:
        log(f"Mambo: updated {applied['from']} -> {applied['to']}")
    return bool(applied)


def _record_error(e: Exception):
    try:
        ERROR.parent.mkdir(parents=True, exist_ok=True)
        ERROR.write_text(json.dumps({"error": getattr(e, "key", "update.err_apply"), "detail": str(e), "ts": time.time()}), encoding="utf-8")
    except OSError:
        pass


def relaunch(wait: bool = True):
    """Start a fresh process of the app (with a clean module state)."""
    env = dict(os.environ, MAMBO_RELAUNCHED="1")
    from mambo.core import console
    args = [console.gui_python(), str(APP_ROOT / "main.py"), *sys.argv[1:]]
    if wait:
        sys.exit(subprocess.call(args, env=env))
    subprocess.Popen(args, env=dict(env, MAMBO_RESTART="1"), cwd=str(APP_ROOT))


# ---------------------------------------------------------------- changelogs

_CL_NAME = re.compile(r"^(v?\d+\.\d+(?:\.\d+)?(?:-[0-9A-Za-z.]+)?)(?:\.([a-z]{2,3}))?\.html?$", re.I)
_IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def list_changelogs(folder: Path = CHANGELOG_DIR) -> list[dict]:
    """[{version, langs: {'' | 'ru' | 'en': Path}, banner: Path | None}], newest first."""
    found: dict[str, dict] = {}
    if folder.is_dir():
        for f in folder.iterdir():
            m = _CL_NAME.match(f.name)
            if m and f.is_file():
                v = norm_version(m.group(1))
                e = found.setdefault(v, {"version": v, "langs": {}, "banner": None})
                e["langs"][(m.group(2) or "").lower()] = f
        for f in folder.iterdir():
            if f.is_file() and f.suffix.lower() in _IMG_EXT:
                v = norm_version(f.stem)
                if v in found:
                    found[v]["banner"] = f
    return sorted(found.values(), key=lambda e: parse_version(e["version"]), reverse=True)


def pick_latest(entries: list[dict], current: str) -> dict | None:
    """The newest changelog that is not newer than the running version (else simply the newest)."""
    for e in entries:
        if not is_newer(e["version"], current):
            return e
    return entries[0] if entries else None


_ALLOWED = {"b", "strong", "i", "em", "u", "s", "strike", "del", "h1", "h2", "h3", "h4", "p", "br", "hr", "ul", "ol", "li",
            "a", "img", "font", "span", "code", "tt", "blockquote"}
_DROP_CONTENT = {"script", "style", "iframe", "object", "embed", "head", "title"}
_COLOR = re.compile(r"^(#[0-9a-fA-F]{3,8}|[a-zA-Z]{3,20})$")
_STYLE_OK = {"color", "font-size", "font-weight", "font-style", "text-decoration"}


class _Sanitizer(HTMLParser):
    def __init__(self, base: Path):
        super().__init__(convert_charrefs=True)
        self.base, self.out, self.skip = base, [], 0

    def handle_starttag(self, tag, attrs, selfclose=False):
        if tag in _DROP_CONTENT:
            self.skip += 1
            return
        if self.skip or tag not in _ALLOWED:
            return
        a = dict(attrs)
        extra = ""
        if tag == "a":
            href = (a.get("href") or "").strip()
            if re.match(r"^(https?|mumble)://", href, re.I):
                extra = f' href="{html.escape(href, quote=True)}"'
        elif tag == "img":
            src = (a.get("src") or "").strip()
            p = (self.base / src).resolve() if src and not re.match(r"^[a-z]+:", src, re.I) else None
            if not p or self.base.resolve() not in p.parents or not p.is_file() or p.suffix.lower() not in _IMG_EXT:
                return                                       # remote or foreign images are dropped
            extra = f' src="{p.as_uri()}"'
            for k in ("width", "height"):
                if (a.get(k) or "").isdigit():
                    extra += f' {k}="{int(a[k])}"'
        elif tag == "font":
            if _COLOR.match(a.get("color") or ""):
                extra += f' color="{a["color"]}"'
            if (a.get("size") or "") in list("1234567"):
                extra += f' size="{a["size"]}"'
        elif tag == "span":
            ok = []
            for part in (a.get("style") or "").split(";"):
                k, _, v = part.partition(":")
                k, v = k.strip().lower(), v.strip()
                if k in _STYLE_OK and re.match(r"^[#\w.\- %]+$", v):
                    ok.append(f"{k}:{v}")
            if ok:
                extra = f' style="{";".join(ok)}"'
        self.out.append(f"<{tag}{extra}{' /' if tag in ('br', 'hr', 'img') else ''}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs, True)

    def handle_endtag(self, tag):
        if tag in _DROP_CONTENT:
            self.skip = max(0, self.skip - 1)
        elif not self.skip and tag in _ALLOWED and tag not in ("br", "hr", "img"):
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data))


def sanitize(raw: str, base: Path) -> str:
    s = _Sanitizer(base)
    s.feed(raw)
    s.close()
    return "".join(s.out)


def title_of(markup: str, fallback: str) -> str:
    m = re.search(r"<h[1-4][^>]*>(.*?)</h[1-4]>", markup, re.I | re.S)
    text = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
    return html.unescape(text) or fallback


def read_changelog(entry: dict, lang: str) -> dict:
    """-> {version, html (sanitized), title, banner (file uri or '')}. A broken/missing banner simply yields ''."""
    path = entry["langs"].get(lang) or entry["langs"].get("") or entry["langs"].get("ru") or next(iter(entry["langs"].values()))
    raw = path.read_text(encoding="utf-8", errors="replace")
    body = sanitize(raw, path.parent)
    banner = ""
    b = entry.get("banner")
    if b:
        try:
            from PIL import Image
            with Image.open(b) as im:
                im.verify()
            banner = b.resolve().as_uri()
        except Exception:
            banner = ""
    return {"version": entry["version"], "html": body, "title": title_of(body, f"v{entry['version']}"), "banner": banner}


def skipped_versions(previous: str, current: str, known: list[str], folder: list[str]) -> list[str]:
    """Versions strictly between the previous and the current one: from GitHub's list, else from the changelog folder."""
    pp, pc = parse_version(previous), parse_version(current)
    if not pp or not pc:
        return []
    pool = known or folder
    out = {norm_version(v) for v in pool if parse_version(v) and pp < parse_version(v) < pc}
    return sorted(out, key=parse_version)


def whats_new(folder: Path, current: str, previous: str, known: list[str], lang: str, version: str = "") -> dict:
    """Payload for the 'What's new' window: one changelog + how many versions were skipped. {} if there is nothing to show."""
    entries = list_changelogs(folder)
    if version:
        entry = next((e for e in entries if e["version"] == norm_version(version)), None)
    else:
        entry = pick_latest(entries, current)
    if not entry:
        return {}
    data = read_changelog(entry, lang)
    skipped = skipped_versions(previous, current, known, [e["version"] for e in entries])
    data.update({"skipped": len(skipped), "skipped_list": skipped, "is_current": entry["version"] == norm_version(current)})
    return data


def changelog_index(folder: Path, current: str, previous: str, known: list[str], lang: str) -> list[dict]:
    entries = list_changelogs(folder)
    skipped = set(skipped_versions(previous, current, known, [e["version"] for e in entries]))
    return [{"version": e["version"], "title": read_changelog(e, lang)["title"], "is_current": e["version"] == norm_version(current),
             "skipped": e["version"] in skipped} for e in entries]


def pending_version() -> str:
    try:
        return json.loads(PENDING.read_text(encoding="utf-8")).get("version", "")
    except Exception:
        return ""


def take_result() -> dict:
    """What happened during the last start-up update (shown once as a toast)."""
    out = {}
    for name, f in (("applied", APPLIED), ("error", ERROR)):
        try:
            out[name] = json.loads(f.read_text(encoding="utf-8"))
            f.unlink(missing_ok=True)
        except Exception:
            pass
    return out
