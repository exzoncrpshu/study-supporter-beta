"""
StudySupporter — automated test suite.

Run: pytest tests/ -v
"""
import sys, os, time, pytest

# Allow imports from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


# ── Parsing Engine ─────────────────────────────────────────────────────────

from core.parsing_engine import parse

class TestParsingEngine:
    def test_empty_returns_empty(self):
        assert parse("") == ""

    def test_url_stripped(self):
        result = parse("check https://example.com for details")
        assert "https" not in result

    def test_number_stripped(self):
        result = parse("2024-01-15 meeting notes")
        assert "2024" not in result

    def test_short_text_preserved(self):
        result = parse("ephemeral")
        assert "ephemeral" in result

    def test_long_text_cleaned(self):
        words = ["hello"] * 10
        result = parse(" ".join(words))
        assert len(result) > 0

    def test_all_punctuation_dropped(self):
        result = parse("... --- !!!")
        assert result == ""


# ── Selection Engine ────────────────────────────────────────────────────────

from core.selection_engine import SelectionEngine, INTENT_THRESHOLD

class TestSelectionEngine:
    def test_short_click_no_trigger(self):
        eng = SelectionEngine()
        eng.record_press(100, 100)
        time.sleep(0.01)
        score, _ = eng.score_release(101, 100)
        assert score < INTENT_THRESHOLD

    def test_real_drag_triggers(self):
        eng = SelectionEngine()
        eng.record_press(50, 200)
        time.sleep(0.12)
        score, _ = eng.score_release(250, 205)   # 200px horizontal drag
        assert score >= INTENT_THRESHOLD

    def test_vertical_drag_ignored(self):
        """A purely vertical drag should not trigger (not a text selection)."""
        eng = SelectionEngine()
        eng.record_press(100, 50)
        time.sleep(0.12)
        score, _ = eng.score_release(102, 350)   # mostly vertical
        assert score < INTENT_THRESHOLD

    def test_double_click_detected(self):
        eng = SelectionEngine()
        eng.record_press(100, 100)
        eng.score_release(101, 100)
        time.sleep(0.05)
        eng.record_press(100, 100)
        _, is_double = eng.score_release(101, 100)
        assert is_double


# ── Translation cache (SQLite) ──────────────────────────────────────────────

import tempfile, sqlite3

def test_cache_round_trip(tmp_path, monkeypatch):
    """Cache stores and retrieves translations correctly."""
    monkeypatch.setenv("APPDATA", str(tmp_path))
    # Re-import to pick up tmp APPDATA
    import importlib
    import infra.config as cfg_mod
    cfg_mod.APP_DATA_DIR = str(tmp_path)
    import core.translation_engine as te
    te._db = None  # reset singleton

    cache = te.get_cache()
    cache.put("hello", "tr", "merhaba")
    result = cache.get("hello", "tr")
    assert result == "merhaba"

def test_cache_miss_returns_none(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    import infra.config as cfg_mod
    cfg_mod.APP_DATA_DIR = str(tmp_path)
    import core.translation_engine as te
    te._db = None
    cache = te.get_cache()
    assert cache.get("nonexistent_word_xyz", "de") is None


# ── Config Manager ─────────────────────────────────────────────────────────

def test_config_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    import infra.config as cfg_mod
    cfg_mod.APP_DATA_DIR = str(tmp_path)
    cfg_mod.CONFIG_FILE  = str(tmp_path / "config.json")

    from infra.config import ConfigManager
    cfg = ConfigManager()
    assert cfg.lang == "tr"
    assert cfg.ui_lang == "tr"

def test_config_save_and_reload(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    import infra.config as cfg_mod
    cfg_mod.APP_DATA_DIR = str(tmp_path)
    cfg_mod.CONFIG_FILE  = str(tmp_path / "config.json")

    from infra.config import ConfigManager
    cfg = ConfigManager()
    cfg.save(lang="de", ui="en")

    cfg2 = ConfigManager()
    assert cfg2.lang == "de"
    assert cfg2.ui_lang == "en"


# ── Analytics ──────────────────────────────────────────────────────────────

def test_analytics_lookup_count(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    import infra.config as cfg_mod
    cfg_mod.APP_DATA_DIR = str(tmp_path)
    import services.analytics_service as asvc
    asvc.ANALYTICS_DB = str(tmp_path / "analytics.db")

    from services.analytics_service import AnalyticsService
    svc = AnalyticsService()
    assert svc.total_lookups() == 0
    svc.record_lookup("serendipity", "tr")
    svc.record_lookup("ephemeral", "tr")
    assert svc.total_lookups() == 2

def test_analytics_struggle_heatmap(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    import infra.config as cfg_mod
    cfg_mod.APP_DATA_DIR = str(tmp_path)
    import services.analytics_service as asvc
    asvc.ANALYTICS_DB = str(tmp_path / "analytics2.db")

    from services.analytics_service import AnalyticsService
    svc = AnalyticsService()
    for _ in range(5):
        time.sleep(0.01)
        svc.record_lookup("difficult", "en")
    heatmap = svc.struggle_heatmap(top_n=5)
    assert any(h["word"] == "difficult" for h in heatmap)


# ── Notebook ───────────────────────────────────────────────────────────────

def test_notebook_no_duplicate(tmp_path, monkeypatch):
    import infra.config as cfg_mod
    cfg_mod.NOTEBOOK_FILE = str(tmp_path / "notebook.json")

    from core.notebook import Notebook
    nb = Notebook()
    assert nb.add("hello", "merhaba", "tr") is True
    assert nb.add("hello", "merhaba", "tr") is False   # duplicate blocked
    assert len(nb.items) == 1
