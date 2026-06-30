"""
Smart Text Validator — Prevents translating useless strings (only spaces, punctuations, empty).
"""
import re

class TextValidator:
    @staticmethod
    def is_valid(text: str) -> bool:
        """
        Validates if the selected text should trigger a translation popup.
        Rules:
        1. Must not be empty after strip.
        2. Must not be too long (> 80 characters is probably a paragraph).
        3. Must contain at least one meaningful letter (a-zA-Z or Turkish chars).
        """
        if not text:
            return False

        # 1. Strip
        cleaned = text.strip()

        # 2. Length check
        if len(cleaned) == 0 or len(cleaned) > 500:
            return False

        # 3. Meaningful character check (Regex)
        # We need at least one letter to consider it a translatable word/phrase
        if not re.search(r'[a-zA-ZğüşöçİĞÜŞÖÇ]', cleaned):
            return False

        return True

    @staticmethod
    def clean(text: str) -> str:
        """Returns the stripped version of the text if valid, else empty string."""
        return text.strip() if TextValidator.is_valid(text) else ""
