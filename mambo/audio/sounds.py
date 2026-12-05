"""Tiny synthesized event sounds (no asset files)."""

import numpy as np

try:
    import sounddevice as sd
except Exception:
    sd = None

from mambo.audio.engine import RATE, device_index

# name -> [(freq Hz, ms), ...]
TONES = {
    "join": [(660, 70), (880, 90)],
    "leave": [(880, 70), (550, 90)],
    "connect": [(523, 70), (659, 70), (784, 110)],
    "disconnect": [(784, 70), (523, 120)],
    "mute": [(440, 80)],
    "unmute": [(660, 80)],
    "message": [(1000, 50), (1250, 70)],
}
_cache: dict[str, np.ndarray] = {}


def _wave(name):
    if name not in _cache:
        parts = []
        for freq, ms in TONES[name]:
            t = np.arange(int(RATE * ms / 1000)) / RATE
            parts.append(np.sin(2 * np.pi * freq * t) * np.hanning(len(t)))
        _cache[name] = np.concatenate(parts).astype(np.float32)
    return _cache[name]


def play(config, name):
    if sd is None or not config.get("ui.sounds", True) or name not in TONES:
        return
    vol = 0.35 * config.get("audio.output_volume", 1.0)
    try:
        data = (_wave(name) * 32767 * vol).clip(-32768, 32767).astype(np.int16)
        sd.play(data, RATE, device=device_index(config.get("audio.output_device"), "output"))
    except Exception:
        pass  # sounds are never worth an error popup


def load_clip(path, max_seconds: float = 15.0):
    """Any wav/ogg/flac/mp3 -> mono int16 at 48 kHz (None if it cannot be read)."""
    try:
        import soundfile as sf
        data, sr = sf.read(str(path), dtype="float32", always_2d=True, frames=int(max_seconds * 192000))
    except Exception:
        return None
    mono = data.mean(axis=1)
    mono = mono[: int(max_seconds * sr)]
    if sr != RATE and len(mono) > 1:
        n = int(len(mono) * RATE / sr)
        mono = np.interp(np.linspace(0, len(mono) - 1, n), np.arange(len(mono)), mono)
    return (np.clip(mono, -1, 1) * 32767).astype(np.int16)


def play_clip(config, clip, volume: float = 1.0):
    if sd is None or clip is None:
        return
    try:
        vol = volume * config.get("audio.output_volume", 1.0)
        sd.play((clip * vol).clip(-32768, 32767).astype(np.int16), RATE, device=device_index(config.get("audio.output_device"), "output"))
    except Exception:
        pass
