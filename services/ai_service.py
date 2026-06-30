"""
AI Service — Google Gemini Integration

Provides contextual translation analysis and example sentence generation.
"""
import os
from google import genai
from PySide6.QtCore import QObject, Signal, QThread

from infra.logger import get_logger
from infra.config import ConfigManager

log = get_logger("ai_service")


class AIAnalysisWorker(QThread):
    analysis_ready = Signal(str, str, str)
    error = Signal(str)

    def __init__(self, client, word: str, context_sentence: str, target_lang: str):
        super().__init__()
        self.client = client
        self.word = word
        self.context_sentence = context_sentence
        self.target_lang = target_lang

    def run(self):
        prompt = f"""
        You are a language tutor. The user is learning a language and encountered the word '{self.word}' in the following context: "{self.context_sentence}".
        The user's native/target language for explanation is {self.target_lang}.
        
        Please provide:
        1. Contextual meaning: Briefly explain what '{self.word}' means specifically in this context.
        2. Example sentence: Provide one simple, natural example sentence using the word '{self.word}', and its translation in {self.target_lang}.
        
        Format your response exactly as follows (no markdown, just plain text with these prefixes):
        CONTEXT: [your contextual meaning here]
        EXAMPLE: [your example sentence here]
        """
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            text = response.text
            
            context = ""
            example = ""
            for line in text.splitlines():
                if line.startswith("CONTEXT:"):
                    context = line.replace("CONTEXT:", "").strip()
                elif line.startswith("EXAMPLE:"):
                    example = line.replace("EXAMPLE:", "").strip()
            
            if context and example:
                self.analysis_ready.emit(self.word, context, example)
            else:
                self.error.emit("AI returned invalid format.")
        except Exception as e:
            log.warning(f"AI analysis failed: {e}")
            self.error.emit(str(e))


class AIDistractorWorker(QThread):
    distractors_ready = Signal(str, list)
    error = Signal(str)

    def __init__(self, client, word: str, target_lang: str):
        super().__init__()
        self.client = client
        self.word = word
        self.target_lang = target_lang

    def run(self):
        prompt = f"""
        Generate exactly 3 incorrect but plausible translation options (distractors) in {self.target_lang} for the word '{self.word}'.
        They should be similar in length and category to the real translation of '{self.word}'.
        Return ONLY the 3 words/phrases, separated by commas. No extra text or formatting.
        """
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            text = response.text.strip()
            distractors = [d.strip() for d in text.split(",") if d.strip()]
            if len(distractors) >= 3:
                self.distractors_ready.emit(self.word, distractors[:3])
            else:
                self.error.emit("AI returned insufficient distractors.")
        except Exception as e:
            log.warning(f"AI distractors failed: {e}")
            self.error.emit(str(e))


class AIService(QObject):
    """Handles communications with Google Gemini API safely via QThread."""
    
    analysis_ready = Signal(str, str, str) # word, context, example
    error = Signal(str)
    distractors_ready = Signal(str, list) # word, distractors list

    def __init__(self, cfg: ConfigManager):
        super().__init__()
        self.cfg = cfg
        self._configured = False
        self.client = None
        self._workers = []
        self._configure()

    def _configure(self):
        api_key = self.cfg.get("gemini_api_key", "").strip()
        if api_key and api_key != "YOUR_GEMINI_API_KEY_HERE":
            try:
                self.client = genai.Client(api_key=api_key)
                self._configured = True
            except Exception as e:
                log.warning(f"Failed to configure Gemini API: {e}")
                self._configured = False
                self.client = None
        else:
            self._configured = False
            self.client = None

    def request_analysis(self, word: str, context_sentence: str, target_lang: str):
        if not self._configured:
            self._configure()
            if not self._configured:
                self.error.emit("API Anahtarı eksik. Ayarlar > Yapay Zeka Entegrasyonu kısmından ekleyin.")
                return

        worker = AIAnalysisWorker(self.client, word, context_sentence, target_lang)
        worker.analysis_ready.connect(self.analysis_ready.emit)
        worker.error.connect(self.error.emit)
        worker.finished.connect(lambda w=worker: self._cleanup_worker(w))
        self._workers.append(worker)
        worker.start()

    def request_distractors(self, word: str, target_lang: str):
        if not self._configured:
            self._configure()
            if not self._configured:
                self.error.emit("API Key missing")
                return
        
        worker = AIDistractorWorker(self.client, word, target_lang)
        worker.distractors_ready.connect(self.distractors_ready.emit)
        worker.error.connect(self.error.emit)
        worker.finished.connect(lambda w=worker: self._cleanup_worker(w))
        self._workers.append(worker)
        worker.start()

    def _cleanup_worker(self, worker):
        if worker in self._workers:
            self._workers.remove(worker)
        worker.deleteLater()
        
    def shutdown(self):
        """Safely wait and terminate all active AI workers on app quit."""
        for worker in self._workers:
            if worker.isRunning():
                worker.quit()
                worker.wait(1000)
        self._workers.clear()
