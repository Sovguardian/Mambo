"""Link embeds. Nothing is fetched until the caller says so (consent/autoload is decided upstream).

Safety: http(s) only, no private/loopback addresses (re-checked on every redirect), limited ports,
size caps, file type decided by magic bytes (never by extension), pixel cap, no cookies.
"""

import json
import socket
import hashlib
import logging
import ipaddress
import threading
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, urljoin

import requests
from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)

CACHE = Path.home() / ".mambo" / "cache" / "embeds"
UA = "Mozilla/5.0 (compatible; Mambo link preview)"
CAPS = {"image": 12_000_000, "video": 40_000_000, "html": 512_000}
MAX_PIXELS = 40_000_000
PORTS = {80, 443, 8080, 8443}
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".apng"}
VID_EXT = {".mp4", ".webm", ".gifv"}
MEDIA_PAGES = ("tenor.com", "giphy.com", "imgur.com")      # pages whose preview *is* the media
DEFAULT_TRUSTED = ["tenor.com", "media.tenor.com", "giphy.com", "media.giphy.com", "i.giphy.com",
                   "imgur.com", "i.imgur.com", "cdn.discordapp.com", "media.discordapp.net",
                   "youtube.com", "youtu.be", "i.ytimg.com", "github.com", "githubusercontent.com",
                   "wikipedia.org", "upload.wikimedia.org"]


class EmbedError(Exception):
    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def sniff(head: bytes) -> str | None:
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] == b"ftyp":
        return "mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def kind_of(ext: str) -> str:
    return "video" if ext in ("mp4", "webm") else "image"


def domain_of(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def hint_for(url: str) -> str:
    ext = Path(urlparse(url).path).suffix.lower()
    return "image" if ext in IMG_EXT else "video" if ext in VID_EXT else "link"


def domain_matches(domain: str, patterns: list[str]) -> bool:
    return any(domain == p or domain.endswith("." + p) for p in patterns)


class _Meta(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            k = (a.get("property") or a.get("name") or "").lower()
            if k and a.get("content") and k not in self.meta:
                self.meta[k] = a["content"]
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and len(self.title) < 200:
            self.title += data


class EmbedManager(QObject):
    patched = pyqtSignal(str, int, dict)    # message key, embed index, patch

    def __init__(self, allow_private=lambda: False, cache_dir: Path | None = None, parent=None):
        super().__init__(parent)
        self.cache = cache_dir or CACHE
        self.cache.mkdir(parents=True, exist_ok=True)
        self.allow_private = allow_private
        self._pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="embed")

    # --- public ---

    def fetch(self, key: str, idx: int, url: str):
        self._pool.submit(self._run, key, idx, url)

    def purge(self, limit_mb: int):
        files = sorted((f for f in self.cache.iterdir() if f.is_file()), key=lambda f: f.stat().st_mtime)
        total = sum(f.stat().st_size for f in files)
        while files and total > limit_mb * 1_000_000:
            f = files.pop(0)
            total -= f.stat().st_size
            f.unlink(missing_ok=True)

    def clear(self):
        for f in self.cache.iterdir():
            if f.is_file():
                f.unlink(missing_ok=True)

    def size_mb(self) -> float:
        return sum(f.stat().st_size for f in self.cache.iterdir() if f.is_file()) / 1e6

    # --- worker ---

    def _run(self, key, idx, url):
        try:
            patch = self._resolve(url)
        except EmbedError as e:
            patch = {"state": "error", "error": e.key}
        except requests.RequestException as e:
            logger.info(f"embed fetch failed {url}: {e}")
            patch = {"state": "error", "error": "embed.err_network"}
        except Exception:
            logger.exception("embed failure")
            patch = {"state": "error", "error": "embed.err_unknown"}
        self.patched.emit(key, idx, patch)

    def _check(self, url: str):
        u = urlparse(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise EmbedError("embed.err_blocked")
        if self.allow_private():
            return
        port = u.port or (443 if u.scheme == "https" else 80)
        if port not in PORTS:
            raise EmbedError("embed.err_blocked")
        try:
            infos = socket.getaddrinfo(u.hostname, port, proto=socket.IPPROTO_TCP)
        except socket.gaierror:
            raise EmbedError("embed.err_network")
        for info in infos:
            if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
                raise EmbedError("embed.err_blocked")

    def _open(self, url: str):
        for _ in range(5):
            self._check(url)
            r = requests.get(url, stream=True, timeout=(5, 10), allow_redirects=False,
                             headers={"User-Agent": UA, "Accept": "*/*"})
            if r.status_code in (301, 302, 303, 307, 308):
                url = urljoin(url, r.headers.get("Location", ""))
                r.close()
                continue
            r.raise_for_status()
            return r, url
        raise EmbedError("embed.err_redirects")

    def _key(self, url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()[:40]

    def _resolve(self, url: str) -> dict:
        h = self._key(url)
        meta_f = self.cache / f"{h}.json"
        if meta_f.exists():
            try:
                meta = json.loads(meta_f.read_text(encoding="utf-8"))
                if not meta.get("path") or Path(meta["path"]).exists():
                    meta_f.touch()
                    return {"state": "ready", **self._uris(meta)}
            except Exception:
                pass
        r, final = self._open(url)
        try:
            it = r.iter_content(65536)
            head = next(it, b"")
            ext = sniff(head)
            if ext:
                meta = self._store_media(h, ext, head, it, r)
            elif b"<" in head[:2048].lower() or "html" in r.headers.get("content-type", ""):
                meta = self._card(url, final, head, it, r)
            else:
                raise EmbedError("embed.err_unsupported")
        finally:
            r.close()
        meta_f.write_text(json.dumps(meta), encoding="utf-8")
        return {"state": "ready", **self._uris(meta)}

    @staticmethod
    def _uris(meta: dict) -> dict:
        out = dict(meta)
        for k in ("path", "thumb"):
            if out.get(k):
                out[k] = Path(out[k]).as_uri()
        return out

    def _store_media(self, h: str, ext: str, head: bytes, it, r) -> dict:
        kind = kind_of(ext)
        cap = CAPS[kind]
        if int(r.headers.get("content-length") or 0) > cap:
            raise EmbedError("embed.err_toobig")
        tmp = self.cache / f"{h}.part"
        total = len(head)
        with open(tmp, "wb") as f:
            f.write(head)
            for chunk in it:
                total += len(chunk)
                if total > cap:
                    f.close()
                    tmp.unlink(missing_ok=True)
                    raise EmbedError("embed.err_toobig")
                f.write(chunk)
        dest = self.cache / f"{h}.{ext}"
        tmp.replace(dest)
        w = hgt = 0
        if kind == "image":
            from PIL import Image
            try:
                with Image.open(dest) as im:
                    w, hgt = im.size
                    if w * hgt > MAX_PIXELS:
                        dest.unlink(missing_ok=True)
                        raise EmbedError("embed.err_toobig")
                    if ext == "png" and b"acTL" in dest.read_bytes()[:4096]:   # APNG -> animated WebP
                        dest = self._apng_to_webp(im, dest)
            except EmbedError:
                raise
            except Exception:
                dest.unlink(missing_ok=True)
                raise EmbedError("embed.err_unsupported")
        return {"kind": kind, "path": str(dest), "w": w, "h": hgt}

    def _apng_to_webp(self, im, dest: Path) -> Path:
        from PIL import ImageSequence
        frames = [f.copy().convert("RGBA") for f in ImageSequence.Iterator(im)][:300]
        out = dest.with_suffix(".webp")
        durations = [f.info.get("duration", 80) for f in ImageSequence.Iterator(im)][:300]
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, lossless=True)
        dest.unlink(missing_ok=True)
        return out

    def _card(self, url: str, final: str, head: bytes, it, r) -> dict:
        body, total = bytearray(head), len(head)
        for chunk in it:
            body += chunk
            total += len(chunk)
            if total >= CAPS["html"]:
                break
        p = _Meta()
        p.feed(bytes(body).decode(r.encoding or "utf-8", "replace"))
        m = p.meta
        title = m.get("og:title") or m.get("twitter:title") or p.title.strip()
        desc = m.get("og:description") or m.get("twitter:description") or m.get("description") or ""
        site = m.get("og:site_name") or domain_of(final)
        image = m.get("og:image") or m.get("twitter:image") or ""
        video = m.get("og:video:secure_url") or m.get("og:video") or ""
        media_page = domain_matches(domain_of(final), list(MEDIA_PAGES))
        if media_page:
            # prefer an animated image, then a video file
            for cand in (image, video):
                if cand and Path(urlparse(cand).path).suffix.lower() in IMG_EXT | VID_EXT:
                    try:
                        return self._media_from(urljoin(final, cand))
                    except (EmbedError, requests.RequestException):
                        continue
        meta = {"kind": "card", "title": title[:200], "desc": desc[:300], "site": site[:80]}
        if image:
            try:
                thumb = self._media_from(urljoin(final, image))
                if thumb["kind"] == "image":
                    meta["thumb"] = thumb["path"]
            except (EmbedError, requests.RequestException):
                pass
        if not title and not desc and "thumb" not in meta:
            raise EmbedError("embed.err_unsupported")
        return meta

    def _media_from(self, url: str) -> dict:
        h = self._key(url)
        for f in self.cache.glob(f"{h}.*"):
            if f.suffix not in (".json", ".part"):
                w = hgt = 0
                return {"kind": kind_of(f.suffix[1:]), "path": str(f), "w": w, "h": hgt}
        r, _ = self._open(url)
        try:
            it = r.iter_content(65536)
            head = next(it, b"")
            ext = sniff(head)
            if not ext:
                raise EmbedError("embed.err_unsupported")
            return self._store_media(h, ext, head, it, r)
        finally:
            r.close()
