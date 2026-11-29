"""Parse 'host', 'host:port' or 'mumble://[user[:pass]@]host[:port]' into parts."""

from urllib.parse import urlparse, unquote


def parse_address(text: str, default_port: int = 64738) -> dict:
    text = text.strip()
    if not text:
        return {}
    u = urlparse(text if "://" in text else f"mumble://{text}")
    out = {"host": u.hostname or "", "port": u.port or default_port}
    if u.username:
        out["username"] = unquote(u.username)
    if u.password:
        out["password"] = unquote(u.password)
    return out
