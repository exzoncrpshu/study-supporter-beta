"""
Clipboard Analyzer — Semantic Clipboard Filtering.

Safely interacts with the Windows clipboard without losing image/binary data.
Replaces basic `pyperclip` calls in critical sections.
"""
import time
import win32clipboard
import win32con

class ClipboardAnalyzer:
    @staticmethod
    def get_text_safe() -> tuple[str, bool]:
        """
        Attempts to read text from the clipboard. 
        Returns (text, is_media) where is_media is True if an image/file was detected.
        """
        try:
            win32clipboard.OpenClipboard()
        except Exception:
            return "", False

        try:
            # Önce tehlikeli formatları kontrol et (Resim veya Dosya)
            if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_DIB) or \
               win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_HDROP) or \
               win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_BITMAP):
                return "", True  # Panoda resim veya dosya var, dokunma!

            # Metin formatı var mı?
            if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                return str(data), False
            elif win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_TEXT):
                data = win32clipboard.GetClipboardData(win32clipboard.CF_TEXT)
                return data.decode('utf-8', 'ignore'), False
                
            return "", False
        except Exception:
            return "", False
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass
