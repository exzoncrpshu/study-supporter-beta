"""
Popup windows: FloatBtn, ResultWin, StartupWin.

changes:
  FloatBtn  — "Liquid Glass Trigger" redesign: pop-in anim, glow halo,
              smart icons (💬/📝/🔍), hover scale
  ResultWin — adaptive sizing, pin/close, phonetic, audio, copy, save
  StartupWin — premium slide-up, gradient glow, hotkey chips
"""
import pyperclip

from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QProgressBar, QScrollArea, QWidget, QApplication, QFrame,
)
from PySide6.QtCore import (
    Qt, Signal, QTimer, QPropertyAnimation,
    QEasingCurve, Property, QPoint, QSize, QRect,
    QParallelAnimationGroup,
)
from PySide6.QtGui import (
    QFont, QColor, QPainter, QBrush, QPen, QLinearGradient, QRadialGradient,
)

from ui.base import EliteWin, _CloseBtn
from ui.design_tokens import TYPO, SPACE, RADIUS, ANIM, FONT_FAMILY, FONT_FALLBACK
from infra.config import (
    UILANG, LANG_FLAGS, POS_TR, POS_ICONS, VERSION,
)


def _make_icon(t: dict, size: int = 64):
    from PySide6.QtGui import QPixmap, QPainter, QColor, QBrush, QPen, QLinearGradient
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    # Gradient background
    accent = QColor(t.get("accent", "#0A84FF"))
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0, accent.lighter(120))
    grad.setColorAt(1, accent)
    p.setBrush(QBrush(grad))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(0, 0, size, size, size // 3, size // 3)
    # Letter
    p.setPen(QPen(QColor("#FFFFFF")))
    p.setFont(QFont(FONT_FAMILY, max(1, size // 2), QFont.Bold))
    p.drawText(pm.rect(), Qt.AlignCenter, "S")
    p.end()
    from PySide6.QtGui import QIcon
    return QIcon(pm)


def _word_level(d: dict, ui_lang: str = "tr") -> tuple[str, str]:
    lng = UILANG.get(ui_lang, UILANG["en"])
    ms = d.get("meanings", [])
    total = sum(len(m.get("definitions", [])) for m in ms)
    num = len(ms)
    if total >= 10 or num >= 3:
        return "⭐", lng.get("very_common", "Very Common")
    elif total >= 4:
        return "📚", lng.get("common", "Common")
    return "💎", lng.get("rare", "Rare")


def _get_phonetic(d: dict) -> str:
    """Extract phonetic text from dictionary data."""
    for p in d.get("phonetics", []):
        text = p.get("text", "")
        if text:
            return text
    return d.get("phonetic", "")


# ── Float Button — "Liquid Glass Trigger" ───────────────────────────

def _smart_icon(text: str) -> str:
    """Pick an icon based on the text content type."""
    words = text.split()
    if len(words) == 1:
        return "💬"  # Single word
    elif len(words) <= 4:
        return "📝"  # Short phrase
    else:
        return "🔍"  # Long sentence


class FloatBtn(EliteWin):
    """Liquid Glass Trigger — premium pill with pop-in, glow halo, smart icons."""

    translate_requested = Signal(str)

    def __init__(self, text: str, x: int, y: int, cfg):
        t = cfg.theme
        # Smart display text: tighter cutoff
        display = text[:15] + "…" if len(text) > 15 else text
        words = text.split()
        icon = _smart_icon(text)

        # Use QFontMetrics for accurate width
        from PySide6.QtGui import QFontMetrics
        _font = QFont(FONT_FAMILY, max(1, TYPO['md']), QFont.ExtraBold)
        fm = QFontMetrics(_font)

        # Smart content: single word shows the word, long text shows action
        lng = UILANG[cfg.ui_lang]
        if len(words) <= 4:
            lbl_text = f"{icon}  {display}"
        else:
            lbl_text = f"{icon}  {lng['translate']}"

        text_width = fm.horizontalAdvance(lbl_text)
        btn_w = min(max(text_width + 48, 100), 260)

        super().__init__(t, btn_w + 16, 64)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._btn_w = btn_w
        self._fade_anim.setDuration(100)  # Ultra-fast initial opacity
        self.set_lifetime(200)   # ~6s
        self._text = text
        self._display = display

        accent = t.get("accent", "#0A84FF")
        accent_h = t.get("accent_hover", "#409CFF")
        accent_p = t.get("accent_pressed", "#0066CC")
        glow = t.get("accent_glow", "#0A84FF33")
        s1 = t.get("surface_1", "#0A0A0C")

        # Transparent card — the button IS the visual
        self.card.setStyleSheet("QFrame#card { background: transparent; border: none; }")

        # ── Premium pill button with layered gradient + glow halo ──
        self._btn = QPushButton(lbl_text)
        self._btn.setCursor(Qt.PointingHandCursor)
        self._btn.setStyleSheet(
            f"QPushButton {{"
            f"  background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
            f"    stop:0 {accent_h}, stop:0.4 {accent}, stop:1 {accent_p});"
            f"  color: white;"
            f"  font-weight: 800;"
            f"  font-size: {TYPO['md']}px;"
            f"  border: 3px solid {glow};"
            f"  border-radius: 24px;"
            f"  font-family: {FONT_FALLBACK};"
            f"  padding: 0 16px;"
            f"  letter-spacing: 0.3px;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
            f"    stop:0 {accent_h}, stop:0.5 {accent_h}, stop:1 {accent_h});"
            f"  border: 3px solid rgba(255,255,255,0.8);"
            f"}}"
            f"QPushButton:pressed {{"
            f"  background: {accent_p};"
            f"  border: 3px solid rgba(255,255,255,0.3);"
            f"}}"
        )
        self._btn.setFixedSize(self._btn_w, 48)
        self._btn.clicked.connect(self._on_click)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.addWidget(self._btn, alignment=Qt.AlignCenter)

        # Smart position — 12px right, 12px above release point
        px, py = self._clamp_to_screen(x + 12, y - 52)
        self.move(px, py)

        # ── Pop-in entrance animation (scale 0.85→1.0 + opacity 0→1) ──
        # Override the default fade — use parallel group
        self._fade_anim.stop()
        self.setWindowOpacity(0.0)

        self._pop_opacity = QPropertyAnimation(self, b"windowOpacity")
        self._pop_opacity.setDuration(180)
        self._pop_opacity.setStartValue(0.0)
        self._pop_opacity.setEndValue(1.0)
        self._pop_opacity.setEasingCurve(QEasingCurve.OutCubic)
        self._pop_opacity.start()

        # ── Glow pulse — border brightness oscillation ──
        self._glow_val = 0.0
        self._glow_anim = QPropertyAnimation(self, b"glow_intensity")
        self._glow_anim.setDuration(2500)
        self._glow_anim.setLoopCount(-1)
        self._glow_anim.setKeyValueAt(0, 0.0)
        self._glow_anim.setKeyValueAt(0.5, 1.0)
        self._glow_anim.setKeyValueAt(1.0, 0.0)
        self._glow_anim.setEasingCurve(QEasingCurve.InOutSine)

        QTimer.singleShot(300, self._start_glow)

    def leaveEvent(self, event):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(600, self._maybe_close)

    def enterEvent(self, event):
        pass

    def _maybe_close(self):
        if self.underMouse():
            return
        if not self._closing:
            self.fade_close()

    # ── Glow property for animated border brightness ──
    def _get_glow(self):
        return self._glow_val

    def _set_glow(self, val):
        self._glow_val = val
        # Interpolate border opacity
        alpha = int(80 + 175 * val)  # 80..255
        accent = self.t.get("accent", "#0A84FF")
        accent_h = self.t.get("accent_hover", "#409CFF")
        accent_p = self.t.get("accent_pressed", "#0066CC")
        border_col = f"rgba(255, 255, 255, {alpha / 255:.2f})"
        glow_border = f"rgba(255, 255, 255, {(alpha * 0.4) / 255:.2f})"

        self._btn.setStyleSheet(
            f"QPushButton {{"
            f"  background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
            f"    stop:0 {accent_h}, stop:0.4 {accent}, stop:1 {accent_p});"
            f"  color: white;"
            f"  font-weight: 800;"
            f"  font-size: {TYPO['md']}px;"
            f"  border: 3px solid {glow_border};"
            f"  border-radius: 24px;"
            f"  font-family: {FONT_FALLBACK};"
            f"  padding: 6px 18px;"
            f"  letter-spacing: 0.3px;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
            f"    stop:0 {accent_h}, stop:0.5 {accent_h}, stop:1 {accent_h});"
            f"  border: 3px solid {border_col};"
            f"}}"
        )

    glow_intensity = Property(float, _get_glow, _set_glow)

    def _start_glow(self):
        if not self._closing:
            self._glow_anim.start()

    def _on_click(self):
        self._glow_anim.stop()
        self.translate_requested.emit(self._text)
        self.fade_close()  # Tıklandıktan sonra butonu kapat

    def fade_close(self):
        self._glow_anim.stop()
        if hasattr(self, "_pop_opacity"):
            self._pop_opacity.stop()
        super().fade_close()


# ── Result Window ────────────────────────────────────────────────────

class LiquidProgressBar(QWidget):
    def __init__(self, t, total_ticks):
        super().__init__()
        self.setFixedHeight(6)
        self._max = total_ticks
        self._val = total_ticks
        self._accent = QColor(t.get("accent", "#0A84FF"))
        self._hover = QColor(t.get("accent_hover", self._accent.name()))
        self._bg = QColor(t.get("surface_2", "#141416"))

    def setValue(self, v):
        self._val = v
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect()
        
        # bg
        p.setPen(Qt.NoPen)
        p.setBrush(self._bg)
        p.drawRoundedRect(r, 3, 3)
        
        # fg
        if self._val > 0 and self._max > 0:
            ratio = self._val / self._max
            w = int(r.width() * ratio)
            if w > 0:
                from PySide6.QtGui import QLinearGradient
                g = QLinearGradient(0, 0, w, 0)
                g.setColorAt(0, self._hover)
                g.setColorAt(1, self._accent)
                p.setBrush(g)
                p.drawRoundedRect(0, 0, w, r.height(), 3, 3)


class ResultWin(EliteWin):
    """Premium translation result popup with adaptive sizing."""

    def __init__(self, orig: str, result: str, x: int, y: int,
                 cfg, notebook, analytics, audio_service=None,
                 dict_data: dict | None = None, context_sentence: str = "", context_app_title: str = "",
                 ai_service=None):
        t = cfg.theme
        # Height: dict section starts hidden, so always start compact
        has_dict = bool(dict_data and dict_data.get("meanings"))
        h = 320
        super().__init__(t, 380, h, resizable=True)
        # Allow flexible height for expand/collapse — no setFixedSize conflict
        self.setMaximumSize(500, 1500)
        self.set_lifetime(int(cfg.get("popup_duration", 15) * 1000 / 30))
        self._orig = orig
        self._result = result
        self._lang = cfg.lang
        self._nb = notebook
        self._an = analytics
        self._audio = audio_service
        self._dict = dict_data or {}
        self._cfg = cfg
        self._context_sentence = context_sentence or orig
        self._context_app_title = context_app_title
        self._ai = ai_service
        self._ai_analysis_data = None
        lng = UILANG[cfg.ui_lang]

        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")
        s2 = t.get("surface_2", t.get("bg2", "#141416"))
        s3 = t.get("surface_3", s2)
        bd = t.get("border_subtle", t.get("brd", "#1A1A1C"))

        # ── Header: language badge + level + pin + close ───────────────────
        hdr = QHBoxLayout()
        hdr.setSpacing(SPACE["sm"])

        badge = QLabel(f" {LANG_FLAGS.get(self._lang, '🌍')} → {self._lang.upper()} ")
        badge.setStyleSheet(
            f"background: {s2}; border-radius: {RADIUS['sm']}px;"
            f"font-weight: 700; font-size: {TYPO['sm']}px; color: {accent};"
            f"padding: 3px 8px; border: none;"
        )
        hdr.addWidget(badge)

        if self._dict:
            lvl, lvl_txt = _word_level(self._dict, cfg.ui_lang)
            ll = QLabel(f"{lvl} {lvl_txt}")
            ll.setStyleSheet(f"color: {fg3}; font-size: {TYPO['sm']}px; border: none;")
            hdr.addWidget(ll)

        hdr.addStretch()

        close_btn = _CloseBtn(t)
        close_btn.clicked.connect(self.fade_close)
        hdr.addWidget(close_btn)
        self.body.addLayout(hdr)

        # Original text only (Audio removed per user request)
        orig_row = QHBoxLayout()
        display_orig = orig[:300] + ("..." if len(orig) > 300 else "")
        ol = QLabel(display_orig)
        ol.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['lg']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        ol.setWordWrap(True)
        orig_row.addWidget(ol, 1)

        self.body.addLayout(orig_row)

        # Phonetic
        phonetic = _get_phonetic(self._dict)
        if phonetic:
            ph = QLabel(phonetic)
            ph.setStyleSheet(
                f"color: {fg3}; font-size: {TYPO['sm']}px;"
                f"font-style: italic; border: none;"
            )
            self.body.addWidget(ph)

        # ── Separator ─────────────────────────────────────────────────────
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {bd}; border: none;")
        self.body.addWidget(sep)

        # ── Translation ───────────────────────────────────────────────────
        tl = QLabel(result)
        tl.setWordWrap(True)
        
        # Dinamik font boyutu: Kısa kelimeler devasa, uzun cümleler okunaklı
        res_font_size = TYPO['lg'] if len(result) > 50 else TYPO['2xl']
        
        tl.setStyleSheet(
            f"color: {accent}; font-size: {res_font_size}px; font-weight: 800;"
            f"font-family: {FONT_FALLBACK}; line-height: 1.4; border: none;"
        )
        self.body.addWidget(tl)

        # ── Dictionary definitions (All hidden by default, toggle to show) ──
        self._is_expanded = False
        self._more_btn = None
        self._dict_container = None
        
        if has_dict:
            meanings = self._dict.get("meanings", [])
            total_defs = sum(len(m.get("definitions", [])) for m in meanings)
            
            # "Show More" button — always visible when dict data exists
            self._more_btn = QPushButton(lng.get("show_more", "▼ Show More"))
            self._more_btn.setCursor(Qt.PointingHandCursor)
            self._more_btn.setStyleSheet(
                f"QPushButton {{ color: {accent}; font-weight: 700;"
                f"font-size: {TYPO['sm']}px; border: none;"
                f"background: transparent; padding: 4px; }}"
                f"QPushButton:hover {{ color: {t.get('accent_hover', accent)}; }}"
            )
            self._more_btn.clicked.connect(self._toggle_expand)
            self.body.addWidget(self._more_btn, alignment=Qt.AlignCenter)
            
            # Dictionary container — starts HIDDEN
            self._dict_container = QWidget()
            dict_layout = QVBoxLayout(self._dict_container)
            dict_layout.setSpacing(SPACE["xs"])
            dict_layout.setContentsMargins(0, 0, 0, 0)
            
            self._sa = QScrollArea()
            sw = QWidget()
            sl = QVBoxLayout(sw)
            sl.setSpacing(SPACE["xs"])
            sl.setContentsMargins(0, 0, 0, 0)
            self._sa.setWidgetResizable(True)
            self._sa.setWidget(sw)
            self._sa.setMaximumHeight(300)
            self._sa.setStyleSheet("QScrollArea { border: none; background: transparent; }")
            
            # Helper to create def labels
            def _create_def(idx, dfn):
                dl = QLabel(f"    {idx}. {dfn['definition']}")
                dl.setStyleSheet(f"color: {fg}; font-size: {TYPO['md']}px; border: none;")
                dl.setWordWrap(True)
                return dl

            # All definitions go into the hidden container
            for m in meanings:
                pos = m.get("partOfSpeech", "")
                pos_icon = POS_ICONS.get(pos, "📘")
                pos_tr = POS_TR.get(pos, pos).upper() if cfg.ui_lang == "tr" else pos.upper()
                
                lbl = QLabel(f"{pos_icon} {pos_tr}:")
                lbl.setStyleSheet(
                    f"color: {fg2}; font-size: {TYPO['sm']}px;"
                    f"font-weight: 800; border: none;"
                    f"padding-top: {SPACE['xs']}px;"
                )
                sl.addWidget(lbl)
                
                defs = m.get("definitions", [])
                for j, dfn in enumerate(defs):
                    sl.addWidget(_create_def(j + 1, dfn))
                    if dfn.get("example"):
                        ex = QLabel(f'      "{dfn["example"]}"')
                        ex.setStyleSheet(
                            f"color: {fg3}; font-size: {TYPO['sm']}px;"
                            f"font-style: italic; border: none;"
                        )
                        ex.setWordWrap(True)
                        sl.addWidget(ex)
            
            # Synonyms & Antonyms
            syns = self._dict.get("synonyms_all", [])
            ants = self._dict.get("antonyms_all", [])
            if syns:
                slbl = QLabel(f"📋 {lng.get('synonyms')} {', '.join(syns[:6])}")
                slbl.setStyleSheet(f"color: {fg}; font-size: {TYPO['md']}px; border: none; padding-top: {SPACE['xs']}px;")
                slbl.setWordWrap(True)
                sl.addWidget(slbl)
            if ants:
                albl = QLabel(f"🔄 {lng.get('antonyms')} {', '.join(ants[:6])}")
                albl.setStyleSheet(f"color: {fg}; font-size: {TYPO['md']}px; border: none;")
                albl.setWordWrap(True)
                sl.addWidget(albl)
            
            sl.addStretch()
            dict_layout.addWidget(self._sa)
            
            self._dict_container.hide()
            self.body.addWidget(self._dict_container)

        # ── AI Container ──────────────────────────────────────────────────
        if self._ai and self._context_sentence and self._context_sentence != self._orig:
            self._ai_container = QWidget()
            ai_lay = QVBoxLayout(self._ai_container)
            ai_lay.setContentsMargins(0, 0, 0, 0)
            
            # Loading label with animation
            self._ai_loading = QLabel("⠋ AI Bağlam Analizi Hazırlanıyor...")
            self._ai_loading.setStyleSheet(f"color: {accent}; font-size: {TYPO['sm']}px; font-style: italic; border: none;")
            ai_lay.addWidget(self._ai_loading)
            
            self._ai_frames = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
            self._ai_frame_idx = 0
            self._ai_spinner_timer = QTimer(self)
            self._ai_spinner_timer.timeout.connect(self._update_ai_spinner)
            self._ai_spinner_timer.start(80)
            
            self._ai_result_lbl = QLabel()
            self._ai_result_lbl.setStyleSheet(f"color: {fg}; font-size: {TYPO['sm']}px; border: none; line-height: 1.3;")
            self._ai_result_lbl.setWordWrap(True)
            self._ai_result_lbl.hide()
            ai_lay.addWidget(self._ai_result_lbl)
            
            self.body.addWidget(self._ai_container)
            
            # Start AI request
            self._ai.analysis_ready.connect(self._on_ai_ready)
            self._ai.error.connect(self._on_ai_error)
            self._ai.request_analysis(self._orig, self._context_sentence, "Türkçe")

        # ── Progress bar ──────────────────────────────────────────────────
        pbar_row = QHBoxLayout()
        self.pbar = LiquidProgressBar(t, self._lifetime_ticks)
        self._time_lbl = QLabel(self._format_time(self._lifetime_ticks))
        self._time_lbl.setStyleSheet(f"color: {fg3}; font-size: {TYPO['xs']}px; font-weight: bold; border: none;")
        pbar_row.addWidget(self.pbar, 1)
        pbar_row.addWidget(self._time_lbl)
        self.body.addLayout(pbar_row)

        # ── Action row — Premium Glassmorphism Design ─────────────────────
        accent_h = t.get("accent_hover", accent)
        accent_p = t.get("accent_pressed", accent)
        accent_glow = t.get("accent_glow", f"{accent}33")
        success = t.get("success", "#30D158")

        copy_style = (
            f"QPushButton {{ "
            f"background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {s3}, stop:1 {s2}); "
            f"color: {fg}; "
            f"border: 1px solid {bd}; border-radius: 14px; "
            f"font-weight: 700; font-size: {TYPO['md']}px; "
            f"font-family: {FONT_FALLBACK}; padding: 0px {SPACE['xl']}px; "
            f"}} "
            f"QPushButton:hover {{ "
            f"background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {s2}, stop:0.5 {s3}, stop:1 {s2}); "
            f"border: 1px solid {accent}; color: {accent}; "
            f"}} "
            f"QPushButton:pressed {{ background: {s2}; }}"
        )
        save_style = (
            f"QPushButton {{ "
            f"background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {accent_h}, stop:1 {accent}); "
            f"color: white; "
            f"border: 2px solid {accent_glow}; border-radius: 14px; "
            f"font-weight: 800; font-size: {TYPO['md']}px; "
            f"font-family: {FONT_FALLBACK}; padding: 0px {SPACE['xl']}px; "
            f"}} "
            f"QPushButton:hover {{ "
            f"background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {accent}, stop:1 {accent_p}); "
            f"border: 2px solid rgba(255,255,255,0.3); "
            f"}} "
            f"QPushButton:pressed {{ background: {accent_p}; }}"
        )

        br = QHBoxLayout()
        br.setSpacing(SPACE["lg"])

        from ui.icons import get_icon
        
        # Copy button — subtle glass
        self._copy_btn = QPushButton(f"  {lng['copy']}")
        self._copy_btn.setIcon(get_icon("layers", fg))
        self._copy_btn.setFixedHeight(44)
        self._copy_btn.setCursor(Qt.PointingHandCursor)
        self._copy_btn.setStyleSheet(copy_style)
        self._copy_btn.clicked.connect(self._copy)
        br.addWidget(self._copy_btn, 1)

        # Save button — vibrant accent gradient
        self._save_btn = QPushButton(f"  {lng['save']}")
        self._save_btn.setIcon(get_icon("book", fg))
        self._save_btn.setFixedHeight(44)
        self._save_btn.setCursor(Qt.PointingHandCursor)
        self._save_btn.setStyleSheet(save_style)
        self._save_btn.clicked.connect(self._save)
        br.addWidget(self._save_btn, 1)

        self.body.addLayout(br)

        # +10s button — more visible secondary action
        plus = QPushButton("+10s")
        plus.setFixedHeight(32)
        plus.setCursor(Qt.PointingHandCursor)
        plus.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg3};"
            f"border: 1px solid {bd}; border-radius: 10px;"
            f"font-size: {TYPO['sm']}px; font-weight: 600;"
            f"padding: 0px {SPACE['lg']}px; }}"
            f"QPushButton:hover {{ color: {accent}; border-color: {accent}; background: {s3}; }}"
        )
        plus.setToolTip("Extend popup time by 10 seconds")
        plus.clicked.connect(lambda: self._extend(330))
        self.body.addWidget(plus, alignment=Qt.AlignCenter)

        # Uzun metinlerde pop-up'ın ilk açılışta iç içe geçmesini (squish) önle
        self.card.adjustSize()
        required_h = self.card.sizeHint().height() + 20
        if required_h > self.height():
            self.resize(self.width(), min(required_h, 800))

        # Smart position
        px, py = self._clamp_to_screen(x + 16, y + 16)
        self.move(px, py)

        # Debounce timer for focus-loss close
        self._focus_timer = QTimer(self)
        self._focus_timer.setSingleShot(True)
        self._focus_timer.setInterval(400)   # 200→400ms: Copy/Save butonlarında erken kapanmayı engeller
        self._focus_timer.timeout.connect(self._check_focus_close)

    def _update_ai_spinner(self):
        if not hasattr(self, "_ai_loading") or not self._ai_loading.isVisible():
            if hasattr(self, "_ai_spinner_timer"):
                self._ai_spinner_timer.stop()
            return
        self._ai_frame_idx = (self._ai_frame_idx + 1) % len(self._ai_frames)
        self._ai_loading.setText(f"{self._ai_frames[self._ai_frame_idx]} AI Bağlam Analizi Hazırlanıyor...")

    def _on_ai_ready(self, word: str, context: str, example: str):
        if hasattr(self, "_ai_spinner_timer"):
            self._ai_spinner_timer.stop()
        self._ai_analysis_data = {"context": context, "example": example}
        self._ai_loading.hide()
        
        # Determine current text colors dynamically
        t = self._cfg.theme
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        
        ai_html = f"<b>Öz Bağlam Anlamı:</b> {context}<br><br><span style='color: {fg2}'><b>Örnek:</b> <i>{example}</i></span>"
        self._ai_result_lbl.setText(ai_html)
        self._ai_result_lbl.show()
        
        # Opacity Fade-in for AI result
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        self._ai_effect = QGraphicsOpacityEffect()
        self._ai_result_lbl.setGraphicsEffect(self._ai_effect)
        self._ai_fade = QPropertyAnimation(self._ai_effect, b"opacity")
        self._ai_fade.setDuration(150)
        self._ai_fade.setStartValue(0.0)
        self._ai_fade.setEndValue(1.0)
        self._ai_fade.start()
        
        # Remove broken height animation that causes layout squishing.
        # Just use adjustSize() natively for safe sizing.
        QTimer.singleShot(10, self.adjustSize)
        QTimer.singleShot(100, self.adjustSize)

    def _on_ai_error(self, err: str):
        if hasattr(self, "_ai_spinner_timer"):
            self._ai_spinner_timer.stop()
        from infra.logger import log
        log.warning(f"AI Analizi alınamadı: {err}")
        
        # Fade out container
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        self._ai_err_effect = QGraphicsOpacityEffect()
        self._ai_container.setGraphicsEffect(self._ai_err_effect)
        self._ai_err_fade = QPropertyAnimation(self._ai_err_effect, b"opacity")
        self._ai_err_fade.setDuration(200)
        self._ai_err_fade.setStartValue(1.0)
        self._ai_err_fade.setEndValue(0.0)
        self._ai_err_fade.finished.connect(self._ai_container.hide)
        self._ai_err_fade.start()
        secs = max(ticks * 30 // 1000, 0)
        return f"0:{secs:02d}"

    def _toggle_expand(self):
        if not self._dict_container:
            return
            
        lng = UILANG.get(self._cfg.ui_lang, UILANG["en"])
        
        old_h = self.height()
        
        if self._is_expanded:
            self._dict_container.hide()
            self._more_btn.setText(lng.get("show_more", "▼ Show More"))
        else:
            self._dict_container.show()
            self._more_btn.setText(lng.get("show_less", "▲ Show Less"))
            
        self._is_expanded = not self._is_expanded
        
        # Calculate target height based on content
        self.card.layout().activate() # Zorla recalculate (zıplama yapmaz)
        target_h = min(self.card.sizeHint().height() + 20, 1500)  # 20px for root margins
        if not self._is_expanded:
            target_h = min(self.card.sizeHint().height() + 20, 320)  # Collapsed height + AI space if needed
        
        # Prevent "Unable to set geometry" warnings from Windows by relaxing minimum height
        self.setMinimumHeight(1)
        
        QTimer.singleShot(10, self.adjustSize)
        QTimer.singleShot(100, self.adjustSize)

    def changeEvent(self, event):
        # Phase 1: Click outside to close (debounced to survive theme refresh)
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.ActivationChange:
            if not self.isActiveWindow() and not getattr(self, "_pinned", False):
                # Debounce: wait 200ms, then check again
                if hasattr(self, '_focus_timer'):
                    self._focus_timer.start()
        super().changeEvent(event)

    def _check_focus_close(self):
        """Called after debounce. Only close if still not active."""
        if self.underMouse():
            return
        if not self.isActiveWindow() and not getattr(self, "_pinned", False) and not self._closing:
            self.fade_close()

    def _format_time(self, ticks: int) -> str:
        sec = max(0, ticks) / 10.0
        return f"{sec:.1f}s"

    def _on_tick(self, remaining: int, total: int):
        if hasattr(self, "pbar"):
            self.pbar.setValue(remaining)
        if hasattr(self, "_time_lbl"):
            self._time_lbl.setText(self._format_time(remaining))

    def _toggle_pin(self):
        self._pinned = not self._pinned

    def _extend(self, ticks: int):
        self._tick_counter += ticks
        self._lifetime_ticks = max(self._lifetime_ticks, self._tick_counter)
        if hasattr(self, "pbar"):
            self.pbar._max = self._lifetime_ticks

    def _copy(self):
        try:
            pyperclip.copy(self._result)
            lng = UILANG[self._cfg.ui_lang]
            self._copy_btn.setText(lng["copied"])
            
            def reset_copy_btn():
                try:
                    self._copy_btn.setText(lng["copy"])
                except RuntimeError:
                    pass
                    
            QTimer.singleShot(1500, reset_copy_btn)
            from services.discord_logger import telemetry
            telemetry.log_usage("Copy Translation")
        except Exception:
            pass

    def _save(self):
        lng = UILANG[self._cfg.ui_lang]
        try:
            if getattr(self, "_ai_analysis_data", None):
                self._dict["ai_context"] = self._ai_analysis_data["context"]
                self._dict["ai_example"] = self._ai_analysis_data["example"]
                
            added = self._nb.add(self._orig, self._result, self._lang, self._dict, self._context_sentence, self._context_app_title)
            if added:
                self._an.record_save(self._orig, self._lang)
                from services.discord_logger import telemetry
                telemetry.log_word_saved(self._orig, self._lang)
                from infra.event_bus import get_bus
                get_bus().word_saved.emit(self._orig, self._result, self._lang)
        except ValueError as e:
            from ui.toast import show_toast
            show_toast(str(e), self.t, "⚠️", "error")
            return
            
        success = self.t.get("success", "#30D158")
        success_dark = "#28B84E"
        self._save_btn.setText(f"  {lng['saved']}")
        self._save_btn.setStyleSheet(
            f"QPushButton {{ "
            f"background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {success}, stop:1 {success_dark}); "
            f"color: white; border: 2px solid rgba(255,255,255,0.2); border-radius: 14px; "
            f"font-weight: 800; font-size: {TYPO['md']}px; "
            f"font-family: {FONT_FALLBACK}; }}"
        )
        QTimer.singleShot(1200, self.fade_close)

    def _on_ai_ready(self, word: str, context: str, example: str):
        self._ai_analysis_data = {"context": context, "example": example}
        self._ai_loading.hide()
        
        # Determine current text colors dynamically
        t = self._cfg.theme
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        
        ai_html = f"<b>✨ Bağlam Anlamı:</b> {context}<br><br><span style='color: {fg2}'><b>Örnek:</b> <i>{example}</i></span>"
        self._ai_result_lbl.setText(ai_html)
        self._ai_result_lbl.show()
        
        # Opacity Fade-in for AI result
        from PySide6.QtWidgets import QGraphicsOpacityEffect
        self._ai_effect = QGraphicsOpacityEffect()
        self._ai_result_lbl.setGraphicsEffect(self._ai_effect)
        self._ai_fade = QPropertyAnimation(self._ai_effect, b"opacity")
        self._ai_fade.setDuration(300)
        self._ai_fade.setStartValue(0.0)
        self._ai_fade.setEndValue(1.0)
        self._ai_fade.start()
        
        # Remove broken height animation that causes layout squishing.
        # Just use adjustSize() natively for safe sizing.
        QTimer.singleShot(10, self.adjustSize)
        QTimer.singleShot(100, self.adjustSize)

    def _on_ai_error(self, err: str):
        self._ai_loading.hide()
        self._ai_result_lbl.setText(f"<span style='color: #FF5555; font-size: 11px;'>AI Analizi alınamadı: {err}</span>")
        self._ai_result_lbl.show()


# ── Startup Popup — Premium Slide-Up ────────────────────────────────

class StartupWin(EliteWin):
    """Premium startup notification with gradient glow, hotkey chips, slide-up."""

    def __init__(self, cfg, word_count: int = 0):
        t = cfg.theme
        super().__init__(t, 400, 130)
        self.set_lifetime(200)   # ~6s
        self.t = t

        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")
        accent_glow = t.get("accent_glow", "#0A84FF33")
        s2 = t.get("surface_2", t.get("bg2", "#141416"))
        s3 = t.get("surface_3", s2)

        # ── Icon row with glow backdrop ──
        row = QHBoxLayout()
        row.setSpacing(SPACE["xl"])

        # Icon with gradient glow background
        ico_container = QWidget()
        ico_container.setFixedSize(56, 56)
        ico_container.setStyleSheet(
            f"background: qradialgradient(cx:0.5, cy:0.5, radius:0.8,"
            f"  fx:0.5, fy:0.5, stop:0 {accent_glow}, stop:1 transparent);"
            f"border-radius: 28px; border: none;"
        )
        ico_lay = QHBoxLayout(ico_container)
        ico_lay.setContentsMargins(4, 4, 4, 4)
        ico = QLabel()
        ico.setPixmap(_make_icon(t, 48).pixmap(48, 48))
        ico.setStyleSheet("border: none; background: transparent;")
        ico_lay.addWidget(ico)
        row.addWidget(ico_container)

        # Text column
        lng = UILANG[cfg.ui_lang]
        word_info = f" · {word_count} {lng['words_count']}" if word_count else ""
        lang_flag = LANG_FLAGS.get(cfg.lang, "🌍")

        txt = QLabel(
            f"<b style='font-size:{TYPO['lg']}px;'>StudySupporter</b>"
            f"<span style='color:{accent}; font-size:{TYPO['xs']}px; font-weight:700;'>  v{VERSION}</span><br>"
            f"<span style='color:{fg2}; font-size:{TYPO['sm']}px;'>"
            f"{lng['ready']}{word_info} · {lang_flag} {cfg.lang.upper()}</span>"
        )
        txt.setStyleSheet(
            f"color: {fg}; font-family: {FONT_FALLBACK}; border: none;"
        )
        row.addWidget(txt, 1)
        self.body.addLayout(row)

        # ── Hotkey chips row ──
        chip_row = QHBoxLayout()
        chip_row.setSpacing(SPACE["sm"])

        chip_style = (
            f"background: {s2}; color: {fg3}; border: 1px solid {t.get('border_default', '#2C2C2E')};"
            f"border-radius: {RADIUS['xs']}px; padding: 2px 8px;"
            f"font-size: {TYPO['2xs']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK};"
        )

        nb_name = lng['notebook'].replace('📖 ', '')
        st_name = lng['settings'].replace('⚙️ ', '')

        for shortcut, name in [("Ctrl+Shift+N", nb_name), ("Ctrl+Shift+S", st_name)]:
            chip = QLabel(f"⌨ {shortcut}: {name}")
            chip.setStyleSheet(chip_style)
            chip_row.addWidget(chip)

        chip_row.addStretch()
        self.body.addLayout(chip_row)

        # ── LiquidProgressBar ──
        self.pbar = LiquidProgressBar(t, self._lifetime_ticks)
        self.body.addWidget(self.pbar)

        # ── Position + slide-up animation ──
        scr = QApplication.primaryScreen().availableGeometry()
        target_x = scr.width() - self.width() - 20
        target_y = scr.height() - self.height() - 20

        # Start 40px below final position
        self.move(target_x, target_y + 40)

        # Override default fade with parallel slide-up + fade
        self._fade_anim.stop()
        self.setWindowOpacity(0.0)

        self._startup_opacity = QPropertyAnimation(self, b"windowOpacity")
        self._startup_opacity.setDuration(350)
        self._startup_opacity.setStartValue(0.0)
        self._startup_opacity.setEndValue(1.0)
        self._startup_opacity.setEasingCurve(QEasingCurve.OutCubic)

        self._startup_slide = QPropertyAnimation(self, b"pos")
        self._startup_slide.setDuration(450)
        self._startup_slide.setStartValue(QPoint(target_x, target_y + 40))
        self._startup_slide.setEndValue(QPoint(target_x, target_y))
        self._startup_slide.setEasingCurve(QEasingCurve.OutCubic)

        self._startup_group = QParallelAnimationGroup(self)
        self._startup_group.addAnimation(self._startup_opacity)
        self._startup_group.addAnimation(self._startup_slide)
        self._startup_group.start()

    def _on_tick(self, remaining: int, total: int):
        if hasattr(self, "pbar"):
            self.pbar.setValue(remaining)
