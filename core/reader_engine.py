# core/reader_engine.py
import sqlite3
import datetime
import json
import re
from typing import List, Dict, Optional
from PySide6.QtCore import QRunnable, QThreadPool

class _ProgressWriter(QRunnable):
    def __init__(self, db_path: str, text_id: int, page: int, paragraph: int, scroll_pos: float, read_percent: float):
        super().__init__()
        self.db_path = db_path
        self.text_id = text_id
        self.page = page
        self.paragraph = paragraph
        self.scroll_pos = scroll_pos
        self.read_percent = read_percent

    def run(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                now = datetime.datetime.utcnow().isoformat()
                
                # Check if progress exists
                c.execute("SELECT id FROM reader_progress WHERE text_id = ?", (self.text_id,))
                row = c.fetchone()
                if row:
                    c.execute("""
                        UPDATE reader_progress
                        SET last_page = ?, last_paragraph = ?, scroll_position = ?, read_percent = ?, last_opened = ?
                        WHERE text_id = ?
                    """, (self.page, self.paragraph, self.scroll_pos, self.read_percent, now, self.text_id))
                else:
                    c.execute("""
                        INSERT INTO reader_progress (text_id, last_page, last_paragraph, scroll_position, read_percent, last_opened)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (self.text_id, self.page, self.paragraph, self.scroll_pos, self.read_percent, now))
                conn.commit()
        except Exception as e:
            print(f"[ReaderEngine] save_progress error: {e}")

class ReaderEngine:
    def __init__(self, db_path: str, sr_engine):
        self.db_path = db_path
        self.sr_engine = sr_engine
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("""
                CREATE TABLE IF NOT EXISTS reader_texts (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    title       TEXT NOT NULL,
                    source_path TEXT,
                    content     TEXT NOT NULL,
                    total_pages INTEGER DEFAULT 1,
                    added_at    TEXT NOT NULL
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS reader_progress (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    text_id         INTEGER NOT NULL REFERENCES reader_texts(id),
                    last_page       INTEGER DEFAULT 1,
                    last_paragraph  INTEGER DEFAULT 0,
                    scroll_position REAL DEFAULT 0.0,
                    read_percent    REAL DEFAULT 0.0,
                    last_opened     TEXT NOT NULL
                )
            """)
            conn.commit()

    def import_pdf(self, file_path: str) -> int:
        import fitz
        doc = fitz.open(file_path)
        pages = []
        for i in range(len(doc)):
            page_text = doc[i].get_text("text")
            pages.append(page_text)
        
        content_json = json.dumps(pages, ensure_ascii=False)
        title = file_path.split("/")[-1].split("\\")[-1]
        now = datetime.datetime.utcnow().isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("""
                INSERT INTO reader_texts (title, source_path, content, total_pages, added_at)
                VALUES (?, ?, ?, ?, ?)
            """, (title, file_path, content_json, len(pages), now))
            text_id = c.lastrowid
            conn.commit()
            
        return text_id

    def get_library(self) -> List[Dict]:
        items = []
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("""
                SELECT t.id, t.title, t.total_pages, p.read_percent
                FROM reader_texts t
                LEFT JOIN reader_progress p ON t.id = p.text_id
                ORDER BY p.last_opened DESC NULLS LAST, t.id DESC
            """)
            for row in c.fetchall():
                items.append({
                    "id": row["id"],
                    "title": row["title"],
                    "total_pages": row["total_pages"],
                    "read_percent": row["read_percent"] if row["read_percent"] is not None else 0.0
                })
        return items

    def _get_page_text(self, text_id: int, page_number: int) -> str:
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("SELECT content FROM reader_texts WHERE id = ?", (text_id,))
            row = c.fetchone()
            if not row:
                return ""
            try:
                pages = json.loads(row[0])
                if 0 <= page_number < len(pages):
                    return pages[page_number]
            except:
                pass
        return ""

    def render_page_html(self, text_id: int, page_number: int) -> str:
        text = self._get_page_text(text_id, page_number)
        if not text:
            return ""

        # Use SR Engine cache
        sr_cache = self.sr_engine._data if hasattr(self.sr_engine, "_data") else {}

        # Split into sentences roughly
        sentences = re.split(r'(?<=[.!?])\s+', text)
        html_paragraphs = []

        # Split by newlines first to keep paragraph structure
        paragraphs = text.split("\n\n")
        
        s_idx = 0
        for para in paragraphs:
            para = para.replace("\n", " ")
            para_sentences = re.split(r'(?<=[.!?])\s+', para)
            
            p_html = []
            for sentence in para_sentences:
                if not sentence.strip():
                    continue
                
                # Tokenize words inside sentence
                tokens = re.split(r"(\b[a-zA-Z'-]+\b)", sentence)
                s_html = ""
                for token in tokens:
                    if re.match(r"^[a-zA-Z'-]+$", token):
                        lower_word = token.lower()
                        state_style = ""
                        if lower_word in sr_cache:
                            state = sr_cache[lower_word].get("state", -1)
                            if state == 0:
                                state_style = 'style="border-bottom: 2px solid #FFA500;"'
                            elif state == 1:
                                state_style = 'style="background-color: rgba(255,220,0,0.3);"'
                            elif state == 2:
                                state_style = 'style="background-color: rgba(80,200,100,0.25);"'
                            elif state == 3:
                                state_style = 'style="background-color: rgba(220,60,60,0.3);"'
                        
                        s_html += f'<a href="word::{token}::{s_idx}" {state_style} style="text-decoration: none; color: inherit;">{token}</a>'
                    else:
                        s_html += token.replace("<", "&lt;").replace(">", "&gt;")
                p_html.append(s_html)
                s_idx += 1
                
            html_paragraphs.append("<p>" + " ".join(p_html) + "</p>")

        return "".join(html_paragraphs)

    def get_sentence_for_word(self, text_id: int, page: int, word: str) -> str:
        text = self._get_page_text(text_id, page)
        text = text.replace("\n", " ")
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Fallback: finding first sentence containing word
        word_lower = word.lower()
        for sentence in sentences:
            if re.search(rf'\b{re.escape(word_lower)}\b', sentence.lower()):
                return sentence.strip()
        return ""

    def save_progress(self, text_id: int, page: int, paragraph: int, scroll_pos: float, read_percent: float):
        worker = _ProgressWriter(self.db_path, text_id, page, paragraph, scroll_pos, read_percent)
        QThreadPool.globalInstance().start(worker)

    def get_progress(self, text_id: int) -> dict:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT * FROM reader_progress WHERE text_id = ?", (text_id,))
            row = c.fetchone()
            if row:
                return dict(row)
        return {"last_page": 0, "last_paragraph": 0, "scroll_position": 0.0, "read_percent": 0.0}
