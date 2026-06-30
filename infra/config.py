"""
Config & path constants.
Single source of truth for all persisted settings.

6 themes, Inter font, validated config, live-refresh support.
"""
import os, sys, json
from PySide6.QtCore import QObject, Signal

# ── Paths ──────────────────────────────────────────────────────────────────
if getattr(sys, "frozen", False):
    EXE_DIR = os.path.dirname(sys.executable)
else:
    EXE_DIR = os.path.dirname(os.path.abspath(__file__ + "/../../"))

APP_DATA_DIR = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "StudySupporter"
)
os.makedirs(APP_DATA_DIR, exist_ok=True)

CONFIG_FILE   = os.path.join(APP_DATA_DIR, "config.json")
NOTEBOOK_FILE = os.path.join(APP_DATA_DIR, "notebook.json")
STATS_FILE    = os.path.join(APP_DATA_DIR, "stats.json")
CRASH_LOG     = os.path.join(APP_DATA_DIR, "crash_log.txt")

# ── Import design tokens ──────────────────────────────────────────────────
from ui.design_tokens import THEMES as _TOKEN_THEMES, to_legacy, THEME_ORDER

# ── Build legacy THEMES dict from tokens ──────────────────────────────────
THEMES = {k: to_legacy(v) for k, v in _TOKEN_THEMES.items()}

# ── UI strings ─────────────────────────────────────────────────────────────
UILANG = {
    "tr": {
        "settings": "Ayarlar",
        "notebook": "Defter",
        "stats": "İstatistik",
        "quit": "Çıkış",
        "save": "Kaydet",
        "translate": "Çevir",
        "ready": "Sistem Hazır",
        "no_match": "Bulunamadı",
        "no_match_detail": "Eşleşme bulunamadı",
        "search": "Kelime veya çeviri ara...",
        "export": "Dışa Aktar",
        "import": "İçe Aktar",
        "add_note": "Not ekle...",
        "tgt_lang": "Hedef Dil",
        "app_ui": "Arayüz Dili",
        "tools": "Araçlar",
        "pdf_reader": "PDF Oku",
        "ai_setup": "Yapay Zeka",
        "wizard": "Sihirbaz",
        "auto_start": "Açılışta Başlat",
        "game_mode": "Tam Ekran Modu",
        "apply": "Değişiklikleri Kaydet",
        "saved": "✓ Kaydedildi!",
        "copy": "Kopyala",
        "copied": "✓ Kopyalandı!",
        "delete": "Sil",
        "listen": "Dinle",
        "delete_confirm": "Bu kelimeyi silmek istediğine emin misin?",
        "yes": "Evet",
        "no": "Hayır",
        "words_count": "kelime kaydedildi",
        "no_words": "Henüz kelime eklenmedi",
        "no_words_desc": "Metin seçip çevirmeye başla!",
        "all": "Tümü",
        "today": "Bugün",
        "yesterday": "Dün",
        "this_week": "Bu Hafta",
        "sort_az": "A → Z",
        "sort_za": "Z → A",
        "sort_date": "Tarihe Göre",
        "sort_lang": "Dile Göre",
        "show_more": "▼ Daha Fazla Göster",
        "show_less": "▲ Daha Az Göster",
        "synonyms": "İlgili:",
        "antonyms": "Zıt:",
        "very_common": "Çok Yaygın",
        "common": "Yaygın",
        "rare": "Nadir",
        # Settings groups
        "group_translation": "🌐 ÇEVİRİ",
        "group_appearance": "🎨 GÖRÜNÜM",
        "group_system": "⚡ SİSTEM",
        "desc_target_lang": "Çevirinin yapılacağı hedef dil",
        "desc_ui_lang": "Uygulama arayüz dili",
        "desc_theme": "Uygulama teması",
        "desc_auto_start": "Windows açılışında otomatik çalıştır",
        "desc_game_mode": "Oyun ve sunum modunda popup'ları engeller",
        "theme": "Tema",
        "dash_struggle": "Zorlanılanlar",
        "dash_timeline": "Aktivite",
        "dash_langs": "Diller",
        "dash_this_week": "Bu hafta:",
        "dash_most_srch": "En çok aranan:",
        "dash_avg": "Günlük ortalama:",
        "dash_this_month": "Bu ay:",
        "dash_no_struggle": "Henüz zorlanan kelime yok.\nÇevirmeye devam et!",
        "dash_no_timeline": "Henüz veri yok.\nÇeviri yapmaya başla!",
        "dash_no_langs": "Henüz dil verisi yok.",
        "feedback_title": "📬 GERİ BİLDİRİM",
        "feedback_placeholder": "Öneri, hata veya görüşünüzü yazın...",
        "feedback_send": "Gönder",
        "feedback_sent": "✓ Gönderildi! Teşekkürler.",
        "backup": "Yedekle",
        "restore": "Geri Yükle",
        "backup_done": "✓ Yedek alındı!",
        "restore_done": "✓ Geri yüklendi!",
        "group_data": "💾 VERİ YÖNETİMİ",
        "show_dashboard": "Başlangıçta Dashboard'ı Göster",
        "auto_start": "Windows Açılışında Başlat",
        "game_mode": "Tam Ekran Modu",
        "popup_duration": "Popup Kapanma Süresi",
        "desc_popup_duration": "Çeviri penceresinin açık kalma süresi (sn)",
        "learning_modules": "Öğrenme Modülleri",
        "quiz_title": "Kelime Quiz",
        "quiz_desc": "Öğrendiklerini test et",
        "fc_title": "Flashcard",
        "fc_desc": "Hızlı kelime ezberi",
        "match_title": "Eşleştirme Oyunu",
        "match_desc": "Eğlenerek pekiştir",
        "tools": "Araçlar"
    },
    "en": {
        "settings": "Settings",
        "notebook": "Notebook",
        "stats": "Stats",
        "quit": "Quit",
        "save": "Save",
        "translate": "Translate",
        "ready": "System Ready",
        "no_match": "No match",
        "search": "Search words or translations...",
        "export": "Export",
        "import": "Import",
        "add_note": "Add a note...",
        "tgt_lang": "Target Language",
        "app_ui": "UI Language",
        "show_dashboard": "Show Dashboard on Startup",
        "auto_start": "Launch at Startup",
        "game_mode": "Fullscreen Mode",
        "apply": "Save Changes",
        "saved": "✓ Saved!",
        "copy": "Copy",
        "copied": "✓ Copied!",
        "delete": "Delete",
        "listen": "Listen",
        "delete_confirm": "Are you sure you want to delete this word?",
        "yes": "Yes",
        "no": "No",
        "words_count": "words saved",
        "no_words": "No words saved yet",
        "no_words_desc": "Start by selecting and translating text!",
        "all": "All",
        "today": "Today",
        "yesterday": "Yesterday",
        "this_week": "This Week",
        "sort_az": "A → Z",
        "sort_za": "Z → A",
        "sort_date": "By Date",
        "sort_lang": "By Language",
        "show_more": "▼ Show More",
        "show_less": "▲ Show Less",
        "synonyms": "Synonyms:",
        "antonyms": "Antonyms:",
        "very_common": "Very Common",
        "common": "Common",
        "rare": "Rare",
        # Settings groups
        "group_translation": "🌐 TRANSLATION",
        "group_appearance": "🎨 APPEARANCE",
        "group_system": "⚡ SYSTEM",
        "desc_target_lang": "The target language for translations",
        "desc_ui_lang": "Application interface language",
        "desc_theme": "Application theme",
        "desc_auto_start": "Automatically launch on Windows startup",
        "desc_game_mode": "Suppresses popups in fullscreen apps",
        "theme": "Theme",
        "dash_struggle": "Struggles",
        "dash_timeline": "Timeline",
        "dash_langs": "Languages",
        "dash_this_week": "This week:",
        "dash_most_srch": "Most searched:",
        "dash_avg": "Daily average:",
        "dash_this_month": "This month:",
        "dash_no_struggle": "No struggle data yet.\nKeep translating!",
        "dash_no_timeline": "No data yet.\nStart translating to see your timeline!",
        "dash_no_langs": "No language data yet.",
        "feedback_title": "📬 FEEDBACK",
        "feedback_placeholder": "Write your suggestion, bug report or feedback...",
        "feedback_send": "Send",
        "feedback_sent": "✓ Sent! Thank you.",
        "backup": "Backup",
        "restore": "Restore",
        "backup_done": "✓ Backup created!",
        "restore_done": "✓ Restored!",
        "learning_modules": "Learning Modules",
        "quiz_title": "Vocabulary Quiz",
        "quiz_desc": "Test your knowledge",
        "fc_title": "Flashcards",
        "fc_desc": "Fast memorization",
        "match_title": "Match Game",
        "match_desc": "Learn with fun",
        "tools": "Tools"
    },
    "de": {
        "settings": "Einstellungen",
        "notebook": "Wörterbuch",
        "stats": "Statistik",
        "quit": "Beenden",
        "save": "Speichern",
        "translate": "Übersetzen",
        "ready": "System Bereit",
        "no_match": "Nicht gefunden",
        "search": "Wörter oder Übersetzungen suchen...",
        "export": "Exportieren",
        "import": "Importieren",
        "add_note": "Notiz hinzufügen...",
        "tgt_lang": "Zielsprache",
        "app_ui": "Oberflächensprache",
        "auto_start": "Beim Start ausführen",
        "game_mode": "Vollbildmodus",
        "apply": "Änderungen Speichern",
        "saved": "✓ Gespeichert!",
        "copy": "Kopieren",
        "copied": "✓ Kopiert!",
        "delete": "Löschen",
        "listen": "Anhören",
        "delete_confirm": "Möchtest du dieses Wort wirklich löschen?",
        "yes": "Ja",
        "no": "Nein",
        "words_count": "Wörter gespeichert",
        "no_words": "Noch keine Wörter gespeichert",
        "no_words_desc": "Markiere Text und beginne zu übersetzen!",
        "all": "Alle",
        "today": "Heute",
        "yesterday": "Gestern",
        "this_week": "Diese Woche",
        "sort_az": "A → Z",
        "sort_za": "Z → A",
        "sort_date": "Nach Datum",
        "sort_lang": "Nach Sprache",
        "show_more": "▼ Mehr Anzeigen",
        "show_less": "▲ Weniger Anzeigen",
        "synonyms": "Synonyme:",
        "antonyms": "Antonyme:",
        "very_common": "Sehr Häufig",
        "common": "Häufig",
        "rare": "Selten",
        # Settings groups
        "group_translation": "🌐 ÜBERSETZUNG",
        "group_appearance": "🎨 ERSCHEINUNG",
        "group_system": "⚡ SYSTEM",
        "desc_target_lang": "Zielsprache für Übersetzungen",
        "desc_ui_lang": "Sprache der Benutzeroberfläche",
        "desc_theme": "Anwendungsthema",
        "desc_auto_start": "Automatisch beim Windows-Start ausführen",
        "desc_game_mode": "Popups im Vollbildmodus unterdrücken",
        "theme": "Thema",
        "dash_struggle": "Schwierige Wörter",
        "dash_timeline": "Zeitleiste",
        "dash_langs": "Sprachen",
        "dash_this_week": "Diese Woche:",
        "dash_most_srch": "Am häufigsten gesucht:",
        "dash_avg": "Tagesdurchschnitt:",
        "dash_this_month": "Diesen Monat:",
        "dash_no_struggle": "Noch keine schwierigen Wörter.\nÜbersetze weiter!",
        "dash_no_timeline": "Noch keine Daten.\nBeginne mit dem Übersetzen!",
        "dash_no_langs": "Noch keine Sprachdaten.",
        "feedback_title": "📬 FEEDBACK",
        "feedback_placeholder": "Schreibe deinen Vorschlag, Fehlerbericht oder Feedback...",
        "feedback_send": "Senden",
        "feedback_sent": "✓ Gesendet! Danke.",
        "backup": "Sichern",
        "restore": "Wiederherstellen",
        "backup_done": "✓ Backup erstellt!",
        "restore_done": "✓ Wiederhergestellt!",
        "learning_modules": "Lernmodule",
        "quiz_title": "Vokabel-Quiz",
        "quiz_desc": "Teste dein Wissen",
        "fc_title": "Lernkarten",
        "fc_desc": "Schnelles Auswendiglernen",
        "match_title": "Zuordnungsspiel",
        "match_desc": "Lernen mit Spaß",
        "tools": "Werkzeuge"
    },
}

LANGUAGES = {
    "tr": "Türkçe",  "en": "English",   "de": "Deutsch",
    "es": "Español",  "fr": "Français",  "it": "Italiano",
    "ru": "Русский",  "ja": "日本語",     "ko": "한국어",
    "pt": "Português","ar": "العربية",   "zh": "中文",
    "hi": "हिन्दी",     "nl": "Nederlands",
}

LANG_FLAGS = {
    "tr": "🇹🇷", "en": "🇬🇧", "de": "🇩🇪", "es": "🇪🇸",
    "fr": "🇫🇷", "it": "🇮🇹", "ru": "🇷🇺", "ja": "🇯🇵",
    "ko": "🇰🇷", "auto": "🌐", "pt": "🇵🇹", "ar": "🇸🇦",
    "zh": "🇨🇳", "hi": "🇮🇳", "nl": "🇳🇱",
}

POS_TR = {
    "noun": "isim",  "verb": "fiil",  "adjective": "sıfat",
    "adverb": "zarf", "interjection": "ünlem", "pronoun": "zamir",
    "preposition": "edat", "conjunction": "bağlaç",
}

POS_ICONS = {
    "noun": "📗", "verb": "📘", "adjective": "📙",
    "adverb": "📒", "pronoun": "📓", "preposition": "📕",
}

VERSION = "4.1.0"

# ── Valid config values for validation ─────────────────────────────────────
_VALID_THEMES = set(THEMES.keys()) | {"auto"}
_VALID_LANGS  = set(LANGUAGES.keys())
_VALID_UI     = {"tr", "en", "de"}


# ── ConfigManager ──────────────────────────────────────────────────────────
class ConfigManager(QObject):
    changed = Signal()

    _DEFAULTS = {
        "target_language": "tr",
        "theme": "auto",
        "ui_language": "tr",
        "show_dashboard_on_startup": True,
        "popup_duration": 15,
        "stealth_mode": False,
        "config_version": 2,
        "onboarding_done": False,
        "daily_goal": 20,
        "gemini_api_key": "YOUR_GEMINI_API_KEY_HERE",
    }

    def __init__(self):
        super().__init__()
        self._c: dict = dict(self._DEFAULTS)
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    self._c.update(json.load(f))
            except Exception:
                pass
        self._migrate()
        self._validate()

    # ── public read ────────────────────────────────────────────────────────
    @property
    def lang(self) -> str:
        return self._c.get("target_language", "tr")

    @property
    def ui_lang(self) -> str:
        return self._c.get("ui_language", "tr")

    @property
    def theme_key(self) -> str:
        """Return the raw theme key string (e.g. 'auto', 'midnight_pro')."""
        return self._c.get("theme", "auto")

    @property
    def theme(self) -> dict:
        k = self._c.get("theme", "auto")
        if k == "auto":
            k = self._detect_system_theme()
        return THEMES.get(k, THEMES["midnight_pro"])

    @property
    def stealth_mode(self) -> bool:
        return bool(self._c.get("stealth_mode", False))

    def get(self, key, default=None):
        return self._c.get(key, default)

    # ── public write ───────────────────────────────────────────────────────
    def save(self, **kwargs):
        """Update any subset of keys and persist."""
        key_map = {
            "lang":    "target_language",
            "theme":   "theme",
            "ui":      "ui_language",
            "stealth": "stealth_mode",
        }
        for alias, val in kwargs.items():
            real = key_map.get(alias, alias)
            self._c[real] = val
        self._validate()
        self._persist()
        self.changed.emit()

    # ── private ────────────────────────────────────────────────────────────
    def _migrate(self):
        """Migrate old v1 config to v2 format."""
        ver = self._c.get("config_version", 1)
        if ver < 2:
            # v1 had stealth_mode default True, v2 makes it False
            if "stealth_mode" not in self._c:
                self._c["stealth_mode"] = False
            self._c["config_version"] = 2
            self._persist()

    def _validate(self):
        """Ensure all config values are valid."""
        if self._c.get("target_language") not in _VALID_LANGS:
            self._c["target_language"] = "tr"
        if self._c.get("theme") not in _VALID_THEMES:
            self._c["theme"] = "auto"
        if self._c.get("ui_language") not in _VALID_UI:
            self._c["ui_language"] = "tr"

    def _persist(self):
        from infra.atomic_writer import atomic_write_json
        atomic_write_json(CONFIG_FILE, self._c, indent=4)

    @staticmethod
    def _detect_system_theme() -> str:
        try:
            from PySide6.QtGui import QGuiApplication
            from PySide6.QtCore import Qt
            app = QGuiApplication.instance()
            if app:
                scheme = app.styleHints().colorScheme()
                if scheme == Qt.ColorScheme.Light:
                    return "daylight"
        except Exception:
            pass
        return "midnight_pro"
