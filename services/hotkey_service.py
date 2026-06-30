"""
Hotkey Service — global keyboard shortcuts using `keyboard`.
"""
import keyboard
from infra.event_bus import get_bus
from infra.logger import get_logger

log = get_logger("hotkey")

class HotkeyService:
    def __init__(self):
        self._started = False

    def start(self):
        if self._started:
            return
        self._started = True
        self.register_defaults()

    def stop(self):
        if self._started:
            keyboard.unhook_all()
            self._started = False

    def register_defaults(self):
        bus = get_bus()

        def _settings():
            bus.open_settings.emit()

        def _notebook():
            bus.open_notebook.emit()

        def _quiz():
            bus.open_quiz.emit()

        def _ocr():
            bus.open_ocr.emit()

        try:
            keyboard.add_hotkey('ctrl+shift+s', _settings)
            keyboard.add_hotkey('ctrl+shift+n', _notebook)
            keyboard.add_hotkey('ctrl+shift+q', _quiz)
            keyboard.add_hotkey('ctrl+shift+c', _ocr)
            log.debug("Keyboard hotkeys registered successfully")
        except Exception as e:
            log.warning(f"Failed to register keyboard hotkeys: {e}")
