"""Client-side encryption on top of the ordinary Mumble protocol (Mambo users only).

Text:  "MBX1:" + base64url( ver | key_id(2) | nonce(12) | ciphertext+tag )
Voice: the Opus frame is replaced by  78 4D 58 | key_id(2) | nonce(12) | ciphertext+tag
       (0x78 is a valid single-frame Opus TOC byte, so other clients decode noise instead of an error).

ChaCha20-Poly1305 with static keys: no forward secrecy, no replay protection. The server still sees
who talks, when, how much, nicknames and channels. The shared key is baked into the client, so it only
hides things from ordinary Mumble clients and the server admin, not from anyone who has Mambo.
"""

import base64
import hashlib
import math
import os
import re
import secrets
import uuid
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

# Shared "Mambo" key: baked in on purpose (see module docstring).
BUILTIN_KEY = bytes.fromhex("ba93da688cf341f465c103706a8851ad0bd32853d940c5eb97a8277397c909b1")
BUILTIN_ID = "builtin"
SALT = b"mambo-e2e-v1"
VOICE_MAGIC = b"\x78MX"
TEXT_PREFIX = "MBX1:"
TEXT_VER = 1
NONCE, TAG, KID = 12, 16, 2
VOICE_OVERHEAD = len(VOICE_MAGIC) + KID + NONCE + TAG          # 33 bytes per frame
TEXT_RE = re.compile(r"MBX1:([A-Za-z0-9_\-]{20,})")


def derive(passphrase: str) -> bytes:
    """Same passphrase -> same key on every machine."""
    return Scrypt(salt=SALT, length=32, n=2 ** 15, r=8, p=1).derive(passphrase.strip().encode("utf-8"))


def kid_of(key: bytes) -> bytes:
    return hashlib.sha256(b"kid" + key).digest()[:KID]


def generate_passphrase() -> str:
    raw = base64.b32encode(secrets.token_bytes(13)).decode()[:20]      # 100 bits
    return "-".join(raw[i:i + 5] for i in range(0, 20, 5))


def strength(passphrase: str) -> int:
    """0 weak, 1 fair, 2 good, 3 strong (rough entropy estimate; scrypt only slows guessing down)."""
    p = passphrase.strip()
    if not p:
        return 0
    pool = (26 if re.search(r"[a-z]", p) else 0) + (26 if re.search(r"[A-Z]", p) else 0) \
        + (10 if re.search(r"\d", p) else 0) + (33 if re.search(r"[^A-Za-z0-9]", p) else 0)
    bits = len(p) * math.log2(max(2, pool)) * 0.8          # discount for patterns
    return 0 if bits < 40 else 1 if bits < 60 else 2 if bits < 80 else 3


@dataclass
class Key:
    id: str
    name: str
    key: bytes
    kid: bytes
    builtin: bool = False


class KeyRing:
    """All keys we can decrypt with (the receiver tries every one whose 2-byte id matches)."""

    def __init__(self):
        self._keys: dict[str, Key] = {}
        self.add_raw(BUILTIN_ID, "Mambo", BUILTIN_KEY, builtin=True)

    def add_raw(self, key_id: str, name: str, key: bytes, builtin=False) -> Key:
        k = Key(key_id, name, key, kid_of(key), builtin)
        self._keys = {**self._keys, key_id: k}
        return k

    def add(self, name: str, passphrase: str, key_id: str | None = None) -> Key:
        return self.add_raw(key_id or uuid.uuid4().hex[:12], name, derive(passphrase))

    def remove(self, key_id: str):
        if key_id != BUILTIN_ID:
            self._keys = {i: k for i, k in self._keys.items() if i != key_id}

    def rename(self, key_id: str, name: str):
        k = self._keys.get(key_id)
        if k and not k.builtin:
            self._keys = {**self._keys, key_id: Key(k.id, name, k.key, k.kid)}

    def get(self, key_id: str | None) -> Key | None:
        return self._keys.get(key_id or "")

    def all(self) -> list[Key]:
        return list(self._keys.values())

    # ---- text ----
    def encrypt_text(self, key_id: str, text: str) -> str:
        k = self._keys[key_id]
        nonce = os.urandom(NONCE)
        aad = bytes([TEXT_VER]) + k.kid
        ct = ChaCha20Poly1305(k.key).encrypt(nonce, text.encode("utf-8"), aad)
        return TEXT_PREFIX + base64.urlsafe_b64encode(bytes([TEXT_VER]) + k.kid + nonce + ct).decode().rstrip("=")

    @staticmethod
    def find_token(text: str) -> str | None:
        m = TEXT_RE.search(text)
        return m.group(1) if m else None

    def decrypt_text(self, token: str) -> tuple[str | None, Key | None]:
        try:
            raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
        except Exception:
            return None, None
        if len(raw) < 1 + KID + NONCE + TAG or raw[0] != TEXT_VER:
            return None, None
        kid, nonce, ct = raw[1:1 + KID], raw[1 + KID:1 + KID + NONCE], raw[1 + KID + NONCE:]
        for k in self._candidates(kid):
            try:
                return ChaCha20Poly1305(k.key).decrypt(nonce, ct, bytes([TEXT_VER]) + kid).decode("utf-8"), k
            except (InvalidTag, UnicodeDecodeError):
                continue
        return None, None

    # ---- voice ----
    def encrypt_voice(self, key_id: str, opus: bytes) -> bytes:
        k = self._keys[key_id]
        nonce = os.urandom(NONCE)
        return VOICE_MAGIC + k.kid + nonce + ChaCha20Poly1305(k.key).encrypt(nonce, opus, VOICE_MAGIC + k.kid)

    @staticmethod
    def is_voice_encrypted(data: bytes) -> bool:
        return len(data) >= VOICE_OVERHEAD and data.startswith(VOICE_MAGIC)

    def decrypt_voice(self, data: bytes) -> tuple[bytes | None, Key | None]:
        off = len(VOICE_MAGIC)
        kid, nonce, ct = data[off:off + KID], data[off + KID:off + KID + NONCE], data[off + KID + NONCE:]
        for k in self._candidates(kid):
            try:
                return ChaCha20Poly1305(k.key).decrypt(nonce, ct, VOICE_MAGIC + kid), k
            except InvalidTag:
                continue
        return None, None

    def _candidates(self, kid: bytes) -> list[Key]:
        keys = self._keys.values()
        return [k for k in keys if k.kid == kid] or []


def split_text(text: str, max_bytes: int = 2400) -> list[str]:
    """Chunks that fit one Mumble message after encryption + base64 (UTF-8 safe)."""
    out, cur, size = [], [], 0
    for ch in text:
        b = len(ch.encode("utf-8"))
        if size + b > max_bytes:
            out.append("".join(cur))
            cur, size = [], 0
        cur.append(ch)
        size += b
    if cur or not out:
        out.append("".join(cur))
    return out
