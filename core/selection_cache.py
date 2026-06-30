"""
Selection Cache — Fingerprint-based Deduplication.
"""
import time
import hashlib

class SelectionCache:
    def __init__(self, cooldown_seconds: float = 2.0):
        self._cache = {}
        self.cooldown = cooldown_seconds

    def _hash(self, text: str, app_title: str) -> str:
        h = hashlib.sha256()
        h.update(text.strip().lower().encode('utf-8'))
        h.update(app_title.encode('utf-8'))
        return h.hexdigest()

    def is_duplicate(self, text: str, app_title: str) -> bool:
        """
        Returns True if this exact text from this app was processed recently.
        Otherwise, caches it and returns False.
        """
        now = time.perf_counter()
        # Clean expired
        self._cache = {k: v for k, v in self._cache.items() if now - v < self.cooldown}
        
        fingerprint = self._hash(text, app_title)
        if fingerprint in self._cache:
            return True
            
        self._cache[fingerprint] = now
        return False
