"""
Data models: Notebook Pure data — no Qt imports, no network.

Crash resilience with atomic writes, .tmp/.bak recovery, retry logic.
"""
import json
import os
import datetime

from infra.config import NOTEBOOK_FILE, POS_TR
from infra.atomic_writer import atomic_write_json, recover_from_tmp
from infra.logger import get_logger

log = get_logger("notebook")

_MAX_WRITE_RETRIES = 3


class Notebook:
    def __init__(self):
        self.items: list[dict] = []
        
        recover_from_tmp(NOTEBOOK_FILE)
        
        if os.path.exists(NOTEBOOK_FILE):
            try:
                with open(NOTEBOOK_FILE, "r", encoding="utf-8") as f:
                    self.items = json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                log.error(f"Notebook JSON corrupted: {e}")
                # Try .bak fallback
                bak = NOTEBOOK_FILE + ".bak"
                if os.path.exists(bak):
                    try:
                        with open(bak, "r", encoding="utf-8") as f:
                            self.items = json.load(f)
                        log.info("Restored notebook from .bak")
                    except Exception:
                        log.error("Backup also corrupted, starting fresh")
                        self.items = []
            except Exception as e:
                log.error(f"Notebook load error: {e}")

    def add(self, original: str, translated: str, lang: str, dict_data: dict | None = None, context_sentence: str = "", context_app_title: str = "") -> bool:
        """Add an entry; returns False if already exists. Raises ValueError if length exceeds limit."""
        if len(original) > 40:
            raise ValueError("Sadece kelime ve kısa öbekler kaydedilebilir")
            
        for e in self.items:
            if e["original"].lower() == original.lower() and e["lang"] == lang:
                return False
        tags = []
        if dict_data and "meanings" in dict_data:
            tags = list({
                POS_TR.get(m.get("partOfSpeech", ""), m.get("partOfSpeech", ""))
                for m in dict_data["meanings"]
            })
        # Auto-tagging logic based on app title
        if context_app_title:
            title_lower = context_app_title.lower()
            if any(x in title_lower for x in ["chrome", "edge", "brave", "firefox", "opera"]):
                tags.append("Web")
            elif any(x in title_lower for x in ["code", "pycharm", "intellij", "studio"]):
                tags.append("Yazılım")
            elif any(x in title_lower for x in ["acrobat", "pdf", "word", "excel"]):
                tags.append("Döküman")

        self.items.insert(0, {
            "original":   original,
            "translated": translated,
            "lang":       lang,
            "tags":       list(set(tags)),
            "date":       datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "notes":      "",
            "context":    context_sentence,
            "app":        context_app_title,
        })
        self._write()
        return True

    def remove(self, index: int):
        if 0 <= index < len(self.items):
            self.items.pop(index)
            self._write()

    def set_note(self, index: int, text: str):
        if 0 <= index < len(self.items):
            self.items[index]["notes"] = text
            self._write()

    def _write(self):
        """Atomic write with retry logic."""
        for attempt in range(1, _MAX_WRITE_RETRIES + 1):
            success = atomic_write_json(NOTEBOOK_FILE, self.items)
            if success:
                return
            log.warning(f"Notebook write attempt {attempt}/{_MAX_WRITE_RETRIES} failed")
        
        log.error("All notebook write attempts failed!")
