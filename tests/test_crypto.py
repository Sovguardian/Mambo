"""Encryption layer tests (no server): pytest tests/test_crypto.py"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mambo.core import crypto  # noqa: E402


def test_text_roundtrip_and_wrong_key():
    kr = crypto.KeyRing()
    tok = kr.encrypt_text("builtin", "привет :smile: https://x.y")
    assert tok.startswith("MBX1:") and "привет" not in tok
    text, key = kr.decrypt_text(kr.find_token("message is encrypted, this is not spam\n" + tok))
    assert text == "привет :smile: https://x.y" and key.id == "builtin"
    other = crypto.KeyRing()
    other.remove("builtin")                                          # builtin cannot be removed...
    assert other.get("builtin") is not None                          # ...so use an empty ring instead
    empty = crypto.KeyRing(); empty._keys = {}
    assert empty.decrypt_text(kr.find_token(tok)) == (None, None)


def test_custom_key_same_passphrase_same_key():
    a, b = crypto.KeyRing(), crypto.KeyRing()
    ka = a.add("A", "correct horse battery staple", key_id="a")
    kb = b.add("B", "correct horse battery staple", key_id="b")
    assert ka.key == kb.key and ka.kid == kb.kid
    tok = a.encrypt_text("a", "secret")
    assert b.decrypt_text(crypto.KeyRing.find_token(tok))[0] == "secret"
    c = crypto.KeyRing(); c.add("C", "different passphrase here", key_id="c")
    assert c.decrypt_text(crypto.KeyRing.find_token(tok))[0] is None


def test_multiple_keys_receiver_picks_the_right_one():
    kr = crypto.KeyRing()
    kr.add("one", "first passphrase 111", key_id="k1")
    kr.add("two", "second passphrase 222", key_id="k2")
    for kid in ("k1", "k2", "builtin"):
        text, key = kr.decrypt_text(kr.find_token(kr.encrypt_text(kid, f"via {kid}")))
        assert text == f"via {kid}" and key.id == kid


def test_tampering_is_detected():
    kr = crypto.KeyRing()
    tok = kr.encrypt_text("builtin", "hello")
    body = tok[len("MBX1:"):]
    flipped = body[:-2] + ("A" if body[-2] != "A" else "B") + body[-1]
    assert kr.decrypt_text(flipped) == (None, None)
    pkt = bytearray(kr.encrypt_voice("builtin", os.urandom(80)))
    pkt[-1] ^= 1
    assert kr.decrypt_voice(bytes(pkt)) == (None, None)


def test_voice_roundtrip_overhead_and_detection():
    kr = crypto.KeyRing()
    opus = os.urandom(80)
    enc = kr.encrypt_voice("builtin", opus)
    assert len(enc) == len(opus) + crypto.VOICE_OVERHEAD == len(opus) + 33
    assert enc[0] == 0x78                                            # valid single-frame Opus TOC -> noise elsewhere
    assert kr.is_voice_encrypted(enc) and not kr.is_voice_encrypted(opus)
    assert kr.decrypt_voice(enc)[0] == opus


def test_split_text_is_utf8_safe_and_lossless():
    text = "я" * 3000 + "x" * 10
    parts = crypto.split_text(text, 2400)
    assert "".join(parts) == text and all(len(p.encode()) <= 2400 for p in parts) and len(parts) == 3
    assert crypto.split_text("") == [""]


def test_passphrase_helpers():
    p = crypto.generate_passphrase()
    assert len(p) == 23 and crypto.strength(p) == 3
    assert crypto.strength("123") == 0 and crypto.strength("") == 0
    assert crypto.strength("Tr0ub4dor&3-horse-staple") >= 2
