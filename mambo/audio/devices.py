"""Audio device discovery.

PortAudio lists every physical device once per host API (MME, DirectSound, WASAPI, WDM-KS),
plus fake entries ("Primary Sound Driver", "Microsoft Sound Mapper"). We show a single host API
and drop the fake ones; virtual devices (VB-Cable, Voicemeeter...) are regular endpoints and stay.

The config stores device *names*: PortAudio indices shift whenever something is plugged in.

PortAudio only sees new devices after a re-init, and a re-init kills open streams. So the UI list
comes from a throw-away process (scan_fresh), and the engine re-inits only while it has no streams.
"""

import json
import re
import subprocess
import sys
import threading
from pathlib import Path

try:
    import sounddevice as sd
except Exception:
    sd = None

PREFER = ("Windows DirectSound", "MME")        # resample for us, so 48 kHz mono always opens
FAKE_DEFAULT_APIS = PREFER                     # there the API's "default" device is the primary driver / mapper
FAKE = re.compile(r"^(primary (sound|audio)|первичн|microsoft sound mapper|переназначени|sound mapper)", re.I)
LEGACY = re.compile(r"\s*\(\d+\)$")            # old configs: "Mic name (3)"
FIELD = {"input": "max_input_channels", "output": "max_output_channels"}

_lock = threading.Lock()
_busy = 0                                       # open streams in this process


def hold():
    global _busy
    _busy += 1


def release():
    global _busy
    _busy = max(0, _busy - 1)


def refresh() -> bool:
    """Re-init PortAudio so it sees the current devices. Refused while we have streams open."""
    if sd is None or _busy:
        return False
    with _lock:
        try:
            sd.stop()
            sd._terminate()
            sd._initialize()
            return True
        except Exception:
            return False


def _api() -> int:
    apis = sd.query_hostapis()
    for want in PREFER:
        for i, a in enumerate(apis):
            if a["name"] == want:
                return i
    return sd.default.hostapi


def _real(api: dict, index: int, dev: dict, kind: str) -> bool:
    if dev[FIELD[kind]] <= 0 or FAKE.match(dev["name"]):
        return False
    return not (api["name"] in FAKE_DEFAULT_APIS and index == api[f"default_{kind}_device"])


def scan_here() -> dict:
    """{'inputs': [name], 'outputs': [name]} as this process's PortAudio sees it."""
    out = {"inputs": [], "outputs": []}
    if sd is None:
        return out
    try:
        api = sd.query_hostapis(_api())
        devs = sd.query_devices()
        for kind in ("input", "output"):
            names = out[kind + "s"]
            for i in api["devices"]:
                name = devs[i]["name"]
                if name not in names and _real(api, i, devs[i], kind):
                    names.append(name)
    except Exception:
        pass
    return out


def scan_fresh(timeout: float = 10.0) -> dict:
    """scan_here() in a new process: sees hot-plugged devices without touching our streams."""
    try:
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--scan"],
                           capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                           creationflags=0x08000000 if sys.platform == "win32" else 0)   # no console flash
        data = json.loads(r.stdout)
        return {"inputs": list(data["inputs"]), "outputs": list(data["outputs"])}
    except Exception:
        return scan_here()


def _find(names: list, kind: str):
    api = sd.query_hostapis(_api())
    devs = sd.query_devices()
    for i in api["devices"]:
        if devs[i]["name"] in names and _real(api, i, devs[i], kind):
            return i
    return None


def resolve(name, kind: str):
    """Saved device name -> PortAudio index (None = system default, also when the device is gone)."""
    if not name or sd is None:
        return None
    names = [name] + ([LEGACY.sub("", name)] if LEGACY.search(name) else [])
    try:
        idx = _find(names, kind)
        if idx is None and refresh():            # plugged in after launch?
            idx = _find(names, kind)
        return idx
    except Exception:
        return None


if __name__ == "__main__" and "--scan" in sys.argv:
    print(json.dumps(scan_here()))               # ascii-escaped: safe on any console codepage
