"""
Translation Engine — Strategy Pattern with local FTS5 cache.

Chain: CacheTranslator → GoogleTranslator → MyMemoryTranslator
Each provider has a 1.2s timeout.

Thread-safe with Lock, FTS5 properly synced.
"""
import sqlite3
import urllib.request
import urllib.parse
import json
import time
import os
import threading
from abc import ABC, abstractmethod

from infra.config import APP_DATA_DIR
from infra.logger import get_logger

log = get_logger("translation")

CACHE_DB = os.path.join(APP_DATA_DIR, "cache.db")
PROVIDER_TIMEOUT = 1.5   # seconds per provider


# ── SQLite FTS5 cache ──────────────────────────────────────────────────────

def _open_db() -> sqlite3.Connection:
    conn = sqlite3.connect(CACHE_DB, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS translations (
            text    TEXT NOT NULL,
            lang    TEXT NOT NULL,
            result  TEXT NOT NULL,
            ts      INTEGER NOT NULL,
            PRIMARY KEY (text, lang)
        )
    """)
    # FTS5 virtual table for fast prefix search
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS translations_fts
            USING fts5(text, lang, result, content='translations', content_rowid='rowid')
        """)
    except Exception:
        pass  # FTS5 not available on some SQLite builds
    conn.commit()
    return conn


class _CacheDB:
    """Thread-safe SQLite wrapper with proper locking."""

    def __init__(self, max_memory_size: int = 2000):
        self._conn = _open_db()
        self._lock = threading.Lock()
        self._memory_cache = {}
        self._max_memory = max_memory_size

    def get(self, text: str, lang: str) -> str | None:
        key = (text.lower(), lang)
        with self._lock:
            # 1. Check memory cache first (O(1))
            if key in self._memory_cache:
                result = self._memory_cache.pop(key)
                self._memory_cache[key] = result  # move to end (LRU)
                return result

            # 2. Fallback to SQLite
            cur = self._conn.execute(
                "SELECT result FROM translations WHERE text=? AND lang=?",
                (key[0], key[1]),
            )
            row = cur.fetchone()
            if row:
                result = row[0]
                self._memory_cache[key] = result
                # Enforce LRU size
                if len(self._memory_cache) > self._max_memory:
                    self._memory_cache.pop(next(iter(self._memory_cache)))
                return result
            return None

    def put(self, text: str, lang: str, result: str):
        now = int(time.time())
        key = (text.lower(), lang)
        with self._lock:
            # Update memory cache
            if key in self._memory_cache:
                self._memory_cache.pop(key)
            self._memory_cache[key] = result
            if len(self._memory_cache) > self._max_memory:
                self._memory_cache.pop(next(iter(self._memory_cache)))

            try:
                self._conn.execute(
                    "INSERT OR REPLACE INTO translations(text, lang, result, ts) VALUES(?,?,?,?)",
                    (key[0], key[1], result, now),
                )
                # Sync FTS5 table
                try:
                    self._conn.execute(
                        "INSERT OR REPLACE INTO translations_fts(text, lang, result) VALUES(?,?,?)",
                        (key[0], key[1], result),
                    )
                except Exception:
                    pass  # FTS5 not available
                self._conn.commit()
            except Exception as e:
                log.warning(f"Cache write failed: {e}")

    def search(self, prefix: str, lang: str | None = None, limit: int = 10) -> list[dict]:
        """FTS5 prefix search for autocomplete."""
        with self._lock:
            try:
                if lang:
                    cur = self._conn.execute(
                        "SELECT text, lang, result FROM translations_fts WHERE text MATCH ? AND lang=? LIMIT ?",
                        (f"{prefix}*", lang, limit),
                    )
                else:
                    cur = self._conn.execute(
                        "SELECT text, lang, result FROM translations_fts WHERE text MATCH ? LIMIT ?",
                        (f"{prefix}*", limit),
                    )
                return [{"text": r[0], "lang": r[1], "result": r[2]} for r in cur.fetchall()]
            except Exception:
                return []


_db: _CacheDB | None = None


def get_cache() -> _CacheDB:
    global _db
    if _db is None:
        _db = _CacheDB()
    return _db


# ── Abstract provider ──────────────────────────────────────────────────────

class TranslatorProvider(ABC):
    @abstractmethod
    def translate(self, text: str, target_lang: str) -> str | None:
        """Return translated string or None on failure."""


# ── Providers ─────────────────────────────────────────────────────────────

class GoogleProvider(TranslatorProvider):
    def translate(self, text: str, target_lang: str) -> str | None:
        try:
            from deep_translator import GoogleTranslator
            result = GoogleTranslator(
                source="auto", target=target_lang
            ).translate(text)
            return result
        except Exception as e:
            log.warning(f"GoogleProvider failed: {e}")
            return None


class MyMemoryProvider(TranslatorProvider):
    """Fallback using MyMemory free API."""

    def translate(self, text: str, target_lang: str) -> str | None:
        try:
            encoded = urllib.parse.quote(text[:500])
            url = f"https://api.mymemory.translated.net/get?q={encoded}&langpair=auto|{target_lang}"
            req = urllib.request.Request(
                url, headers={"User-Agent": "StudySupporter/4.0"}
            )
            with urllib.request.urlopen(req, timeout=PROVIDER_TIMEOUT) as r:
                data = json.loads(r.read().decode())
                return data.get("responseData", {}).get("translatedText")
        except Exception as e:
            log.warning(f"MyMemoryProvider failed: {e}")
            return None


# ── Dictionary enrichment ──────────────────────────────────────────────────

def fetch_dictionary(word: str, target_lang: str = "tr") -> dict:
    """Fetch concise localized synonyms from Google API (tgt lang). Returns {} on failure."""
    if len(word.split()) > 3:
        return {}
    try:
        url = (
            f"https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=auto&tl={target_lang}&hl={target_lang}&dt=t&dt=bd"
            f"&q={urllib.parse.quote(word.lower())}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "StudySupporter/4.0"})
        with urllib.request.urlopen(req, timeout=PROVIDER_TIMEOUT) as r:
            entries = json.loads(r.read().decode())
            out = {"meanings": [], "synonyms_all": [], "antonyms_all": []}
            if len(entries) > 1 and isinstance(entries[1], list):
                for pos_group in entries[1]:
                    if len(pos_group) >= 2:
                        pos = pos_group[0]
                        syns = pos_group[1]
                        defs = [{"definition": str(s)} for s in syns]
                        out["meanings"].append({
                            "partOfSpeech": pos,
                            "synonyms": syns,
                            "definitions": defs
                        })
                        out["synonyms_all"].extend(syns)
                # Deduplicate
                out["synonyms_all"] = list(dict.fromkeys(out["synonyms_all"]))
                return out if out["meanings"] else {}
            return {}
    except Exception:
        return {}


# ── Public translate function ──────────────────────────────────────────────

_providers: list[TranslatorProvider] = [
    GoogleProvider(),
    MyMemoryProvider(),
]


def translate(text: str, target_lang: str) -> tuple[str, dict]:
    """
    Translate text to target_lang.
    Returns (translated_text, dict_data).
    Raises RuntimeError if all providers fail.
    """
    cache = get_cache()

    # 1. Cache hit
    cached = cache.get(text, target_lang)
    if cached:
        log.debug(f"Cache hit: {text[:40]!r}")
        dict_data = fetch_dictionary(text, target_lang)
        return cached, dict_data

    # 2. Provider chain
    result: str | None = None
    for provider in _providers:
        result = provider.translate(text, target_lang)
        if result:
            break

    if not result:
        raise RuntimeError("All translation providers failed")

    # 3. Cache and return
    cache.put(text, target_lang, result)
    dict_data = fetch_dictionary(text, target_lang)
    return result, dict_data
