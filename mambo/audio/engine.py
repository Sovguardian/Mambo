"""Voice: mic -> (gain, RNNoise, AGC) -> Opus -> Mumble and Mumble -> Opus -> speakers.

The engine is also the AudioSource for pymumble-rev: read() hands out one 20 ms
frame when we are transmitting and b"" otherwise (the sender then ends the talk
with a terminator packet by itself).
"""

import time
import logging
import threading
from collections import deque

import numpy as np
from pymumble_rev.opus import Decoder

from mambo.audio import devices

try:
    import sounddevice as sd
except Exception:          # PortAudio missing: the app still starts, voice is just unavailable
    sd = None

try:
    from pyrnnoise import RNNoise
except Exception:  # not installed / no native lib
    RNNoise = None

logger = logging.getLogger(__name__)

RATE = 48000
FRAME = 960            # 20 ms @ 48 kHz
PREBUFFER = FRAME * 3  # samples to collect before a speaker starts playing
MAX_BUFFER = RATE      # drop audio if a speaker is >1 s behind
VAD_HOLD = 15          # frames (300 ms) to keep sending after voice stops
RX_TIMEOUT = 0.5       # s without packets -> speaker is considered silent
NS_MIX = {0: 0.0, 1: 0.5, 2: 0.8, 3: 1.0}


def device_index(name, kind):
    """Saved device name -> PortAudio index; None = system default (also if the device is gone)."""
    return devices.resolve(name, kind)


class AudioEngine:
    def __init__(self, config, on_talking, on_error, keyring=None, on_crypto=None):
        from mambo.core import crypto
        self.config = config
        self.keyring = keyring or crypto.KeyRing()
        self.on_crypto = on_crypto or (lambda *a: None)     # (session, 'ok'|'locked'|'plain', key name)
        self.send_key_id = None                              # None = send in the clear
        self.mute_noise = True
        self.meme_on = False
        self.meme = None                                     # int16 mono clip played instead of noise
        self._meme_until: dict[int, float] = {}
        self._meme_pos: dict[int, int] = {}
        self._crypto_state: dict[int, str] = {}
        self.on_talking = on_talking  # (session, bool)
        self.on_error = on_error      # (str)
        self.session = None
        self.muted = False
        self.deafened = False
        self.ptt = False
        self.ptm = False              # push-to-mute held
        self.level = 0.0              # 0..1, for the UI meter
        self.user_gain: dict[int, float] = {}
        self.user_muted: set[int] = set()
        self._frames = deque(maxlen=15)
        self._decoders = {}
        self._buffers = {}   # session -> [bytearray, primed]
        self._last_rx = {}
        self._lock = threading.Lock()
        self._hold = 0
        self._sending = False
        self._streams = []
        self._stream_lock = threading.RLock()
        self._running = False
        self._dn = None
        self._agc = 1.0
        self._ns_warned = False
        self.reload()

    def reload(self):
        c = self.config
        self.in_gain = c.get("audio.input_volume", 1.0)
        self.out_gain = c.get("audio.output_volume", 1.0)
        self.vad = c.get("audio.vad_enabled", False)
        self.threshold = c.get("audio.vad_threshold", 0.015) * 32768
        self.ns_mix = NS_MIX.get(c.get("audio.noise_suppression_level", 3), 1.0) \
            if c.get("audio.noise_suppression", True) else 0.0
        self.agc = c.get("audio.agc", False)
        self.mute_noise = c.get("crypto.mute_noise", True)
        self.meme_on = c.get("crypto.meme", False)
        if self.ns_mix and self._dn is None:
            if RNNoise:
                self._dn = RNNoise(RATE)
            elif not self._ns_warned:
                self._ns_warned = True
                self.on_error("Шумодав недоступен: pip install pyrnnoise")

    # --- lifecycle ---

    def start(self, session):
        self.session = session
        self._frames.clear()
        if sd is None:
            self.on_error("Audio unavailable: PortAudio / sounddevice not found")
            return
        self._running = True
        self._open_streams()

    def restart_audio(self):
        """Apply a changed input/output device mid-call, no reconnect."""
        if self._running:
            self._open_streams()

    def _open_streams(self):
        with self._stream_lock:
            self._close_streams()
            err = None
            for attempt in (0, 1):
                if attempt:
                    devices.refresh()       # the default device may have changed since launch
                streams = []
                try:
                    streams.append(sd.InputStream(
                        samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME,
                        device=device_index(self.config.get("audio.input_device"), "input"),
                        callback=self._on_input))
                    streams.append(sd.OutputStream(
                        samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME,
                        device=device_index(self.config.get("audio.output_device"), "output"),
                        callback=self._on_output))
                    for s in streams:
                        s.start()
                except Exception as e:
                    err = e
                    for s in streams:
                        try:
                            s.close()
                        except Exception:
                            pass
                    continue
                self._streams = streams
                devices.hold()
                return
            logger.error("Audio start failed: %s", err)
            self.on_error(f"Аудио не запустилось: {err}")

    def _close_streams(self):
        with self._stream_lock:
            if self._streams:
                devices.release()
            for s in self._streams:
                try:
                    s.stop()
                    s.close()
                except Exception:
                    pass
            self._streams = []

    def stop(self):
        self._running = False
        self._close_streams()
        self.level = 0.0
        with self._lock:
            self._buffers.clear()
            self._decoders.clear()
            self._last_rx.clear()
            self._meme_until.clear()
        self._crypto_state.clear()

    # --- send ---

    def read(self, size):
        """AudioSource for pymumble-rev (called on its loop thread). size = frame_ms worth of PCM."""
        n = max(1, size // (FRAME * 2))
        if len(self._frames) < n:
            if not self._sending:
                self._frames.clear()        # leftover half frame of a 40 ms packet
            return b""
        return b"".join(self._frames.popleft() for _ in range(n))

    def process(self, pcm):
        """int16 frame -> int16 frame: input gain, noise suppression, AGC."""
        if self.in_gain != 1.0:
            pcm = np.clip(pcm.astype(np.int32) * self.in_gain, -32768, 32767).astype(np.int16)
        if self.ns_mix and self._dn is not None:
            try:
                out = [f[0] for _, f in self._dn.denoise_chunk(pcm)]
                clean = np.concatenate(out) if out else None
                if clean is not None and len(clean) == len(pcm):
                    pcm = (clean * self.ns_mix + pcm * (1 - self.ns_mix)).astype(np.int16)
            except Exception:
                logger.exception("RNNoise failed, disabling")
                self._dn, self.ns_mix = None, 0.0
        if self.agc:
            rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2)))
            if rms > 200:
                self._agc += (min(8.0, max(0.5, 4000 / rms)) - self._agc) * 0.05
            pcm = np.clip(pcm.astype(np.float32) * self._agc, -32768, 32767).astype(np.int16)
        return pcm

    def _should_send(self, rms):
        if self.muted or self.deafened or self.ptm:
            return False
        if not self.vad:
            return self.ptt
        if rms > self.threshold:
            self._hold = VAD_HOLD
        elif self._hold:
            self._hold -= 1
        return self._hold > 0

    def _on_input(self, indata, frames, time_info, status):
        pcm = self.process(indata[:, 0].copy())
        rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2)))
        self.level = min(1.0, rms / 8000)
        sending = self._should_send(rms)
        if sending:
            self._frames.append(pcm.tobytes())
        if sending != self._sending:
            self._sending = sending
            if self.session is not None:
                self.on_talking(self.session, sending)

    # --- receive ---

    def on_audio(self, event):
        """Called for every events.AudioReceived."""
        if self.deafened:
            return
        s = event.sender_session
        data = event.opus_data
        state, name = "plain", ""
        if self.keyring.is_voice_encrypted(data):
            plain, key = self.keyring.decrypt_voice(data)
            if plain is None:
                state = "locked"
            else:
                data, state, name = plain, "ok", key.name
        if data or not event.is_terminator:
            if self._crypto_state.get(s) != state:
                self._crypto_state[s] = state
                self.on_crypto(s, state, name)
        pcm = b""
        silent = state == "locked" and (self.mute_noise or self.meme_on)
        if data and not silent:
            try:
                if s not in self._decoders:
                    self._decoders[s] = Decoder(1)
                pcm = self._decoders[s].decode(data)
            except Exception as e:
                logger.warning(f"Opus decode failed for {s}: {e}")
                return
        now = time.monotonic()
        with self._lock:
            buf = self._buffers.setdefault(s, [bytearray(), False])
            buf[0] += pcm
            if len(buf[0]) > MAX_BUFFER * 2:
                del buf[0][: len(buf[0]) - MAX_BUFFER * 2]
            was_talking = s in self._last_rx
            if event.is_terminator:
                self._last_rx.pop(s, None)
                self._meme_until.pop(s, None)
            else:
                self._last_rx[s] = now
                if state == "locked" and self.meme_on and self.meme is not None:
                    self._meme_until[s] = now + 0.4
        if event.is_terminator and was_talking:
            self.on_talking(s, False)
        elif not event.is_terminator and not was_talking:
            self.on_talking(s, True)

    def _on_output(self, outdata, frames, time_info, status):
        mix = np.zeros(frames, np.float32)
        stopped = []
        now = time.monotonic()
        with self._lock:
            for s, buf in self._buffers.items():
                data, primed = buf
                if not primed and len(data) >= PREBUFFER * 2:
                    buf[1] = primed = True
                if primed:
                    chunk = bytes(data[: frames * 2])
                    del data[: len(chunk)]
                    if s not in self.user_muted:
                        a = np.frombuffer(chunk, dtype=np.int16).astype(np.float32)
                        mix[: len(a)] += a * self.user_gain.get(s, 1.0)
                    if len(chunk) < frames * 2:
                        buf[1] = False
            for s, t in list(self._last_rx.items()):
                if now - t > RX_TIMEOUT:
                    del self._last_rx[s]
                    stopped.append(s)
            if self.meme is not None:
                for s, until in list(self._meme_until.items()):
                    if until < now:
                        del self._meme_until[s]
                        continue
                    if s in self.user_muted:
                        continue
                    pos = self._meme_pos.get(s, 0)
                    mix += np.take(self.meme, np.arange(pos, pos + frames), mode="wrap").astype(np.float32) * 0.7 * self.user_gain.get(s, 1.0)
                    self._meme_pos[s] = (pos + frames) % len(self.meme)
        outdata[:, 0] = np.clip(mix * self.out_gain, -32768, 32767).astype(np.int16)
        for s in stopped:
            self.on_talking(s, False)


class LevelMonitor:
    """Settings-dialog mic test: opens the chosen input device and exposes .level (0..1)."""

    def __init__(self, device_text, gain=1.0):
        if sd is None:
            raise RuntimeError("sounddevice unavailable")
        self.level = 0.0
        self._gain = gain
        self._stream = sd.InputStream(
            samplerate=RATE, channels=1, dtype="int16", blocksize=FRAME,
            device=device_index(device_text, "input"), callback=self._cb)
        self._stream.start()
        devices.hold()

    def _cb(self, indata, frames, time_info, status):
        rms = float(np.sqrt(np.mean((indata[:, 0].astype(np.float32) * self._gain) ** 2)))
        self.level = min(1.0, rms / 8000)

    def stop(self):
        devices.release()
        self._stream.stop()
        self._stream.close()


def beep(device_text, volume=1.0, freq=523.0, ms=350):
    """Short test tone on the chosen output device."""
    if sd is None:
        raise RuntimeError("sounddevice unavailable")
    t = np.arange(int(RATE * ms / 1000)) / RATE
    wave = (np.sin(2 * np.pi * freq * t) * 8000 * volume * np.hanning(len(t))).astype(np.int16)
    sd.play(wave, RATE, device=device_index(device_text, "output"))
