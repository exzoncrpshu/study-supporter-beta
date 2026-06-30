"""
Quiz Window — Spaced Repetition Quiz with Redesigned 3-Screen Flow.
"""
from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QWidget, QProgressBar, QFrame, QGridLayout
)
from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, QSize, Signal, QRect
)
from PySide6.QtGui import QColor, QFont
import random

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, ANIM, FONT_FAMILY
from infra.config import UILANG
from infra.event_bus import get_bus

class QuizWin(EliteWin):
    def __init__(self, sr_engine, cfg, audio_service=None, ai_service=None):
        t = cfg.theme
        super().__init__(t, 500, 650, "📝 Günlük Quiz", pin=True, resizable=True)
        self.setMaximumSize(550, 700)
        self._sr = sr_engine
        self._cfg = cfg
        self._t = t
        self._audio = audio_service
        
        self.body = self.content

        self._due_words = []
        self._current_idx = 0
        self._correct = 0
        self._wrong = 0
        self._is_answered = False
        
        # Timer variables
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)
        self._remaining_ms = 20000 # Increased to 20 seconds

        get_bus().session_started.emit("Quiz")
        self._build_start()

    def closeEvent(self, e):
        self._timer.stop()
        get_bus().session_ended.emit("Quiz")
        super().closeEvent(e)

    def _build_start(self):
        self._clear_body()
        t = self._t
        fg = t.get("text_primary", "#F2F2F7")
        fg2 = t.get("text_secondary", "#AEAEB2")
        accent = t.get("accent", "#0A84FF")
        s2 = t.get("surface_2", "#141416")

        self._due_words = self._sr.get_due_words(20)
        
        # Ekran 1: Karşılama
        title = QLabel("Günlük Quiz")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"color: {fg}; font-size: {TYPO['2xl']}px; font-weight: 800; border: none;")
        self.body.addWidget(title)
        
        if not self._due_words:
            msg = QLabel("Bugünlük bu kadar!\nTüm kelimeler bitti.")
            msg.setAlignment(Qt.AlignCenter)
            msg.setStyleSheet(f"color: {fg2}; font-size: {TYPO['lg']}px; border: none;")
            self.body.addWidget(msg)
            self.body.addStretch()
            return

        subtitle = QLabel(f"Bugün {len(self._due_words)} kelime seni bekliyor")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(f"color: {fg2}; font-size: {TYPO['md']}px; border: none;")
        self.body.addWidget(subtitle)
        self.body.addSpacing(SPACE["lg"])

        # İstatistik Kartları
        stats_widget = QWidget()
        stats_lay = QHBoxLayout(stats_widget)
        stats_lay.setContentsMargins(0,0,0,0)
        
        # Soru sayısı kartı
        c1 = self._make_stat_card("Soru", str(len(self._due_words)), s2, accent, fg)
        # Tahmini süre kartı
        est_time = (len(self._due_words) * 20) // 60
        c2 = self._make_stat_card("Süre", f"~{est_time} dk", s2, t.get("success", "#30D158"), fg)
        
        stats_lay.addWidget(c1)
        stats_lay.addWidget(c2)
        self.body.addWidget(stats_widget)
        self.body.addStretch()

        start_btn = QPushButton("🚀 Başla")
        start_btn.setFixedHeight(56)
        start_btn.setCursor(Qt.PointingHandCursor)
        start_btn.setStyleSheet(f"QPushButton {{ background: {accent}; color: white; border-radius: {RADIUS['xl']}px; font-weight: 800; font-size: {TYPO['lg']}px; }}")
        start_btn.clicked.connect(self._start_quiz)
        self.body.addWidget(start_btn)

    def _make_stat_card(self, title, value, bg, val_color, fg):
        w = QWidget()
        w.setStyleSheet(f"background: {bg}; border-radius: {RADIUS['lg']}px;")
        l = QVBoxLayout(w)
        tl = QLabel(title)
        tl.setAlignment(Qt.AlignCenter)
        tl.setStyleSheet(f"color: {fg}; font-size: {TYPO['sm']}px; font-weight: 600; background: transparent; border: none;")
        vl = QLabel(value)
        vl.setAlignment(Qt.AlignCenter)
        vl.setStyleSheet(f"color: {val_color}; font-size: {TYPO['3xl']}px; font-weight: 900; background: transparent; border: none;")
        l.addWidget(tl)
        l.addWidget(vl)
        return w

    def _start_quiz(self):
        self._current_idx = 0
        self._correct, self._wrong = 0, 0
        self._next_question()

    def _next_question(self):
        # 1. Önce timer'ı durdur
        self._timer.stop()
        
        if self._current_idx >= len(self._due_words):
            self._build_results()
            return
            
        # 2. State sıfırla
        self._remaining_ms = 20000
        self._is_answered = False
        
        # 3. Soruyu yükle
        word_data = self._due_words[self._current_idx]
        self._build_quiz_card(word_data)
        
        # 4. Timer'ı yeniden başlat
        self._timer.start()

    def _tick(self):
        if self._is_answered:
            return # Cevaplandıysa tick'i yoksay
            
        if not hasattr(self, 'timer_bar') or self.timer_bar is None:
            self._timer.stop()
            return
            
        self._remaining_ms -= 100
        progress = self._remaining_ms / 20000.0
        
        try:
            self.timer_bar.setValue(int(progress * 100))
            if self._remaining_ms <= 3000:
                self.timer_bar.setStyleSheet(
                    f"QProgressBar {{ border: none; border-radius: 3px; background: {self._t.get('surface_2', '#141416')}; }}"
                    f"QProgressBar::chunk {{ background: {self._t.get('error', '#FF453A')}; border-radius: 3px; }}"
                )
        except RuntimeError:
            self._timer.stop()
            return
            
        if self._remaining_ms <= 0:
            self._time_up()

    def _time_up(self):
        if self._is_answered:
            return
        self._is_answered = True
        self._timer.stop()
        
        word_data = self._due_words[self._current_idx]
        correct_trans = word_data.get("translated", "")
        
        self._highlight_correct(correct_trans)
        
        get_bus().word_reviewed.emit({"word": word_data, "grade": 1})
        self._sr.update_word(word_data["word"], word_data.get("lang", "en"), 1)
        self._wrong += 1
        
        if self._audio: self._audio.play_sfx("wrong")
        QTimer.singleShot(1200, self._proceed)

    def _highlight_correct(self, correct_trans):
        success = self._t.get("success", "#30D158")
        for btn in self._opt_btns:
            if btn.text() == correct_trans:
                btn.setStyleSheet(
                    f"QPushButton {{ background: {self._t.get('success_subtle', '#30D1581F')}; color: {success};"
                    f"border: 2px solid {success}; border-radius: {RADIUS['lg']}px; font-weight: 700; font-size: {TYPO['md']}px; }}"
                )
            btn.setEnabled(False) # Seçim sonrası tüm butonları devre dışı bırak

    def _build_quiz_card(self, word_data):
        self._clear_body()
        t = self._t
        s2 = t.get("surface_2", "#141416")
        accent = t.get("accent", "#0A84FF")
        
        # Üst bar
        top_bar = QWidget()
        top_lay = QHBoxLayout(top_bar)
        top_lay.setContentsMargins(0,0,0,0)
        
        counter_lbl = QLabel(f"Soru {self._current_idx + 1}/{len(self._due_words)}")
        counter_lbl.setStyleSheet(f"color: {t.get('text_secondary', '#AEAEB2')}; font-size: {TYPO['sm']}px; border: none; font-weight: bold;")
        
        self.timer_bar = QProgressBar()
        self.timer_bar.setRange(0, 100)
        self.timer_bar.setValue(100)
        self.timer_bar.setFixedHeight(8)
        self.timer_bar.setTextVisible(False)
        self.timer_bar.setStyleSheet(
            f"QProgressBar {{ border: none; border-radius: 4px; background: {s2}; }}"
            f"QProgressBar::chunk {{ background: {accent}; border-radius: 4px; }}"
        )
        
        top_lay.addWidget(counter_lbl)
        top_lay.addWidget(self.timer_bar, 1)
        self.body.addWidget(top_bar)
        self.body.addSpacing(SPACE["xl"])

        # Soru metni
        word_lbl = QLabel(word_data["word"])
        word_lbl.setAlignment(Qt.AlignCenter)
        word_lbl.setStyleSheet(f"color: {t.get('text_primary', '#FFF')}; font-size: {TYPO['4xl']}px; font-weight: 900; border: none; background: transparent;")
        self.body.addWidget(word_lbl)
        self.body.addStretch()

        # Seçenekler
        all_words = self._sr.get_all_words()
        pool = [w.get("translated", "") for w in all_words if w.get("lang", "") == word_data.get("lang", "") and w["word"] != word_data["word"]]
        pool = list(set(pool))
        
        distractors = random.sample(pool, min(3, len(pool)))
        while len(distractors) < 3:
            distractors.append(f"Çeldirici {len(distractors)}")
            
        correct = word_data.get("translated", "")
        options = distractors + [correct]
        random.shuffle(options)
        
        opt_lay = QVBoxLayout()
        opt_lay.setSpacing(SPACE["md"])
        self._opt_btns = []
        
        for opt in options:
            btn = QPushButton(opt)
            btn.setFixedHeight(64)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(
                f"QPushButton {{ background: {s2}; color: {t.get('text_primary', '#FFF')}; border: 1px solid {t.get('border_default', '#2C2C2E')}; border-radius: {RADIUS['md']}px; font-size: {TYPO['md']}px; font-weight: 600; }}"
                f"QPushButton:hover {{ background: {t.get('surface_3', '#1C1C1E')}; border-color: {accent}; }}"
            )
            btn.clicked.connect(lambda _, b=btn, o=opt, c=correct: self._on_answer(b, o, c))
            opt_lay.addWidget(btn)
            self._opt_btns.append(btn)
            
        self.body.addLayout(opt_lay)
        if self._audio: self._audio.play(word_data["word"])

    def _on_answer(self, btn, selected_text, correct_text):
        if self._is_answered:
            return # Çift tıklamayı engelle
        self._is_answered = True
        self._timer.stop() # Cevap geldi, sayacı durdur
        
        word_data = self._due_words[self._current_idx]
        t = self._t
        success = t.get("success", "#30D158")
        error = t.get("error", "#FF453A")
        
        if selected_text == correct_text:
            btn.setStyleSheet(f"QPushButton {{ background: {t.get('success_subtle', '#30D1581F')}; color: {success}; border: 2px solid {success}; border-radius: {RADIUS['md']}px; font-weight: 700; font-size: {TYPO['md']}px; }}")
            grade = 3
            self._correct += 1
            if self._audio: self._audio.play_sfx("correct")
            self._highlight_correct(correct_text)
        else:
            btn.setStyleSheet(f"QPushButton {{ background: {t.get('error_subtle', '#FF453A1F')}; color: {error}; border: 2px solid {error}; border-radius: {RADIUS['md']}px; font-weight: 700; font-size: {TYPO['md']}px; }}")
            self._highlight_correct(correct_text)
            grade = 1
            self._wrong += 1
            if self._audio: self._audio.play_sfx("wrong")

        get_bus().word_reviewed.emit({"word": word_data, "grade": grade})
        self._sr.update_word(word_data["word"], word_data.get("lang", "en"), grade)
        
        QTimer.singleShot(1200, self._proceed)

    def _proceed(self):
        self._current_idx += 1
        self._next_question()

    def _build_results(self):
        self._timer.stop()
        self._clear_body()
        t = self._t
        fg = t.get("text_primary", "#FFF")
        
        # Performans mesajı
        total = self._correct + self._wrong
        if total == 0: total = 1
        ratio = self._correct / total
        
        if ratio == 1.0:
            msg = "Mükemmel! 🏆"
        elif ratio >= 0.7:
            msg = "Çok iyi! ⭐"
        elif ratio >= 0.4:
            msg = "Fena değil 📚"
        else:
            msg = "Tekrar dene 💪"
            
        lbl = QLabel(msg)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(f"color: {fg}; font-size: {TYPO['3xl']}px; font-weight: 900; border: none;")
        self.body.addWidget(lbl)
        
        res = QLabel(f"{self._correct}/{total} doğru")
        res.setAlignment(Qt.AlignCenter)
        res.setStyleSheet(f"color: {self._t.get('accent', '#0A84FF')}; font-size: {TYPO['xl']}px; font-weight: bold; border: none;")
        self.body.addWidget(res)
        
        self.body.addStretch()
        
        btn_lay = QHBoxLayout()
        replay_btn = QPushButton("🔄 Tekrar Oyna")
        replay_btn.setFixedHeight(50)
        replay_btn.setStyleSheet(f"QPushButton {{ background: {t.get('surface_2', '#141416')}; color: {fg}; border-radius: {RADIUS['lg']}px; font-weight: bold; font-size: {TYPO['md']}px; }}")
        replay_btn.clicked.connect(self._start_quiz)
        
        close_btn = QPushButton("Kapat")
        close_btn.setFixedHeight(50)
        close_btn.setStyleSheet(f"QPushButton {{ background: {t.get('accent', '#0A84FF')}; color: white; border-radius: {RADIUS['lg']}px; font-weight: bold; font-size: {TYPO['md']}px; }}")
        close_btn.clicked.connect(self.close)
        
        btn_lay.addWidget(replay_btn)
        btn_lay.addWidget(close_btn)
        self.body.addLayout(btn_lay)

    def _clear_body(self):
        while self.body.count():
            item = self.body.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    c = item.layout().takeAt(0)
                    if c.widget(): c.widget().deleteLater()
