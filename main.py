"""
StudySupporter — main entry point.

Architecture:
  Mouse hook (daemon thread)
    → SelectionEngine (intent score)
    → EventBus (Qt signals, main thread)
    → TranslationWorker (background thread)
    → PopupWindow (main thread)

6 themes, Inter font, live-refresh, fixed hotkeys,
      audio integration, smart popup positioning, anti-duplicate.
"""
import time
import hashlib

def _make_token(text: str) -> str:
    key = f"{text.strip().lower()}"
    return hashlib.md5(key.encode()).hexdigest()[:8]

class FloatGatekeeper:
    DEBOUNCE_MS = 350

    def __init__(self):
        self._last_token = None
        self._last_time  = 0.0

    def allow(self, text: str) -> bool:
        token = _make_token(text)
        now   = time.monotonic() * 1000

        if (token == self._last_token and now - self._last_time < self.DEBOUNCE_MS):
            log.debug(f"FloatGate: blocked duplicate [{token}]")
            return False

        self._last_token = token
        self._last_time  = now
        return True

import sys
import os
import time
import traceback
import threading

import pyperclip
from pynput import mouse

from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt, QTimer, QObject, QThread, Signal, QPoint

# ── Apply DPI before QApplication ─────────────────────────────────────────
from services.dpi_service import apply_dpi_awareness
apply_dpi_awareness()

os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "0"

from infra.event_bus  import get_bus
from infra.config     import ConfigManager, UILANG, VERSION, CRASH_LOG, LANG_FLAGS
from infra.logger     import setup_logging, shutdown as shutdown_logging, get_logger

from core.selection_engine  import SelectionEngine
from core.parsing_engine    import parse
from core.translation_engine import translate
from core.notebook          import Notebook

from services.analytics_service import AnalyticsService
from services.hotkey_service    import HotkeyService
from services.audio_service     import AudioService

from ui.base           import load_fonts
from ui.popup_window   import FloatBtn, ResultWin, StartupWin, _make_icon
from ui.toast           import show_toast
from ui.design_tokens   import generate_qss, THEMES as TOKEN_THEMES, to_legacy
from services.backup_service import create_backup, restore_backup
from infra.stability    import stability_shield, safe_call, reset_counter
from services.discord_logger import telemetry
from services.local_server import LocalAPIServer


setup_logging()
log = get_logger("main")


# ── Crash handler ──────────────────────────────────────────────────────────

def _excepthook(exc_type, exc_val, tb):
    err = "".join(traceback.format_exception(exc_type, exc_val, tb))
    log.critical(f"Unhandled exception:\n{err}")
    telemetry.log_error("Unhandled Exception (Crash)", exc_val)
    sys.__excepthook__(exc_type, exc_val, tb)

sys.excepthook = _excepthook


# ── Translation worker ──────────────────────────────────────────────────────

class TranslationWorker(QObject):
    """Runs translation off the UI thread, emits result via signal."""
    done  = Signal(str, str, int, int, dict, str, str) # added context_sentence, context_app_title
    error = Signal(str)

    def __init__(self):
        super().__init__()
        self._cfg: ConfigManager | None = None

    def set_config(self, cfg: ConfigManager):
        self._cfg = cfg

    def request(self, text: str, x: int, y: int, context_sentence: str = "", context_app_title: str = ""):
        """Called from main thread; dispatches background job."""
        threading.Thread(
            target=self._run, args=(text, x, y, context_sentence, context_app_title), daemon=True, name="TranslateThread"
        ).start()

    def _run(self, text: str, x: int, y: int, context_sentence: str, context_app_title: str):
        if not self._cfg:
            return
        st = time.perf_counter()
        try:
            result, dict_data = translate(text, self._cfg.lang)
            duration = int((time.perf_counter() - st) * 1000)
            telemetry.log_translation(text, result, self._cfg.lang, duration)
            self.done.emit(text, result, x, y, dict_data, context_sentence, context_app_title)
        except Exception as e:
            self.error.emit(str(e))
            log.warning(f"Translation failed: {e}")
            telemetry.log_error("Translation backend error", e)


# ── Main controller ────────────────────────────────────────────────────────

class App(QObject):
    _show_float  = Signal(str, int, int, str, str) # text, x, y, context_sentence, context_app_title
    _show_result = Signal(str, str, int, int, dict, str, str)
    _check_popups_close = Signal()

    def __init__(self):
        super().__init__()
        self._gatekeeper = FloatGatekeeper()
        self.cfg       = ConfigManager()
        self.notebook  = Notebook()
        self.analytics = AnalyticsService()
        self.audio     = AudioService()
        from services.ai_service import AIService
        self.ai        = AIService(self.cfg)
        from core.context_engine import ContextEngine
        self._ctx_eng  = ContextEngine()
        self._popups: list = []
        self._kb_ctrl  = None
        self._bus      = get_bus()
        self._translation_count = 0
        self._cooldown_until = 0.0  

        from core.spaced_repetition import SpacedRepetition
        self.sr_engine = SpacedRepetition()
        self.sr_engine.sync_with_notebook(self.notebook.items)

        # Reader Engine (Adım 7)
        from core.reader_engine import ReaderEngine
        from ui.reader_window import ReaderWindow
        self.reader_engine = ReaderEngine("study_supporter.db", self.sr_engine)
        self.reader_window = ReaderWindow(
            reader_engine=self.reader_engine,
            sr_engine=self.sr_engine,
            ai_service=self.ai,
            cfg=self.cfg
        )

        from core.selection_cache import SelectionCache
        from services.translation_task_manager import TranslationTaskManager
        self._sel_cache = SelectionCache(cooldown_seconds=2.0)
        self._task_mgr = TranslationTaskManager(self.cfg)
        self._task_mgr.done.connect(self._on_translation_done)
        self._task_mgr.error.connect(self._on_translation_error)

        self._worker = TranslationWorker()
        self._worker.set_config(self.cfg)
        self._worker.done.connect(self._on_translation_done)
        self._worker.error.connect(self._on_translation_error)
        
        # Local API for Browser Extension
        self._local_server = LocalAPIServer(port=8080)
        self._local_server.start()

        self._show_float.connect(self._open_float)
        self._show_result.connect(self._open_result)
        self._check_popups_close.connect(self._do_check_close)

        self.cfg.changed.connect(self._on_config_changed)

        # EventBus connections
        self._bus.open_notebook.connect(self._open_notebook)
        self._bus.open_settings.connect(self._open_settings)
        self._bus.open_heatmap.connect(self._open_heatmap)
        self._bus.open_dashboard.connect(self._open_dashboard)
        self._bus.open_onboarding.connect(self._show_onboarding)
        self._bus.open_quiz.connect(self._open_quiz)
        self._bus.open_flashcard.connect(self._open_flashcard)
        self._bus.open_match_game.connect(self._open_match_game)
        self._bus.open_reader.connect(self._open_reader)
        self._bus.open_ai_setup.connect(self._open_ai_setup)
        self._bus.open_ocr.connect(self._open_ocr_window)
        self._bus.word_saved.connect(self.sr_engine.ensure_word)
        self._bus.extension_translate.connect(self._on_extension_translate)

        # OCR Window
        self._ocr_win = None

        self._build_tray()
        self._start_mouse_listener()
        self._start_hotkeys()

        if "--silent" not in sys.argv:
            if not self.cfg.get("onboarding_done", False):
                QTimer.singleShot(600, self._show_onboarding)
            elif self.cfg.get("show_dashboard_on_startup", True):
                QTimer.singleShot(600, self._open_dashboard)

        telemetry.log_lifecycle("StudySupporter Started", f"v{VERSION} | Lang: {self.cfg.lang} | UI: {self.cfg.ui_lang}")

        self._digest_timer = QTimer(self)
        self._digest_timer.timeout.connect(self._check_daily_digest)
        self._digest_timer.start(21600000) # 6 hours

    def _do_translate(self, text: str, x: int, y: int, context: str, app_title: str):
        self._task_mgr.request(text, x, y, context, app_title)

    def _check_daily_digest(self):
        """Send daily digest to Discord if not sent today."""
        # Simple heuristic: just call it, discord_logger handles the content
        telemetry.log_daily_auto_digest(analytics_svc=self.analytics)

    # ── Tray ───────────────────────────────────────────────────────────────

    def _build_tray(self):
        self.tray = QSystemTrayIcon(_make_icon(self.cfg.theme, 32))
        self._update_tray_tooltip()
        self.tray.show()
        self._rebuild_tray_menu()
        self.tray.activated.connect(self._on_tray_activated)

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            text = pyperclip.paste()
            from services.text_validator import TextValidator
            if TextValidator.is_valid(text):
                parsed = parse(text)
                if parsed:
                    from PySide6.QtGui import QCursor
                    pos = QCursor.pos()
                    self._request_translation(parsed, pos.x(), pos.y(), "", "System Tray")

    def _update_tray_tooltip(self):
        count = len(self.notebook.items)
        lang = self.cfg.lang.upper()
        flag = LANG_FLAGS.get(self.cfg.lang, "🌍")
        self.tray.setToolTip(
            f"StudySupporter v{VERSION} — {count} words · {flag} {lang}"
        )

    def _rebuild_tray_menu(self):
        lng = UILANG[self.cfg.ui_lang]
        t = self.cfg.theme
        m = QMenu()

        # Info item (disabled)
        count = len(self.notebook.items)
        info = m.addAction(f"📚 {count} {lng['words_count']}")
        info.setEnabled(False)
        m.addSeparator()

        m.addAction("🏠 Dashboard", self._open_dashboard)
        m.addSeparator()

        m.addAction(lng["notebook"], self._open_notebook)
        m.addAction(lng["stats"],    self._open_heatmap)
        m.addSeparator()

        learn_menu = m.addMenu("🧠 Öğrenme")
        learn_menu.addAction("📝 Quiz", self._open_quiz)
        learn_menu.addAction("🃏 Flashcard", self._open_flashcard)
        learn_menu.addAction("🎮 Eşleştirme", self._open_match_game)
        m.addSeparator()

        m.addAction(lng["settings"], self._open_settings)
        m.addSeparator()
        m.addAction(lng["quit"],     self.quit_app)
        self.tray.setContextMenu(m)

    def quit_app(self):
        """Clean shutdown procedure to avoid QThread/Hook memory leaks and segfaults."""
        if hasattr(self, "_mouse_listener") and self._mouse_listener:
            self._mouse_listener.stop()
        if hasattr(self, "_hotkeys") and self._hotkeys:
            self._hotkeys.stop()
        if hasattr(self, "ai") and self.ai:
            self.ai.shutdown()
        QApplication.instance().quit()

    # ── Mouse hook ─────────────────────────────────────────────────────────

    def _start_mouse_listener(self):
        self._mouse_listener = mouse.Listener(
            on_click=self._on_click,
            on_move=self._on_move
        )
        self._mouse_listener.start()

    def _on_move(self, x: float, y: float):
        self._ctx_eng.record_move(x, y)

    def _on_click(self, x: float, y: float, btn, pressed: bool):
        if btn != mouse.Button.left:
            return
        
        if time.time() < self._cooldown_until:
            return

        if pressed:
            self._ctx_eng.record_press(x, y)
            
            self._check_popups_close.emit()

        else:
            confidence, gest_type, uia_text, app_title = self._ctx_eng.evaluate_intent(x, y)
            
            # Eğer niyet skoru çok yüksekse (>0.70)
            if confidence >= 0.70:
                threading.Thread(
                    target=self._capture_selection,
                    args=(x, y, app_title, uia_text),
                    daemon=True,
                    name="CaptureThread",
                ).start()

    def _capture_selection(self, x: float, y: float, app_title: str, uia_text: str = ""):
        try:
            from core.app_profiler import AppProfiler
            if AppProfiler.is_pdf_reader(app_title):
                time.sleep(0.10)  # PDF okuyucular yavaş seçer, 100ms bekle
            else:
                time.sleep(0.05)  # Diğer yerlerde anında tepki (50ms bekle)
                
            from core.clipboard_sync import ClipboardSync
            from core.clipboard_analyzer import ClipboardAnalyzer
            
            old_text, _ = ClipboardAnalyzer.get_text_safe()
            
            def trigger_ctrl_c():
                try:
                    if self._kb_ctrl is None:
                        from pynput import keyboard as kb_lib
                        self._kb_ctrl = kb_lib.Controller()
                        self._kb_key  = kb_lib.Key

                    self._kb_ctrl.press(self._kb_key.ctrl)
                    self._kb_ctrl.press("c")
                    self._kb_ctrl.release("c")
                    self._kb_ctrl.release(self._kb_key.ctrl)
                except Exception as e:
                    log.warning(f"Keyboard ctrl+c failed: {e}")

            if uia_text and uia_text.strip():
                new = uia_text
            else:
                def trigger_ctrl_c():
                    try:
                        if self._kb_ctrl is None:
                            from pynput import keyboard as kb_lib
                            self._kb_ctrl = kb_lib.Controller()
                            self._kb_key  = kb_lib.Key

                        self._kb_ctrl.press(self._kb_key.ctrl)
                        self._kb_ctrl.press("c")
                        self._kb_ctrl.release("c")
                        self._kb_ctrl.release(self._kb_key.ctrl)
                    except Exception as e:
                        log.warning(f"Keyboard ctrl+c failed: {e}")
                        
                captured_text = ClipboardSync.safe_capture(trigger_ctrl_c)
                _, is_media = ClipboardAnalyzer.get_text_safe()
                
                if is_media:
                    self._cooldown_until = time.time() + 60.0
                    return
                    
                new = captured_text if captured_text else old_text

                # Restore
                if old_text:
                    try:
                        time.sleep(0.1)
                        if pyperclip.paste() == new:
                            pyperclip.copy(old_text)
                    except Exception:
                        pass

            if not new or not new.strip():
                return

            from services.text_validator import TextValidator
            if not TextValidator.is_valid(new):
                return

            text = parse(new.strip())
            if not text:
                return

            if self._sel_cache.is_duplicate(text, app_title):
                return

            from infra.coord_utils import to_logical
            logical_pt = to_logical(int(x), int(y))
            lx, ly = logical_pt.x(), logical_pt.y()

            # Check not clicking inside an existing popup
            pos = QPoint(lx, ly)
            for p in self._popups:
                try:
                    if p.isVisible() and p.geometry().contains(pos):
                        return
                except RuntimeError:
                    continue

            # Trigger via FloatBtn
            if self._gatekeeper.allow(text):
                self._show_float.emit(text, lx, ly, new, app_title)
        except Exception as e:
            log.error(f"Async capture selection failed: {e}")
            from services.discord_logger import telemetry
            telemetry.log_error("Async capture selection failed", e)

    def _on_extension_translate(self, text: str, context: str, app_title: str):
        # Eklentiden gelen isteklerde fare pozisyonunu al
        from PySide6.QtGui import QCursor
        from infra.coord_utils import qt_pos
        pos = qt_pos(QCursor.pos().x(), QCursor.pos().y())
        lx, ly = pos.x(), pos.y()
        
        from services.text_validator import TextValidator
        if TextValidator.is_valid(text):
            parsed = parse(text)
            if parsed:
                # Doğrudan FloatBtn aç (Sanki o metni seçmiş gibi)
                if self._gatekeeper.allow(parsed):
                    self._show_float.emit(parsed, lx, ly, context, app_title)

    # ── UI thread handlers ─────────────────────────────────────────────────

    def _open_float(self, text: str, x: int, y: int, context_sentence: str, context_app_title: str):
        with stability_shield("float_btn"):
            # Anti-duplicate: close existing FloatBtns
            for p in list(self._popups):
                if isinstance(p, FloatBtn):
                    try:
                        p.fade_close()
                    except RuntimeError:
                        pass

            fb = FloatBtn(text, x, y, self.cfg)
            fb.translate_requested.connect(lambda t: self._request_translation(t, x, y, context_sentence, context_app_title))
            fb.closed.connect(lambda: self._remove_popup(fb))
            fb.show()
            self._popups.append(fb)
            reset_counter("float_btn")

    def _request_translation(self, text: str, x: int, y: int, context_sentence: str, context_app_title: str):
        self.analytics.record_lookup(text, self.cfg.lang)
        self._do_translate(text, x, y, context_sentence, context_app_title)

    def _on_translation_done(self, orig: str, result: str, x: int, y: int, dict_data: dict, context_sentence: str, context_app_title: str):
        self._show_result.emit(orig, result, x, y, dict_data, context_sentence, context_app_title)
        
        # Faz 7: GitHub Gist Updater Notification
        from services.updater import updater
        if updater.update_available:
            self._translation_count += 1
            if self._translation_count % 3 == 0:
                show_toast(f"Güncelleme (v{updater.latest_version}) Çıktı! Lütfen yenileyin.", self.cfg.theme, "⚠️", "error")

    def _on_translation_error(self, err: str):
        show_toast(f"Translation failed: {err[:60]}", self.cfg.theme, "⚠️", "error")

    def _open_result(self, orig: str, result: str, x: int, y: int, dict_data: dict, context_sentence: str, context_app_title: str):
        with stability_shield("result_win"):
            from PySide6.QtGui import QCursor
            pos = QCursor.pos()
            rw = ResultWin(
                orig, result, pos.x(), pos.y(), self.cfg,
                self.notebook, self.analytics, self.audio, dict_data, context_sentence, context_app_title,
                ai_service=self.ai
            )
            rw.closed.connect(lambda: self._remove_popup(rw))
            rw.show()
            self._popups.append(rw)
            reset_counter("result_win")

    def _open_ocr_window(self):
        with stability_shield("ocr_win"):
            if not self._ocr_win:
                from ui.ocr_window import OcrWindow
                self._ocr_win = OcrWindow()
                
                def _handle_ocr(t, x, y):
                    from services.text_validator import TextValidator
                    if TextValidator.is_valid(t):
                        self._open_float(t.strip(), x, y, t.strip(), "OCR Capture")
                        
                self._ocr_win.ocr_done.connect(_handle_ocr)
            
            # Reset geometry just in case screen size changed
            from PySide6.QtWidgets import QApplication
            self._ocr_win.setGeometry(QApplication.primaryScreen().geometry())
            self._ocr_win.show()

    def _show_startup(self):
        with stability_shield("startup_win"):
            sw = StartupWin(self.cfg, word_count=len(self.notebook.items))
            sw.closed.connect(lambda: self._remove_popup(sw))
            sw.show()
            self._popups.append(sw)

    def _show_onboarding(self):
        with stability_shield("onboarding_win"):
            from ui.onboarding_window import OnboardingWin
            self._ob = OnboardingWin(self.cfg)
            self._ob.onboarding_complete.connect(self._on_onboarding_done)
            self._ob.closed.connect(lambda: self._remove_popup(self._ob))
            self._ob.show()
            self._popups.append(self._ob)

    def _on_onboarding_done(self):
        """After onboarding, trigger config refresh and show dashboard."""
        self._on_config_changed()
        QTimer.singleShot(800, self._open_dashboard)

    def _activate_if_alive(self, attr_name: str) -> bool:
        """Safely check if a window exists and is alive; activate if so."""
        win = getattr(self, attr_name, None)
        if win is None:
            return False
        try:
            if win.isVisible():
                win.activateWindow()
                win.raise_()
                return True
        except RuntimeError:
            setattr(self, attr_name, None)
        return False

    def _open_dashboard(self):
        if self._activate_if_alive('dw'):
            return
        with stability_shield("dashboard_win"):
            from ui.dashboard_window import DashboardWin
            self.dw = DashboardWin(self.cfg, self.sr_engine, self.notebook)
            self.dw.show()

    def _open_match_game(self):
        if self._activate_if_alive('mg'):
            return
        with stability_shield("match_win"):
            from ui.match_game_window import MatchGameSetupWin
            self.mg = MatchGameSetupWin(self.sr_engine, self.cfg, self.audio_service)
            self.mg.show()

    def _open_notebook(self):
        if self._activate_if_alive('nw'):
            return
        with stability_shield("notebook_win"):
            from ui.notebook_window import NotebookWin
            self.nw = NotebookWin(self.notebook, self.cfg, self.audio)
            self.nw.show()

    def _open_settings(self):
        if self._activate_if_alive('sw'):
            return
        with stability_shield("settings_win"):
            from ui.settings_window import SettingsWin
            self.sw = SettingsWin(self.cfg)
            self.sw.show()

    def _open_heatmap(self):
        if self._activate_if_alive('hw'):
            return
        with stability_shield("heatmap_win"):
            from ui.heatmap_window import HeatmapWin
            self.hw = HeatmapWin(self.analytics, self.cfg)
            self.hw.show()

    def _open_quiz(self):
        if self._activate_if_alive('qw'):
            return
        with stability_shield("quiz_win"):
            self.sr_engine.sync_with_notebook(self.notebook.items)
            from ui.quiz_window import QuizWin
            self.qw = QuizWin(self.sr_engine, self.cfg, self.audio, self.ai)
            self.qw.show()

    def _open_flashcard(self):
        if self._activate_if_alive('fcw'):
            return
        with stability_shield("flashcard_win"):
            self.sr_engine.sync_with_notebook(self.notebook.items)
            from ui.flashcard_window import FlashcardWin
            self.fcw = FlashcardWin(self.sr_engine, self.cfg, self.audio)
            self.fcw.show()

    def _open_match_game(self):
        if self._activate_if_alive('mgw'):
            return
        with stability_shield("match_game_win"):
            self.sr_engine.sync_with_notebook(self.notebook.items)
            from ui.match_game_window import MatchGameSetupWin
            self.mgw = MatchGameSetupWin(self.sr_engine, self.cfg, self.audio)
            self.mgw.show()

    def _open_reader(self):
        self.reader_window.show()
        self.reader_window.activateWindow()

    def _open_ai_setup(self):
        if self._activate_if_alive('aw'):
            return
        with stability_shield("ai_setup_win"):
            from ui.ai_setup_window import AISetupWin
            self.aw = AISetupWin(self.cfg)
            self.aw.show()

    def _on_config_changed(self):
        # Live-refresh: update QSS and tray
        t = self.cfg.theme
        theme_key = self.cfg.theme_key
        if theme_key == "auto":
            theme_key = self.cfg._detect_system_theme()

        # Generate and apply new QSS
        token_theme = TOKEN_THEMES.get(theme_key, TOKEN_THEMES["midnight_pro"])
        qss = generate_qss(token_theme)
        QApplication.instance().setStyleSheet(qss)

        # Update tray
        self.tray.setIcon(_make_icon(t, 32))
        self._update_tray_tooltip()
        self._rebuild_tray_menu()

        # Refresh main persistent windows safely
        def safe_refresh(win):
            try:
                if win and win.isVisible():
                    win.refresh_theme(t)
            except RuntimeError:
                pass

        if hasattr(self, "nw"): safe_refresh(self.nw)
        if hasattr(self, "hw"): safe_refresh(self.hw)
        if hasattr(self, "sw"): safe_refresh(self.sw)

        # Handle transient popups (safely close them to ensure clean state)
        alive = []
        from ui.popup_window import FloatBtn, ResultWin
        for p in list(self._popups):
            try:
                if p.isVisible():
                    if isinstance(p, (FloatBtn, ResultWin)):
                        p.fade_close()
                    else:
                        alive.append(p)
                        if hasattr(p, 'refresh_theme'):
                            p.refresh_theme(t)
            except RuntimeError:
                continue
        self._popups = alive

    def _remove_popup(self, popup):
        try:
            if popup in self._popups:
                self._popups.remove(popup)
        except (ValueError, RuntimeError):
            pass

    def _do_check_close(self):
        from PySide6.QtGui import QCursor
        from ui.popup_window import FloatBtn, ResultWin
        try:
            pos = QCursor.pos()
            for p in list(self._popups):
                if isinstance(p, (FloatBtn, ResultWin)):
                    if p.isVisible() and not getattr(p, "_closing", False) and not getattr(p, "_pinned", False):
                        if not p.geometry().contains(pos):
                            p.fade_close()
        except Exception:
            pass

    # ── Selection and OCR Flow ───────────────────────────────────────────────────────────

    def _start_hotkeys(self):
        self._hotkeys = HotkeyService()
        self._hotkeys.start()


# ── Entry ──────────────────────────────────────────────────────────────────

def main():
    import time
    boot_start = time.time()

    # Qt6 automatically handles HighDPI scaling, no need for old attributes

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Load Inter fonts
    load_fonts()
    from PySide6.QtGui import QFont
    app.setFont(QFont("Inter", 10))

    # Build the core App (single ConfigManager)
    core = App()

    # Generate and apply theme QSS from the single config
    theme_key = core.cfg.theme_key
    if theme_key == "auto":
        theme_key = core.cfg._detect_system_theme()
    token_theme = TOKEN_THEMES.get(theme_key, TOKEN_THEMES["midnight_pro"])
    qss = generate_qss(token_theme)
    app.setStyleSheet(qss)

    app.setProperty("main", core)

    boot_ms = int((time.time() - boot_start) * 1000)
    cache_size = len(core.notebook.items)  # approximate cache proxy
    telemetry.log_startup_metrics(boot_ms, len(core.notebook.items), cache_size)

    exit_code = app.exec()
    telemetry.log_lifecycle("StudySupporter Stopped")
    telemetry.shutdown()
    shutdown_logging()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
