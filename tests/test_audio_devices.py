"""Device list: one host API, no 'primary driver' / mapper entries, virtual devices kept."""

import types

from mambo.audio import devices

APIS = [
    {"name": "MME", "devices": [0, 1, 2, 3], "default_input_device": 0, "default_output_device": 1},
    {"name": "Windows DirectSound", "devices": [4, 5, 6, 7, 8, 9], "default_input_device": 4, "default_output_device": 5},
    {"name": "Windows WASAPI", "devices": [10, 11], "default_input_device": 10, "default_output_device": 11},
]


def dev(name, i=0, o=0):
    return {"name": name, "max_input_channels": i, "max_output_channels": o}


DEVS = [
    dev("Переназначение звуковых устройств - Input", i=2), dev("Переназначение звуковых устройств - Output", o=2),
    dev("Микрофон (Realtek High Defini", i=2), dev("Динамики (Realtek High Defini", o=2),
    dev("Первичный драйвер записи звука", i=2), dev("Первичный звуковой драйвер", o=2),
    dev("Микрофон (Realtek High Definition Audio)", i=2), dev("Динамики (Realtek High Definition Audio)", o=2),
    dev("CABLE Output (VB-Audio Virtual Cable)", i=2), dev("CABLE Input (VB-Audio Virtual Cable)", o=2),
    dev("Микрофон (WASAPI)", i=2), dev("Динамики (WASAPI)", o=2),
]


def fake_sd(monkeypatch):
    sd = types.SimpleNamespace(
        query_hostapis=lambda i=None: APIS if i is None else APIS[i],
        query_devices=lambda: DEVS, default=types.SimpleNamespace(hostapi=0))
    monkeypatch.setattr(devices, "sd", sd)


def test_one_host_api_no_fakes_virtual_kept(monkeypatch):
    fake_sd(monkeypatch)
    found = devices.scan_here()
    assert found["inputs"] == ["Микрофон (Realtek High Definition Audio)", "CABLE Output (VB-Audio Virtual Cable)"]
    assert found["outputs"] == ["Динамики (Realtek High Definition Audio)", "CABLE Input (VB-Audio Virtual Cable)"]


def test_resolve_by_name_and_legacy_suffix(monkeypatch):
    fake_sd(monkeypatch)
    assert devices.resolve("CABLE Input (VB-Audio Virtual Cable)", "output") == 9
    assert devices.resolve("CABLE Input (VB-Audio Virtual Cable) (9)", "output") == 9
    assert devices.resolve("Динамики (Realtek High Definition Audio)", "input") is None   # wrong direction
    assert devices.resolve("Первичный звуковой драйвер", "output") is None                 # fake: default instead
    assert devices.resolve(None, "input") is None
    monkeypatch.setattr(devices, "refresh", lambda: False)
    assert devices.resolve("Unplugged USB mic", "input") is None
