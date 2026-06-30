"""
Match Game Window — Card matching minigame with separated Setup Window and Geometry Shake.
"""
from PySide6.QtWidgets import (
    QWidget, QGridLayout, QPushButton, QVBoxLayout,
    QLabel, QGraphicsOpacityEffect, QApplication, QHBoxLayout,
    QSpacerItem, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, Signal, QRect
import random

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS
from infra.config import UILANG
from infra.event_bus import get_bus

class _Card(QPushButton):
    def __init__(self, text: str, pair_id: int, is_translation: bool, word_data: dict, t: dict):
        super().__init__(text)
        self.pair_id = pair_id
        self.is_translation = is_translation
        self.word_data = word_data
        self.lang = word_data.get("lang", "en")
        self.matched = False
        self._t = t
        
        self.setFixedHeight(100)
        self.setCursor(Qt.PointingHandCursor)
        self.reset_style()

    def reset_style(self):
        s2 = self._t.get("surface_2", "#141416")
        bd = self._t.get("border_default", "#2C2C2E")
        fg = self._t.get("text_primary", "#F2F2F7")
        self.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 2px solid {bd}; border-radius: {RADIUS['md']}px;"
            f"font-size: {TYPO['md']}px; font-weight: 600; }}"
        )

    def set_selected(self):
        s2 = self._t.get("surface_2", "#141416")
        fg = self._t.get("text_primary", "#F2F2F7")
        accent = self._t.get("accent", "#0A84FF")
        self.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 2px solid {accent}; border-radius: {RADIUS['md']}px;"
            f"font-size: {TYPO['md']}px; font-weight: 600; }}"
        )

    def animate_match(self):
        self.matched = True
        success = self._t.get("success", "#30D158")
        s2 = self._t.get("surface_2", "#141416")
        fg = self._t.get("text_primary", "#F2F2F7")
        self.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 2px solid {success}; border-radius: {RADIUS['md']}px;"
            f"font-size: {TYPO['md']}px; font-weight: 600; }}"
        )
        self.eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.eff)
        self.anim = QPropertyAnimation(self.eff, b"opacity")
        self.anim.setDuration(500)
        self.anim.setEndValue(0.0)
        self.anim.finished.connect(self.hide)
        self.anim.start()

    def animate_mismatch(self):
        error = self._t.get("error", "#FF453A")
        s2 = self._t.get("surface_2", "#141416")
        fg = self._t.get("text_primary", "#F2F2F7")
        self.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 2px solid {error}; border-radius: {RADIUS['md']}px;"
            f"font-size: {TYPO['md']}px; font-weight: 600; }}"
        )
        
        # Issue 7: Geometry based shake animation
        original = self.geometry()
        x, y = original.x(), original.y()
        w, h = original.width(), original.height()

        self.anim = QPropertyAnimation(self, b"geometry")
        self.anim.setDuration(300)
        r = lambda dx: QRect(x+dx, y, w, h)

        self.anim.setKeyValueAt(0,   original)
        self.anim.setKeyValueAt(0.2, r(8))
        self.anim.setKeyValueAt(0.4, r(-8))
        self.anim.setKeyValueAt(0.6, r(5))
        self.anim.setKeyValueAt(0.8, r(-5))
        self.anim.setKeyValueAt(1.0, original)
        self.anim.finished.connect(self.reset_style)
        self.anim.start()


class MatchGameSetupWin(EliteWin):
    """Issue 6: Separate small dialog for difficulty selection."""
    
    def __init__(self, sr_engine, cfg, audio_service=None):
        t = cfg.theme
        super().__init__(t, 380, 280, "Zorluk Seç", pin=False, resizable=False)
        self.sr_engine = sr_engine
        self.cfg = cfg
        self.audio = audio_service
        self._t = t
        self.body = self.content
        
        # Center on screen
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - 380) // 2
        y = (screen.height() - 280) // 2
        self.move(x, y)
        
        self._build_ui()

    def _build_ui(self):
        title = QLabel("Zorluk Seç")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"color: {self._t.get('text_primary', '#FFF')}; font-size: {TYPO['xl']}px; font-weight: bold; border: none;")
        self.body.addWidget(title)
        self.body.addSpacing(SPACE["md"])
        
        s2 = self._t.get("surface_2", "#141416")
        fg = self._t.get("text_primary", "#F2F2F7")
        
        difficulties = [
            ("🟢 Kolay", "4 çift", 4),
            ("🟡 Orta", "6 çift", 6),
            ("🔴 Zor", "8 çift", 8)
        ]
        
        for name, desc, pairs in difficulties:
            btn = QPushButton()
            btn.setFixedHeight(50)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(f"QPushButton {{ background: {s2}; color: {fg}; border-radius: {RADIUS['md']}px; font-size: {TYPO['md']}px; text-align: left; padding: 0 16px; }}"
                              f"QPushButton:hover {{ background: {self._t.get('surface_3', '#1C1C1E')}; }}")
            
            lay = QHBoxLayout(btn)
            lay.setContentsMargins(16, 0, 16, 0)
            lay.addWidget(QLabel(name))
            lay.addStretch()
            d_lbl = QLabel(desc)
            d_lbl.setStyleSheet(f"color: {self._t.get('text_secondary', '#AEAEB2')};")
            lay.addWidget(d_lbl)
            
            btn.clicked.connect(lambda _, p=pairs: self._start_game(p))
            self.body.addWidget(btn)
            
        self.body.addStretch()

    def _start_game(self, pairs):
        # Open the actual game window
        self.game_win = MatchGameWin(self.sr_engine, self.cfg, self.audio, pairs)
        self.game_win.show()
        # Ensure main.py keeps a reference if needed, but since MatchGameSetupWin is held by main.py, 
        # holding it here is also fine.
        self.hide()


class MatchGameWin(EliteWin):
    def __init__(self, sr_engine, cfg, audio_service, pairs_count):
        t = cfg.theme
        lng = UILANG.get(cfg.ui_lang, UILANG["en"])
        super().__init__(t, 700, 600, lng.get("match_title", "Eşleştirme"), pin=False)
        self.sr_engine = sr_engine
        self.cfg = cfg
        self.audio = audio_service
        self.pairs_count = pairs_count
        self._t = t
        self.body = self.content
        
        self.selected_card = None
        self.matches_made = 0
        self.cards = []
        
        get_bus().session_started.emit("MatchGame")
        
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
        
        self._build_ui()

    def closeEvent(self, e):
        get_bus().session_ended.emit("MatchGame")
        super().closeEvent(e)

    def _build_ui(self):
        self._clear_body()
        due = self.sr_engine.get_due_words(limit=50)
        if len(due) < self.pairs_count:
            self._show_empty_state()
            return

        self.matches_made = 0
        self.selected_card = None
        self.chosen = random.sample(due, self.pairs_count)
        
        card_data = []
        for i, item in enumerate(self.chosen):
            card_data.append((item['word'], i, False, item))
            card_data.append((item['translated'], i, True, item))
            
        random.shuffle(card_data)
        
        self.grid = QGridLayout()
        self.grid.setSpacing(SPACE["md"])
        
        cols = 3 if self.pairs_count <= 4 else 4
        self.cards = []
        
        for i, (text, pair_id, is_trans, word_data) in enumerate(card_data):
            c = _Card(text, pair_id, is_trans, word_data, self._t)
            c.clicked.connect(lambda checked=False, card=c: self._on_card_clicked(card))
            self.grid.addWidget(c, i // cols, i % cols)
            self.cards.append(c)
            
        grid_widget = QWidget()
        grid_widget.setLayout(self.grid)
        self.body.addWidget(grid_widget)

    def _on_card_clicked(self, card: _Card):
        if card.matched: return
            
        if self.selected_card is None:
            self.selected_card = card
            card.set_selected()
        elif self.selected_card == card:
            self.selected_card.reset_style()
            self.selected_card = None
        else:
            if self.selected_card.pair_id == card.pair_id and self.selected_card.is_translation != card.is_translation:
                self.selected_card.animate_match()
                card.animate_match()
                self.matches_made += 1
                
                if self.audio and not card.is_translation:
                    self.audio.play(card.text(), lang=card.lang)
                    
                get_bus().word_reviewed.emit({"word": card.word_data, "grade": 3})
                self.sr_engine.update_word(card.word_data['word'], card.lang, 3)
                
                self.selected_card = None
                if self.matches_made == self.pairs_count:
                    QTimer.singleShot(600, self._show_victory)
            else:
                self.selected_card.animate_mismatch()
                card.animate_mismatch()
                
                get_bus().word_reviewed.emit({"word": self.selected_card.word_data, "grade": 1})
                self.sr_engine.update_word(self.selected_card.word_data['word'], self.selected_card.lang, 1)
                
                self.selected_card = None

    def _show_empty_state(self):
        empty = QLabel("Yeterli Kelime Yok. En az oyun zorluğu kadar kelimeniz olmalı.")
        empty.setAlignment(Qt.AlignCenter)
        empty.setStyleSheet(f"color: {self._t.get('text_primary', '#FFF')}; border: none;")
        self.body.addWidget(empty)

    def _show_victory(self):
        self._clear_body()
        vic = QLabel("🏆 Mükemmel!")
        vic.setAlignment(Qt.AlignCenter)
        vic.setStyleSheet(f"color: {self._t.get('text_primary', '#FFF')}; font-size: 32px; border: none;")
        self.body.addWidget(vic)
        btn = QPushButton("Kapat")
        btn.setStyleSheet(f"background: {self._t.get('accent', '#0A84FF')}; color: #FFF; border-radius: 8px; padding: 10px;")
        btn.clicked.connect(self.close)
        self.body.addWidget(btn)

    def _clear_body(self):
        while self.body.count():
            item = self.body.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    c = item.layout().takeAt(0)
                    if c.widget(): c.widget().deleteLater()
