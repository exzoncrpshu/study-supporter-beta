"""
Accessibility Service — UI Automation Fallback Chain.

Reads selected text natively without simulating Ctrl+C where possible.
"""
from infra.logger import get_logger

log = get_logger("accessibility")

class AccessibilityAdapter:
    def get_selected_text(self, x: int, y: int) -> str:
        raise NotImplementedError()

class UIAutomationAdapter(AccessibilityAdapter):
    """
    Attempts to use Windows UIAutomation (UIA) to extract text directly.
    Requires 'uiautomation' pip package.
    """
    def get_selected_text(self, x: int, y: int) -> str:
        try:
            import uiautomation as auto
            auto.SetGlobalSearchTimeout(0.2) # Asla UI'ı bloklama
            
            # Fare imlecinin altındaki componenti bul
            control = auto.ControlFromCursor()
            if not control:
                return ""

            # Sadece Text Pattern destekleyen bileşenlerde çalış (Örn: Notepad, Word, Tarayıcı URL çubuğu)
            if hasattr(control, 'GetSelection'):
                selections = control.GetSelection()
                if selections:
                    return selections[0].GetText()
                    
            # Eğer TextPattern yok ama bu bir TextControl ise değerini dön (Read-Only textler)
            if control.ControlType == auto.ControlType.TextControl:
                return control.Name
                
            return ""
        except ImportError:
            log.debug("uiautomation paketi bulunamadı, fallback'e geçiliyor.")
            return ""
        except Exception as e:
            log.debug(f"UIAutomation başarısız: {e}")
            return ""

class AccessibilityService:
    """
    Adapter Pattern kullanarak uygun metin okuma yöntemini seçer.
    """
    def __init__(self):
        self._adapters = [
            UIAutomationAdapter(),
        ]

    def extract_text(self, x: int, y: int) -> str:
        for adapter in self._adapters:
            text = adapter.get_selected_text(x, y)
            if text and text.strip():
                return text.strip()
        return ""  # Hiçbiri bulamazsa ContextEngine Ctrl+C fallback'i çalıştıracak
