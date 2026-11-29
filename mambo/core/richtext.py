"""Chat message parsing: Mumble HTML -> plain text + links + inline images -> tokens for QML."""

import re
import html
import base64
from html.parser import HTMLParser

URL_RE = re.compile(r"https?://[^\s<>\"']+")
EMOJI_RE = re.compile(r":([A-Za-z0-9_+\-]{2,32}):")
TRAIL = ".,;:!?)]}»\"'"


class _Strip(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[tuple] = []   # ("text", s) | ("link", href, label) | ("img", data_uri) | ("nl",)
        self._href = None
        self._label = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("br",):
            self.parts.append(("nl",))
        elif tag == "a" and a.get("href"):
            self._href, self._label = a["href"], ""
        elif tag == "img" and (a.get("src") or "").startswith("data:image/"):
            self.parts.append(("img", a["src"]))

    def handle_endtag(self, tag):
        if tag in ("p", "div"):
            self.parts.append(("nl",))
        elif tag == "a" and self._href:
            self.parts.append(("link", self._href, self._label.strip() or self._href))
            self._href = None

    def handle_data(self, data):
        if self._href is not None:
            self._label += data
        else:
            self.parts.append(("text", data))


def parse_html(src: str) -> list[tuple]:
    p = _Strip()
    try:
        p.feed(src)
        p.close()
    except Exception:
        return [("text", html.unescape(re.sub(r"<[^>]+>", "", src)))]
    return p.parts


def decode_data_uri(uri: str, max_bytes: int = 512_000) -> tuple[str, bytes] | None:
    m = re.match(r"data:image/(png|jpeg|jpg|gif|webp);base64,(.*)", uri, re.S)
    if not m:
        return None
    try:
        raw = base64.b64decode(m.group(2), validate=False)
    except Exception:
        return None
    return (m.group(1), raw) if len(raw) <= max_bytes else None


def _split_words(text: str):
    for m in re.finditer(r"\S+\s*|\s+", text):
        yield m.group(0)


def _text_tokens(text: str, resolve) -> list[dict]:
    out, pos = [], 0
    for line_no, line in enumerate(text.split("\n")):
        if line_no:
            out.append({"t": "nl"})
        pos = 0
        for m in EMOJI_RE.finditer(line):
            name = m.group(1)
            if name.isdigit():
                continue
            if m.start() > pos:
                out += [{"t": "w", "text": w} for w in _split_words(line[pos:m.start()])]
            path = resolve(name.lower()) if resolve else ""
            out.append({"t": "emoji", "name": name.lower(), "path": path, "missing": not path})
            pos = m.end()
        if pos < len(line):
            out += [{"t": "w", "text": w} for w in _split_words(line[pos:])]
    return out


def tokenize(parts: list[tuple], resolve=None) -> tuple[list[dict], list[str], list[str]]:
    """-> (tokens, link urls in order, data-uri images)."""
    tokens, links, images = [], [], []
    for p in parts:
        if p[0] == "nl":
            tokens.append({"t": "nl"})
        elif p[0] == "img":
            images.append(p[1])
        elif p[0] == "link":
            tokens.append({"t": "link", "text": p[2], "url": p[1]})
            if p[1] not in links:
                links.append(p[1])
        else:
            text, pos = p[1], 0
            for m in URL_RE.finditer(text):
                url = m.group(0)
                trail = ""
                while url and url[-1] in TRAIL:
                    trail, url = url[-1] + trail, url[:-1]
                if m.start() > pos:
                    tokens += _text_tokens(text[pos:m.start()], resolve)
                tokens.append({"t": "link", "text": url, "url": url})
                if url not in links:
                    links.append(url)
                if trail:
                    tokens.append({"t": "w", "text": trail + " "})
                pos = m.end()
            if pos < len(text):
                tokens += _text_tokens(text[pos:], resolve)
    # drop trailing newline noise
    while tokens and tokens[-1].get("t") == "nl":
        tokens.pop()
    return tokens, links, images


def is_jumbo(tokens: list[dict]) -> bool:
    emojis = [t for t in tokens if t["t"] == "emoji"]
    others = [t for t in tokens if t["t"] not in ("emoji", "nl") and not (t["t"] == "w" and not t["text"].strip())]
    return 0 < len(emojis) <= 10 and not others


def to_html(text: str) -> str:
    """What we send over the wire: escaped plain text (other Mumble clients render HTML)."""
    return html.escape(text).replace("\n", "<br/>")
