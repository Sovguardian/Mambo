"""Local usage statistics (SQLite, never leaves the machine). Counters are buffered and flushed in batches."""

import sqlite3
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path

HOME = Path.home() / ".mambo"
CALL_GAP = 8            # seconds alone before a call counts as ended


class Stats:
    def __init__(self, path: Path | None = None, enabled=lambda: True):
        self.path = path or HOME / "stats.sqlite"
        self.enabled = enabled
        self._lock = threading.Lock()
        self._daily: dict[tuple, float] = {}
        self._people: dict[tuple, float] = {}
        self._channels: dict[tuple, float] = {}
        self._emoji: dict[str, int] = {}
        self._call: dict | None = None
        self._calls: list[tuple] = []
        self._last_flush = time.monotonic()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS daily(day TEXT, server TEXT, metric TEXT, value REAL, PRIMARY KEY(day, server, metric));
            CREATE TABLE IF NOT EXISTS people(server TEXT, name TEXT, seconds REAL, PRIMARY KEY(server, name));
            CREATE TABLE IF NOT EXISTS channels(server TEXT, channel TEXT, seconds REAL, PRIMARY KEY(server, channel));
            CREATE TABLE IF NOT EXISTS emoji(name TEXT PRIMARY KEY, count INTEGER);
            CREATE TABLE IF NOT EXISTS calls(start REAL, end REAL, server TEXT, people INTEGER);
        """)

    # ---- recording ----
    def add(self, server: str, metric: str, value: float = 1):
        if not self.enabled():
            return
        key = (date.today().isoformat(), server, metric)
        with self._lock:
            self._daily[key] = self._daily.get(key, 0) + value

    def emoji(self, name: str):
        if self.enabled():
            with self._lock:
                self._emoji[name] = self._emoji.get(name, 0) + 1

    def tick(self, server: str, channel: str, others: list[str], sending: bool, others_talking: bool, encrypted: bool,
             dt: float = 1.0):
        """Called once per second while connected."""
        if not self.enabled():
            return
        self.add(server, "voice_seconds", dt)
        if others:
            self.add(server, "call_seconds", dt)
        if sending:
            self.add(server, "talk_seconds", dt)
            if encrypted:
                self.add(server, "enc_voice_seconds", dt)
        if others_talking:
            self.add(server, "listen_seconds", dt)
        with self._lock:
            for n in others:
                self._people[(server, n)] = self._people.get((server, n), 0) + dt
            if channel:
                self._channels[(server, channel)] = self._channels.get((server, channel), 0) + dt
            now = time.time()
            if others:
                if not self._call:
                    self._call = {"start": now, "last": now, "server": server, "max": len(others) + 1}
                self._call["last"] = now
                self._call["max"] = max(self._call["max"], len(others) + 1)
            elif self._call and now - self._call["last"] > CALL_GAP:
                self._end_call()
        if time.monotonic() - self._last_flush > 30:
            self.flush()

    def _end_call(self):
        c, self._call = self._call, None
        if c and c["last"] - c["start"] >= 5:
            self._calls.append((c["start"], c["last"], c["server"], c["max"]))

    def end_session(self):
        with self._lock:
            if self._call:
                self._end_call()
        self.flush()

    def flush(self):
        with self._lock:
            daily, people, channels, emoji, calls = self._daily, self._people, self._channels, self._emoji, self._calls
            self._daily, self._people, self._channels, self._emoji, self._calls = {}, {}, {}, {}, []
            self._last_flush = time.monotonic()
        db = self._db
        db.executemany("INSERT INTO daily VALUES(?,?,?,?) ON CONFLICT(day,server,metric) DO UPDATE SET value=value+excluded.value",
                       [(d, s, m, v) for (d, s, m), v in daily.items()])
        db.executemany("INSERT INTO people VALUES(?,?,?) ON CONFLICT(server,name) DO UPDATE SET seconds=seconds+excluded.seconds",
                       [(s, n, v) for (s, n), v in people.items()])
        db.executemany("INSERT INTO channels VALUES(?,?,?) ON CONFLICT(server,channel) DO UPDATE SET seconds=seconds+excluded.seconds",
                       [(s, c, v) for (s, c), v in channels.items()])
        db.executemany("INSERT INTO emoji VALUES(?,?) ON CONFLICT(name) DO UPDATE SET count=count+excluded.count", list(emoji.items()))
        db.executemany("INSERT INTO calls VALUES(?,?,?,?)", calls)
        db.commit()

    def clear(self):
        with self._lock:
            self._daily, self._people, self._channels, self._emoji, self._calls, self._call = {}, {}, {}, {}, [], None
        for t in ("daily", "people", "channels", "emoji", "calls"):
            self._db.execute(f"DELETE FROM {t}")
        self._db.commit()

    # ---- reading ----
    def summary(self, days: int = 7) -> dict:
        """days=0 -> all time (the chart then shows the last 30 days)."""
        self.flush()
        db = self._db
        since = (date.today() - timedelta(days=days - 1)).isoformat() if days else "0000-00-00"
        totals = {m: v for m, v in db.execute("SELECT metric, SUM(value) FROM daily WHERE day>=? GROUP BY metric", (since,))}
        span = days or 30
        by_day = {}
        for d, m, v in db.execute("SELECT day, metric, SUM(value) FROM daily WHERE day>=? AND metric IN ('voice_seconds','talk_seconds') GROUP BY day, metric",
                                  ((date.today() - timedelta(days=span - 1)).isoformat(),)):
            by_day.setdefault(d, {})[m] = v
        chart = []
        for i in range(span):
            d = (date.today() - timedelta(days=span - 1 - i)).isoformat()
            chart.append({"day": d[5:], "voice": by_day.get(d, {}).get("voice_seconds", 0), "talk": by_day.get(d, {}).get("talk_seconds", 0)})
        since_ts = datetime.combine(date.fromisoformat(since), datetime.min.time()).timestamp() if days else 0
        calls = db.execute("SELECT COUNT(*), COALESCE(MAX(end-start),0) FROM calls WHERE start>=?", (since_ts,)).fetchone()
        active = {r[0] for r in db.execute("SELECT day FROM daily WHERE metric='voice_seconds' AND value>0 GROUP BY day")}
        streak, best, run, prev = 0, 0, 0, None
        for d in sorted(active):
            cur = date.fromisoformat(d)
            run = run + 1 if prev and (cur - prev).days == 1 else 1
            best, prev = max(best, run), cur
        day = date.today() if date.today().isoformat() in active else date.today() - timedelta(days=1)
        while day.isoformat() in active:
            streak += 1
            day -= timedelta(days=1)
        return {
            "totals": totals, "chart": chart, "calls": calls[0], "longest_call": calls[1], "streak": streak, "best_streak": best,
            "people": [{"name": n, "seconds": s} for n, s in db.execute("SELECT name, SUM(seconds) FROM people GROUP BY name ORDER BY 2 DESC LIMIT 8")],
            "channels": [{"name": c, "seconds": s} for c, s in db.execute("SELECT channel, SUM(seconds) FROM channels GROUP BY channel ORDER BY 2 DESC LIMIT 6")],
            "servers": [{"name": s, "seconds": v} for s, v in db.execute(
                "SELECT server, SUM(value) FROM daily WHERE metric='voice_seconds' AND day>=? GROUP BY server ORDER BY 2 DESC LIMIT 5", (since,))],
            "emoji": [{"name": n, "count": c} for n, c in db.execute("SELECT name, count FROM emoji ORDER BY count DESC LIMIT 10")],
        }

    def close(self):
        self.end_session()
        self._db.close()
