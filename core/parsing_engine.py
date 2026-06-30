"""
Parsing Engine — Intent-aware text extraction pipeline.

Pipeline:
  raw clipboard text
    → false-positive filter (expanded)
    → normalize unicode
    → strip URLs / emails / technical patterns
    → strip numbers / dates
    → tokenize
    → language heuristic filter
    → best candidate selection
"""
import re
import unicodedata


_RE_URL       = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_RE_EMAIL     = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_RE_PATH      = re.compile(r"^([a-zA-Z]:[\\\/]|/).*")
_RE_NUM_DATE  = re.compile(r"\b\d[\d.,/:%-]*\b")
_RE_WHITESPACE = re.compile(r"\s+")
_RE_PUNCT_ONLY = re.compile(r"^[\W_]+$", re.UNICODE)

_RE_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{3,8}$")
_RE_UUID      = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
_RE_IP_ADDR   = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d+)?$")
_RE_FILE_EXT  = re.compile(r"^\S+\.(exe|dll|py|js|ts|css|html|json|xml|yaml|yml|toml|ini|cfg|log|bat|sh|cmd|zip|tar|gz|rar|7z|pdf|doc|docx|xls|xlsx|png|jpg|jpeg|gif|svg|mp3|mp4|wav)$", re.IGNORECASE)
_RE_JSON_FRAG = re.compile(r"^\s*[\[{].*[\]}]\s*$", re.DOTALL)
_RE_XML_TAG   = re.compile(r"^\s*<[a-zA-Z][^>]*>.*</[a-zA-Z]", re.DOTALL)
_RE_ENV_VAR   = re.compile(r"^(%[A-Z_]+%|\$[A-Z_]+)$")


def parse(raw: str) -> str:
    """
    Return the best translatable candidate from raw clipboard text,
    or "" if nothing suitable is found.
    """
    if not raw or len(raw.strip()) > 300:
        return ""
        
    s_raw = raw.strip()
    
    # ── False-Positive Filters (expanded) ───────────────────────────
    # Full-match filters
    if _RE_URL.fullmatch(s_raw) or _RE_EMAIL.fullmatch(s_raw):
        return ""
    if _RE_PATH.match(s_raw) and ("/" in s_raw or "\\" in s_raw):
        return ""
    if _RE_EMAIL.search(s_raw):
        return ""
    if _RE_HEX_COLOR.match(s_raw):
        return ""
    if _RE_UUID.match(s_raw):
        return ""
    if _RE_IP_ADDR.match(s_raw):
        return ""
    if _RE_FILE_EXT.match(s_raw):
        return ""
    if _RE_ENV_VAR.match(s_raw):
        return ""
    if _RE_JSON_FRAG.match(s_raw) and any(c in s_raw for c in [':', '"', "'"]):
        return ""
    if _RE_XML_TAG.match(s_raw):
        return ""

    # Code signatures
    code_sigs = ["def ", "class ", "void ", "import ", "public ", "<?php", "console.log",
                 "function ", "return ", "const ", "let ", "var ", "#include", "println"]
    if sum(1 for c in ["{", "}", ";", "()", "=>"] if c in s_raw) >= 2 or any(k in s_raw for k in code_sigs):
        return ""

    text = _normalize(raw)
    text = _strip_urls(text)
    text = _strip_numbers_dates(text)
    text = _collapse_whitespace(text)

    tokens = _tokenize(text)
    tokens = _language_filter(tokens)
    return _select_candidate(tokens, text, raw.strip())


# ── Pipeline steps ────────────────────────────────────────────────────────

def _normalize(text: str) -> str:
    """NFC normalization; replace exotic whitespace with space."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    return text


def _strip_urls(text: str) -> str:
    return _RE_URL.sub(" ", text)


def _strip_numbers_dates(text: str) -> str:
    return _RE_NUM_DATE.sub(" ", text)


def _collapse_whitespace(text: str) -> str:
    return _RE_WHITESPACE.sub(" ", text).strip()


def _tokenize(text: str) -> list[str]:
    """Split on whitespace; drop pure-punctuation tokens."""
    parts = text.split()
    return [p for p in parts if not _RE_PUNCT_ONLY.match(p)]


def _language_filter(tokens: list[str]) -> list[str]:
    """
    Keep tokens that look like natural-language words.
    Drop tokens that are all-digits, all-caps acronyms > 3 chars,
    or contain no alphabetic character.
    """
    result = []
    for tok in tokens:
        # must contain at least one letter
        if not any(c.isalpha() for c in tok):
            continue
        # skip all-caps tokens longer than 3 chars (likely acronyms/codes)
        stripped = re.sub(r"[^A-Za-z]", "", tok)
        if stripped.isupper() and len(stripped) > 3:
            continue
        result.append(tok)
    return result


def _select_candidate(tokens: list[str], cleaned_text: str, original: str) -> str:
    """
    Prefer the cleaned text if it's short (≤ 6 words).
    Otherwise return the joined filtered tokens (truncated).
    """
    if not tokens:
        return ""

    joined = " ".join(tokens)

    # If original was short, trust the cleaned version
    orig_words = original.split()
    if len(orig_words) <= 6:
        return cleaned_text.strip()[:500]

    # Long text — use heavily filtered version, capped at 500 chars
    return joined[:500]
