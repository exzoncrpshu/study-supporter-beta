"""
Clipboard Sync — Race Condition Protection using Lock and Sequence Numbers.
"""
import time
import threading
import win32clipboard

class ClipboardSync:
    _lock = threading.Lock()
    _owned = False

    @staticmethod
    def get_sequence_number() -> int:
        try:
            return win32clipboard.GetClipboardSequenceNumber()
        except Exception:
            return 0

    @staticmethod
    def read_text() -> str:
        try:
            win32clipboard.OpenClipboard()
            data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            return data
        except Exception:
            try: win32clipboard.CloseClipboard()
            except: pass
            return None

    @staticmethod
    def safe_capture(trigger_ctrl_c_func, timeout_ms: int = 400) -> str:
        with ClipboardSync._lock:
            initial_seq = ClipboardSync.get_sequence_number()
            
            ClipboardSync._owned = True
            trigger_ctrl_c_func()
            time.sleep(0.08) # 80ms bekle
            ClipboardSync._owned = False
            
            # Sequence değişmediyse kullanıcı metin seçmemiştir
            if ClipboardSync.get_sequence_number() == initial_seq:
                return None
                
            return ClipboardSync.read_text()

    @staticmethod
    def is_our_change() -> bool:
        return ClipboardSync._owned
