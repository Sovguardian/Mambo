"""Public Mumble server list."""

import logging
import xml.etree.ElementTree as ET

import requests

logger = logging.getLogger(__name__)
URLS = ["https://publist.mumble.info/v1/list", "https://mumble.info/list2.cgi"]


def fetch() -> list[dict]:
    for url in URLS:
        for suffix in ("", "?version=1.5.0"):
            try:
                r = requests.get(url + suffix, timeout=12, headers={"User-Agent": "Mambo"})
                if r.status_code == 200 and len(r.content) < 8_000_000:
                    return parse(r.content)
            except Exception as e:
                logger.info(f"public list {url}{suffix}: {e}")
    raise RuntimeError("public list unavailable")


def parse(data: bytes) -> list[dict]:
    root = ET.fromstring(data)
    out = []
    for el in root.findall(".//server"):
        try:
            port = int(el.get("port", "64738"))
        except ValueError:
            port = 64738
        host = el.get("ip") or el.get("host") or ""
        if host:
            out.append({"name": el.get("name") or host, "host": host, "port": port,
                        "country": el.get("country") or el.get("country_code") or "",
                        "users": f"{el.get('users') or '?'}/{el.get('maxusers') or '?'}"})
    return out
