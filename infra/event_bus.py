"""
Event Bus — Qt Signal-based pub/sub dispatcher.

All inter-module communication goes through here.
Added: open_notebook, open_settings, open_heatmap signals.
"""
from PySide6.QtCore import QObject, Signal


class EventBus(QObject):
    # Selection
    text_selected    = Signal(str, int, int)   # text, x, y
    # Translation
    translation_req  = Signal(str, int, int)   # text, x, y
    translation_done = Signal(str, str, int, int, dict)
    translation_fail = Signal(str)
    
    # Notebook & Standard Event Protocol (Modül 5)
    word_saved       = Signal(str, str, str)   # orig, translated, lang
    word_reviewed    = Signal(dict)            # {"word": dict, "grade": int}
    session_started  = Signal(str)             # module_name
    session_ended    = Signal(str)             # module_name
    
    extension_translate = Signal(str, str, str) # text, context, app_title
    
    # Reader Events
    reader_word_clicked = Signal(str, str)         # (word, context_sentence)
    reader_word_saved   = Signal(str, str, str)    # (word, translation, lang)
    
    # Navigation
    open_notebook    = Signal()
    open_settings    = Signal()
    open_heatmap     = Signal()
    open_dashboard   = Signal()
    open_onboarding  = Signal()
    open_reader      = Signal()
    open_ai_setup    = Signal()
    open_quiz        = Signal()
    open_flashcard   = Signal()
    open_match_game  = Signal()
    open_ocr         = Signal()
    # Settings
    config_changed   = Signal()
    # App lifecycle
    app_quit         = Signal()


# Singleton
_bus: EventBus | None = None


def get_bus() -> EventBus:
    global _bus
    if _bus is None:
        _bus = EventBus()
    return _bus
