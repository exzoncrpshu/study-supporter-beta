"""
Spaced Repetition Engine — SQLite Cache & Async Writes
"""
import os
import datetime
import math
import sqlite3

from PySide6.QtCore import QRunnable, QThreadPool, QObject, Signal

from infra.config import APP_DATA_DIR
from infra.logger import get_logger

log = get_logger("spaced_rep")
DB_FILE = os.path.join(APP_DATA_DIR, "study_supporter.db")

class SRWriter(QRunnable):
    def __init__(self, queries: list[tuple[str, tuple]]):
        super().__init__()
        self.queries = queries

    def run(self):
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            for query, params in self.queries:
                c.execute(query, params)
            conn.commit()
            conn.close()
        except Exception as e:
            log.error(f"SRWriter failed: {e}")

class SpacedRepetition:
    """FSRS-based spaced repetition engine using SQLite with memory cache."""
    
    def __init__(self):
        self._data: dict[str, dict] = {}
        self._load()

    def _key(self, word: str, lang: str) -> str:
        return f"{self._clean_text(word).lower()}::{lang.lower()}"

    def _clean_text(self, text: str) -> str:
        if not text: return ""
        return text.strip("-.,!?;:\"'()[]{} \n\r\t")

    def _is_valid_for_learning(self, word: str, translated: str) -> bool:
        w = self._clean_text(word)
        t = self._clean_text(translated)
        if not w or not t: return False
        if len(w) > 40 or len(t) > 60: return False
        if len(w.split()) > 4: return False
        return True

    def _load(self):
        """Loads all words from SQLite into memory cache on startup."""
        if not os.path.exists(DB_FILE):
            from core.db_migration import migrate_if_needed
            migrate_if_needed()
            
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT * FROM words")
            for row in c.fetchall():
                d = dict(row)
                key = self._key(d["word"], d["language"])
                self._data[key] = {
                    "id": d["id"],
                    "word": d["word"],
                    "translated": d["translation"],
                    "lang": d["language"],
                    "state": d["state"],
                    "stability": d["stability"],
                    "difficulty": d["difficulty"],
                    "next_review": d["next_review"],
                    "interval": 0 # Estimated
                }
            conn.close()
        except Exception as e:
            log.error(f"Failed to load SQLite db: {e}")

    def ensure_word(self, word: str, translated: str, lang: str):
        if not self._is_valid_for_learning(word, translated):
            return
            
        w_clean = self._clean_text(word)
        t_clean = self._clean_text(translated)
        key = self._key(w_clean, lang)
        
        if key not in self._data:
            now = datetime.date.today().isoformat()
            self._data[key] = {
                "word": w_clean,
                "translated": t_clean,
                "lang": lang,
                "state": 0,
                "stability": 0.0,
                "difficulty": 5.0,
                "next_review": now,
                "interval": 0
            }
            query = '''INSERT OR IGNORE INTO words 
                (word, translation, language, state, stability, difficulty, next_review, added_at) 
                VALUES (?, ?, ?, 0, 0.0, 5.0, ?, ?)'''
            QThreadPool.globalInstance().start(SRWriter([(query, (w_clean, t_clean, lang, now, now))]))

    def update_word(self, word: str, lang: str, grade: int, answer_ms: int = 0):
        w_clean = self._clean_text(word)
        key = self._key(w_clean, lang)
        
        if key not in self._data:
            return

        d = self._data[key]
        state = d.get("state", 0)
        s = d.get("stability", 0.0)
        df = d.get("difficulty", 5.0)
        
        if state == 0 or state == 1:
            if grade == 1: s, df, state = 0.5, min(10.0, df + 2.0), 1
            elif grade == 2: s, df, state = 1.0, min(10.0, df + 1.0), 1
            elif grade == 3: s, df, state = 2.0, max(1.0, df - 1.0), 2
            else: s, df, state = 4.0, max(1.0, df - 2.0), 2
        else:
            if grade == 1: s, df, state = max(0.5, s * 0.2), min(10.0, df + 2.0), 3
            elif grade == 2: s, df, state = s * 1.2, min(10.0, df + 1.0), 2
            elif grade == 3: s, df, state = s * (1 + math.exp(-df / 5.0)), max(1.0, df - 1.0), 2
            else: s, df, state = s * (1 + math.exp(-df / 5.0)) * 1.5, max(1.0, df - 2.0), 2

        interval = int(round(s))
        if interval < 1 and state in (2, 3): interval = 1
        next_date = (datetime.date.today() + datetime.timedelta(days=interval)).isoformat()
        
        d["state"], d["stability"], d["difficulty"], d["next_review"], d["interval"] = state, s, df, next_date, interval
        
        wid = d.get("id")
        queries = []
        if wid is not None:
            queries.append(('''UPDATE words SET state=?, stability=?, difficulty=?, next_review=? WHERE id=?''', 
             (state, s, df, next_date, wid)))
            queries.append(('''INSERT INTO reviews (word_id, grade, answer_ms, reviewed_at) VALUES (?, ?, ?, ?)''',
             (wid, grade, answer_ms, datetime.datetime.now().isoformat())))
        else:
            # Fallback if id wasn't loaded (e.g. newly added this session)
            queries.append(('''UPDATE words SET state=?, stability=?, difficulty=?, next_review=? WHERE word=? AND language=?''', 
             (state, s, df, next_date, w_clean, lang)))
             
        QThreadPool.globalInstance().start(SRWriter(queries))

    def sync_with_notebook(self, notebook_items: list[dict]):
        nb_keys = set()
        valid_nb = []
        for item in notebook_items:
            orig, trans = item.get("original", ""), item.get("translated", "")
            if self._is_valid_for_learning(orig, trans):
                nb_keys.add(self._key(orig, item.get("lang", "en")))
                valid_nb.append(item)
                
        keys_to_remove = [k for k in self._data if k not in nb_keys]
        queries = []
        
        for k in keys_to_remove:
            wid = self._data[k].get("id")
            if wid: queries.append(("DELETE FROM words WHERE id=?", (wid,)))
            del self._data[k]
            
        now = datetime.date.today().isoformat()
        for item in valid_nb:
            w_clean = self._clean_text(item.get("original", ""))
            t_clean = self._clean_text(item.get("translated", ""))
            lang = item.get("lang", "en")
            key = self._key(w_clean, lang)
            if key not in self._data:
                self._data[key] = {
                    "word": w_clean, "translated": t_clean, "lang": lang,
                    "state": 0, "stability": 0.0, "difficulty": 5.0, "next_review": now, "interval": 0
                }
                queries.append(('''INSERT OR IGNORE INTO words 
                    (word, translation, language, state, stability, difficulty, next_review, added_at) 
                    VALUES (?, ?, ?, 0, 0.0, 5.0, ?, ?)''', (w_clean, t_clean, lang, now, now)))
                    
        if queries:
            QThreadPool.globalInstance().start(SRWriter(queries))

    def get_due_words(self, limit: int = 20) -> list[dict]:
        today = datetime.date.today().isoformat()
        due = []
        for key, data in self._data.items():
            if data.get("next_review", today) <= today:
                due.append({**data, "_key": key})
        due.sort(key=lambda x: (x.get("state", 0), x.get("stability", 0.0)))
        return due[:limit]

    def get_stats(self) -> dict:
        today = datetime.date.today().isoformat()
        total = len(self._data)
        due_count = sum(1 for d in self._data.values() if d.get("next_review", today) <= today)
        mastered = sum(1 for d in self._data.values() if d.get("stability", 0.0) >= 14)
        box_counts = {1:0, 2:0, 3:0, 4:0, 5:0}
        for d in self._data.values():
            s = d.get("stability", 0.0)
            if s <= 1: box = 1
            elif s <= 3: box = 2
            elif s <= 6: box = 3
            elif s <= 13: box = 4
            else: box = 5
            box_counts[box] += 1

        return {
            "total": total,
            "due_today": due_count,
            "reviewed_today": 0, # Cannot compute easily without querying reviews table
            "mastered": mastered,
            "box_counts": box_counts,
        }

    def get_struggle_words(self, limit: int = 20) -> list[dict]:
        words = [{**d, "_key": k} for k, d in self._data.items()]
        words.sort(key=lambda x: (-x.get("difficulty", 5.0), x.get("stability", 0.0)))
        return words[:limit]

    def get_all_words(self) -> list[dict]:
        return [{**d, "_key": k} for k, d in self._data.items()]

    def grade_word(self, key: str, old_grade: int):
        if key not in self._data: return
        if old_grade <= 1: grade = 1
        elif old_grade <= 3: grade = 2
        elif old_grade == 4: grade = 3
        else: grade = 4
        d = self._data[key]
        self.update_word(d["word"], d["lang"], grade)

    def mark_correct(self, key: str):
        self.grade_word(key, 4)

    def mark_wrong(self, key: str):
        self.grade_word(key, 1)
