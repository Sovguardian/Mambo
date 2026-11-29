"""Passwords (OS keyring), server fingerprint pinning (TOFU), client certificate, logging, autostart."""

import ssl
import socket
import hashlib
import logging
import logging.handlers
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path.home() / ".mambo"
logger = logging.getLogger(__name__)


def setup_logging(level=logging.INFO) -> Path:
    HOME.mkdir(parents=True, exist_ok=True)
    path = HOME / "mambo.log"
    handlers = [logging.handlers.RotatingFileHandler(path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")]
    if sys.stdout:
        handlers.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(level=level, handlers=handlers, force=True,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    return path


# --- passwords ---

class PasswordStore:
    """Passwords go to Windows Credential Manager / macOS Keychain / Secret Service; plain config only as fallback."""
    SERVICE = "Mambo"

    def __init__(self):
        try:
            import keyring
            keyring.get_password(self.SERVICE, "__probe__")
            self._kr = keyring
        except Exception:
            self._kr = None

    @property
    def secure(self) -> bool:
        return self._kr is not None

    def get(self, key: str) -> str | None:
        if self._kr:
            try:
                return self._kr.get_password(self.SERVICE, key)
            except Exception:
                logger.warning("keyring read failed")
        return None

    def set(self, key: str, password: str) -> bool:
        if self._kr:
            try:
                self._kr.set_password(self.SERVICE, key, password)
                return True
            except Exception:
                logger.warning("keyring write failed")
        return False

    def delete(self, key: str):
        if self._kr:
            try:
                self._kr.delete_password(self.SERVICE, key)
            except Exception:
                pass


# --- server certificate pinning ---

def server_fingerprint(host: str, port: int, timeout: float = 6.0) -> str | None:
    """SHA-256 of the server's TLS certificate (DER), or None if unreachable."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((host, port), timeout=timeout) as s, ctx.wrap_socket(s) as t:
            return hashlib.sha256(t.getpeercert(binary_form=True)).hexdigest()
    except Exception as e:
        logger.info(f"fingerprint probe failed for {host}:{port}: {e}")
        return None


def short_fp(fp: str) -> str:
    return ":".join(fp[i:i + 2] for i in range(0, 32, 2)).upper() + "…" if fp else ""


# --- client certificate ---

CERT, KEY = HOME / "client.pem", HOME / "client.key"


def ensure_client_cert(common_name: str = "Mambo user", force: bool = False) -> tuple[Path, Path]:
    if not force and CERT.exists() and KEY.exists():
        return CERT, KEY
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    HOME.mkdir(parents=True, exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(days=1))
            .not_valid_after(now + timedelta(days=365 * 20)).sign(key, hashes.SHA256()))
    KEY.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
    CERT.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    try:
        KEY.chmod(0o600)
    except OSError:
        pass
    return CERT, KEY


def client_cert_hash() -> str:
    """Mumble identifies users by SHA-1 of the certificate (DER)."""
    if not CERT.exists():
        return ""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    return x509.load_pem_x509_certificate(CERT.read_bytes()).fingerprint(hashes.SHA1()).hex()


# --- autostart (Windows) ---

def set_autostart(enabled: bool, command: str) -> bool:
    if sys.platform != "win32":
        return False
    import winreg
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                         winreg.KEY_SET_VALUE)
    try:
        if enabled:
            winreg.SetValueEx(key, "Mambo", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "Mambo")
            except FileNotFoundError:
                pass
        return True
    finally:
        winreg.CloseKey(key)


def register_protocol(enabled: bool, command: str) -> bool:
    """Make mumble:// links open Mambo (Windows, per-user)."""
    if sys.platform != "win32":
        return False
    import winreg
    base = r"Software\Classes\mumble"
    if enabled:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as k:
            winreg.SetValueEx(k, None, 0, winreg.REG_SZ, "URL:Mumble")
            winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\shell\open\command") as k:
            winreg.SetValueEx(k, None, 0, winreg.REG_SZ, command)
    else:
        for sub in (r"\shell\open\command", r"\shell\open", r"\shell", ""):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, base + sub)
            except FileNotFoundError:
                pass
    return True
