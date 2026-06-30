"""
Audio Service — PySide6-compatible pronunciation playback.

Fix: Uses QMediaPlayer + QMediaContent (PySide6), NOT QAudioOutput (PyQt6-only).
DictionaryAPI audio is primary source. Google TTS removed (rate-limited).
"""
from __future__ import annotations
from infra.logger import get_logger

log = get_logger("audio")


class AudioService:
    def __init__(self):
        self._player = None
        self._tts = None
        self._url_cache: dict[str, str] = {}
        self._sfx = {}
        self._sfx_dir = ""

    # ── Lazy init ──────────────────────────────────────────────────────────

    def _ensure_player(self):
        if self._player is not None:
            return
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QSoundEffect, QAudioOutput
            from PySide6.QtCore import QUrl
            
            try:
                from PySide6.QtTextToSpeech import QTextToSpeech
                self._tts = QTextToSpeech()
                log.debug("QTextToSpeech initialised")
            except ImportError:
                log.debug("QTextToSpeech not available")
                
            self._player = QMediaPlayer()
            self._audio_output = QAudioOutput()
            self._audio_output.setVolume(1.0)  # Qt6: 0.0 to 1.0
            self._player.setAudioOutput(self._audio_output)
            log.debug("QMediaPlayer initialised (PySide6/Qt6)")
            
            # Init SFX
            import os, tempfile, wave, struct, math
            self._sfx_dir = os.path.join(tempfile.gettempdir(), "study_supporter_sfx")
            os.makedirs(self._sfx_dir, exist_ok=True)
            
            self._sfx["correct"] = QSoundEffect()
            self._sfx["correct"].setSource(QUrl.fromLocalFile(self._get_or_create_wav("correct", 880, 0.15)))
            
            self._sfx["wrong"] = QSoundEffect()
            self._sfx["wrong"].setSource(QUrl.fromLocalFile(self._get_or_create_wav("wrong", 220, 0.2)))
            
        except Exception as e:
            log.warning(f"Audio init failed: {e}")

    def _get_or_create_wav(self, name: str, freq: float, duration: float) -> str:
        import os, wave, struct, math
        path = os.path.join(self._sfx_dir, f"{name}.wav")
        if not os.path.exists(path):
            sample_rate = 44100
            with wave.open(path, 'w') as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(sample_rate)
                # Apply envelope to avoid clicking
                for i in range(int(sample_rate * duration)):
                    t = i / sample_rate
                    # Exponential decay envelope
                    env = math.exp(-t * 10)
                    value = int(32767.0 * env * math.sin(2.0 * math.pi * freq * t))
                    f.writeframesraw(struct.pack('<h', value))
        return path

    # ── Public API ─────────────────────────────────────────────────────────

    def play(self, word: str, dict_data: dict | None = None, lang: str = "en"):
        """Play pronunciation for word."""
        self._ensure_player()
        if self._player is None:
            return

        url = self._resolve_url(word, dict_data, lang)
        if not url:
            log.debug(f"No audio URL for: {word!r}, trying TTS fallback")
            if self._tts:
                from PySide6.QtCore import QLocale
                loc = QLocale(lang)
                self._tts.setLocale(loc)
                for voice in self._tts.availableVoices():
                    if voice.locale().language() == loc.language():
                        self._tts.setVoice(voice)
                        break
                self._tts.say(word)
            return

        try:
            from PySide6.QtCore import QUrl
            self._player.setSource(QUrl(url))
            self._player.play()
        except Exception as e:
            log.warning(f"Audio playback error: {e}")

    def play_sfx(self, type_: str):
        """Play a sound effect: 'correct' or 'wrong'."""
        self._ensure_player()
        if type_ in self._sfx:
            self._sfx[type_].play()

    # ── Private ────────────────────────────────────────────────────────────

    def _resolve_url(self, word: str, dict_data: dict | None, lang: str = "en") -> str | None:
        key = f"{word.lower()}_{lang}"
        if key in self._url_cache:
            return self._url_cache[key]

        url = None
        if dict_data:
            for phoneme in dict_data.get("phonetics", []):
                audio = phoneme.get("audio", "")
                if audio:
                    url = audio if audio.startswith("http") else "https:" + audio
                    break

        if not url:
            import urllib.parse
            encoded = urllib.parse.quote(word)
            url = f"https://translate.google.com/translate_tts?ie=UTF-8&q={encoded}&tl={lang}&client=tw-ob"

        if url:
            self._url_cache[key] = url
        return url
