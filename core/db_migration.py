import os
import json
import sqlite3
import datetime
from infra.config import APP_DATA_DIR
from infra.logger import get_logger

log = get_logger("db_migration")

DB_FILE = os.path.join(APP_DATA_DIR, "study_supporter.db")
JSON_FILE = os.path.join(APP_DATA_DIR, "spaced_repetition.json")

def migrate_if_needed():
    """Migrates spaced_repetition.json to SQLite db quietly."""
    log.info(f"Database path: {DB_FILE}")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        word TEXT NOT NULL,
        translation TEXT,
        language TEXT,
        state INTEGER DEFAULT 0,
        stability REAL DEFAULT 0.0,
        difficulty REAL DEFAULT 0.0,
        next_review TEXT,
        added_at TEXT,
        UNIQUE(word, language)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        word_id INTEGER REFERENCES words(id) ON DELETE CASCADE,
        grade INTEGER,
        answer_ms INTEGER,
        reviewed_at TEXT
    )''')
    conn.commit()

    if os.path.exists(JSON_FILE):
        log.info("Starting migration from JSON to SQLite...")
        try:
            with open(JSON_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            for key, val in data.items():
                c.execute('''INSERT OR IGNORE INTO words 
                    (word, translation, language, state, stability, difficulty, next_review, added_at) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                    (val.get('word',''), val.get('translated',''), val.get('lang','en'),
                     val.get('state',0), val.get('stability',0.0), val.get('difficulty',5.0),
                     val.get('next_review', datetime.datetime.now(datetime.timezone.utc).isoformat()),
                     datetime.datetime.now(datetime.timezone.utc).isoformat())
                )
            conn.commit()
            
            bak_file = JSON_FILE + ".bak"
            if os.path.exists(bak_file):
                os.remove(bak_file)
            os.rename(JSON_FILE, bak_file)
            log.info("Migration successful.")
        except Exception as e:
            log.error(f"Migration failed: {e}")
            conn.rollback()
    conn.close()
