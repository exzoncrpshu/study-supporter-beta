"""
Analytics Service — local-only usage stats.

Thread-safe with Lock. Extended metrics for dashboard.
"""
import sqlite3
import time
import os
import threading
from infra.config import APP_DATA_DIR
from infra.logger import get_logger

log = get_logger("analytics")

ANALYTICS_DB = os.path.join(APP_DATA_DIR, "analytics.db")


class AnalyticsService:
    def __init__(self):
        self._lock = threading.Lock()
        self._conn = self._open()

    def _open(self) -> sqlite3.Connection:
        conn = sqlite3.connect(ANALYTICS_DB, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lookups (
                word        TEXT    NOT NULL,
                lang        TEXT    NOT NULL,
                ts          INTEGER NOT NULL,
                saved       INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()
        return conn

    # ── Write ──────────────────────────────────────────────────────────────

    def record_lookup(self, word: str, lang: str):
        with self._lock:
            self._conn.execute(
                "INSERT INTO lookups(word, lang, ts) VALUES(?,?,?)",
                (word.lower(), lang, int(time.time())),
            )
            self._conn.commit()

    def record_save(self, word: str, lang: str):
        with self._lock:
            self._conn.execute(
                """UPDATE lookups SET saved=1
                   WHERE word=? AND lang=?
                   AND rowid=(SELECT rowid FROM lookups WHERE word=? AND lang=?
                              ORDER BY ts DESC LIMIT 1)""",
                (word.lower(), lang, word.lower(), lang),
            )
            self._conn.commit()

    # ── Read ───────────────────────────────────────────────────────────────

    def total_lookups(self) -> int:
        with self._lock:
            cur = self._conn.execute("SELECT COUNT(*) FROM lookups")
            return cur.fetchone()[0]

    def total_saved(self) -> int:
        with self._lock:
            cur = self._conn.execute("SELECT COUNT(*) FROM lookups WHERE saved=1")
            return cur.fetchone()[0]

    def by_lang(self) -> dict[str, int]:
        with self._lock:
            cur = self._conn.execute("SELECT lang, COUNT(*) FROM lookups GROUP BY lang")
            return {row[0]: row[1] for row in cur.fetchall()}

    def struggle_heatmap(self, top_n: int = 10) -> list[dict]:
        """Top N hardest words by difficulty = (cnt^2) / (1 + days_since_last_lookup)."""
        with self._lock:
            now = int(time.time())
            cur = self._conn.execute("""
                SELECT word, lang,
                       COUNT(*) AS cnt,
                       MAX(ts) AS last_ts
                FROM lookups
                GROUP BY word, lang
                HAVING cnt > 1
                ORDER BY ( (COUNT(*) * COUNT(*)) / (1.0 + (? - MAX(ts)) / 86400.0) ) DESC
                LIMIT ?
            """, (now, top_n))
            
            data = []
            for r in cur.fetchall():
                cnt = r[2]
                last_ts = r[3]
                diff = (cnt * cnt) / (1.0 + (now - last_ts) / 86400.0)
                data.append({
                    "word": r[0], "lang": r[1], "count": cnt, "difficulty": diff
                })
            return data

    def daily_counts(self, days: int = 30) -> list[dict]:
        """Daily lookup counts for the last N days."""
        with self._lock:
            cutoff = int(time.time()) - days * 86400
            cur = self._conn.execute("""
                SELECT date(ts, 'unixepoch', 'localtime') AS day, COUNT(*) AS cnt
                FROM lookups WHERE ts >= ?
                GROUP BY day ORDER BY day
            """, (cutoff,))
            return [{"date": r[0], "count": r[1]} for r in cur.fetchall()]

    def current_streak(self) -> int:
        """Number of consecutive days with at least one lookup."""
        with self._lock:
            cur = self._conn.execute("""
                SELECT DISTINCT date(ts, 'unixepoch', 'localtime') AS day
                FROM lookups ORDER BY day DESC
            """)
            days = [r[0] for r in cur.fetchall()]
            if not days:
                return 0
            import datetime
            streak = 0
            today = datetime.date.today()
            for d in days:
                expected = (today - datetime.timedelta(days=streak)).isoformat()
                if d == expected:
                    streak += 1
                else:
                    break
            return streak

    def word_of_the_week(self) -> str | None:
        """Most looked-up word this week."""
        with self._lock:
            cutoff = int(time.time()) - 7 * 86400
            cur = self._conn.execute("""
                SELECT word, COUNT(*) AS cnt FROM lookups
                WHERE ts >= ? GROUP BY word ORDER BY cnt DESC LIMIT 1
            """, (cutoff,))
            row = cur.fetchone()
            return row[0] if row else None
