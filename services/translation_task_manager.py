"""
Translation Task Manager Handles API quota optimization by cancelling stale translation requests.
"""
from PySide6.QtCore import QObject, Signal, QThread
import time

class TranslationTask(QThread):
    done = Signal(str, str, int, int, dict, str, str)
    error = Signal(str)

    def __init__(self, text, x, y, context_sentence, context_app_title, cfg):
        super().__init__()
        self.text = text
        self.x = x
        self.y = y
        self.context_sentence = context_sentence
        self.context_app_title = context_app_title
        self.cfg = cfg
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        if self._is_cancelled: return
        try:
            from core.translation_engine import translate
            result, dict_data = translate(self.text, self.cfg.lang)
            if self._is_cancelled: return
            self.done.emit(self.text, result, self.x, self.y, dict_data, self.context_sentence, self.context_app_title)
        except Exception as e:
            if not self._is_cancelled:
                self.error.emit(str(e))

class TranslationTaskManager(QObject):
    """
    Centralized Task Manager.
    If a new request comes in, the old running request is cancelled to save UI lag and avoid race conditions.
    """
    done = Signal(str, str, int, int, dict, str, str)
    error = Signal(str)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self._current_task = None

    def request(self, text, x, y, context_sentence="", context_app_title=""):
        # İptal et (Cancellable) - Debouncing
        if self._current_task and self._current_task.isRunning():
            self._current_task.cancel()
            self._current_task.wait() # Wait cleanly

        self._current_task = TranslationTask(text, x, y, context_sentence, context_app_title, self.cfg)
        self._current_task.done.connect(self.done.emit)
        self._current_task.error.connect(self.error.emit)
        self._current_task.start()
