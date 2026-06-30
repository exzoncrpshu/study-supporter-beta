"""
App Profiler — Context-Aware Application Profiles.

Uses win32gui to detect the active application and apply policies.
Prevents triggering Ctrl+C in games to avoid Anti-Cheat bans,
and lowers confidence in apps like WhatsApp where image dragging is common.
"""
import win32gui
import win32process

# Tamamen engellenen uygulamalar (Oyunlar, Anti-Cheat, Tam Ekran uygulamalar)
BLACKLIST_TITLES = [
    "VALORANT", "Counter-Strike", "League of Legends", "Dota 2",
    "Overwatch", "Apex Legends", "Call of Duty", "Fortnite",
    "Minecraft", "Roblox", "Grand Theft Auto", "Genshin Impact",
]

# Kısmi güven düşürücü uygulamalar (Görsel kaydırmanın sık olduğu yerler)
# Değerler, niyet skoru (intent_score) ile çarpılacak.
CONFIDENCE_MODIFIERS = {
    "WhatsApp": 0.3,       # WhatsApp'ta kaydırma muhtemelen fotodur
    "Telegram": 0.4,
    "Photoshop": 0.0,      # PS'de kaydırma her zaman araçtır, çeviri istenmez
    "Illustrator": 0.0,
    "Figma": 0.0,
    "AutoCAD": 0.0,
}

APP_CATEGORY = {
    "PDF_READER": {"AcrobatReader", "SumatraPDF", "FoxitReader", "PDFXEdit", "Okular", "Acrobat", "Reader"}
}

OWN_WINDOW_TITLES = {
    "StudySupporter",
    "QuizWindow",
    "FlashcardWindow",
    "MatchGameWindow",
    "ReaderWindow",
    "DashboardWindow",
    "ResultWin",
    "📖 Read & Learn"
}

class AppProfiler:
    @staticmethod
    def is_pdf_reader(app_title: str) -> bool:
        title = app_title.lower()
        for p in APP_CATEGORY["PDF_READER"]:
            if p.lower() in title:
                return True
        return False

    @staticmethod
    def get_active_app() -> str:
        """Returns the title of the active foreground window."""
        try:
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd)
            return title
        except Exception:
            return ""
            
    @staticmethod
    def is_own_window(app_title: str) -> bool:
        for own in OWN_WINDOW_TITLES:
            if own.lower() in app_title.lower():
                return True
        return False

    @staticmethod
    def is_blacklisted(app_title: str) -> bool:
        """Checks if the application is a game/anti-cheat protected."""
        title = app_title.lower()
        for b in BLACKLIST_TITLES:
            if b.lower() in title:
                return True
        return False

    @staticmethod
    def get_confidence_modifier(app_title: str) -> float:
        """Returns the score multiplier for the active app."""
        for key, mod in CONFIDENCE_MODIFIERS.items():
            if key.lower() in app_title.lower():
                return mod
        return 1.0  # Varsayılan güven %100
