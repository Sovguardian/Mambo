import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication  # noqa: E402
from mambo.core.achievements import Achievements  # noqa: E402
from mambo.core.stats import Stats  # noqa: E402

app = QCoreApplication.instance() or QCoreApplication([])


def test_stats_counters_people_calls_and_streak(tmp_path):
    st = Stats(tmp_path / "s.sqlite")
    for _ in range(10):
        st.tick("srv:1", "Общий", ["Андрей", "Витя"], True, True, True)
    for _ in range(5):
        st.tick("srv:1", "Общий", [], False, False, False)
    st.add("srv:1", "msg_sent", 3); st.emoji("smile"); st.emoji("smile"); st.emoji("gg")
    st.end_session()
    s = st.summary(7)
    assert s["totals"]["voice_seconds"] == 15 and s["totals"]["talk_seconds"] == 10 and s["totals"]["enc_voice_seconds"] == 10
    assert s["totals"]["msg_sent"] == 3
    assert s["people"][0]["seconds"] == 10 and {p["name"] for p in s["people"]} == {"Андрей", "Витя"}
    assert s["channels"][0]["name"] == "Общий" and s["emoji"][0] == {"name": "smile", "count": 2}
    assert s["streak"] == 1 and len(s["chart"]) == 7 and s["chart"][-1]["voice"] == 15
    assert s["servers"][0]["name"] == "srv:1"
    st.clear()
    assert st.summary(7)["totals"] == {}


def test_stats_disabled_records_nothing(tmp_path):
    st = Stats(tmp_path / "s.sqlite", enabled=lambda: False)
    st.tick("x", "c", ["a"], True, True, True); st.add("x", "msg_sent"); st.emoji("a")
    assert st.summary(7)["totals"] == {}


def test_achievements_framework(tmp_path):
    defs = tmp_path / "d.json"
    defs.write_text(json.dumps([
        {"id": "a", "name": {"ru": "Альфа", "en": "Alpha"}, "desc": "d", "rarity": "epic", "icon": "star", "when": {"stat": "x", "gte": 1}},
        {"id": "h", "name": "Hidden one", "hidden": True, "rarity": "bogus"},
        {"id": "a", "name": "dup"}, {"name": "no id"}, "junk"]), encoding="utf-8")
    ach = Achievements(defs, tmp_path / "state.json")
    got = []
    ach.unlocked.connect(got.append)
    assert [d["id"] for d in ach.defs] == ["a", "h"] and ach.defs[1]["rarity"] == "common"
    assert ach.grant("a") and not ach.grant("a") and not ach.grant("nope")
    assert got[0]["id"] == "a"
    ru, en = ach.listing("ru"), ach.listing("en")
    assert ru[0]["name"] == "Альфа" and en[0]["name"] == "Alpha" and ru[0]["unlocked"]
    assert ru[1]["name"] == "???" and ru[1]["hidden"] and not ru[1]["unlocked"]
    ach.grant("h")
    assert ach.listing("ru")[1]["name"] == "Hidden one"
    again = Achievements(defs, tmp_path / "state.json")           # persisted
    assert set(again.state) == {"a", "h"}
    again.reset()
    assert again.state == {}
