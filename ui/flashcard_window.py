"""
Flashcard Window — Swipeable (Tinder-style) UI with 3D Flip & EventBus.
"""
from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QWidget, QFrame,
    QGraphicsDropShadowEffect
)
from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, Signal, QPoint, QRect, QSize,
    QThreadPool, QRunnable
)
from PySide6.QtGui import QColor
import time

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, FONT_FALLBACK
from infra.config import UILANG
from infra.event_bus import get_bus

class SRUpdater(QRunnable):
    def __init__(self, sr_engine, word, lang, grade, answer_ms):
        super().__init__()
        self.sr_engine = sr_engine
        self.word = word
        self.lang = lang
        self.grade = grade
        self.answer_ms = answer_ms

    def run(self):
        self.sr_engine.update_word(self.word, self.lang, self.grade, self.answer_ms)


class SwipeCard(QFrame):
    swiped_left = Signal()
    swiped_right = Signal()
    flipped = Signal()

    def __init__(self, t, word_data, parent=None):
        super().__init__(parent)
        self.t = t
        self.word_data = word_data
        self.is_back = False
        
        self.setFixedSize(340, 260)
        self.setCursor(Qt.PointingHandCursor)
        
        # Colors
        self.s2 = t.get("surface_2", "#141416")
        self.s3 = t.get("surface_3", "#1C1C1E")
        self.bd = t.get("border_default", "#2C2C2E")
        self.fg = t.get("text_primary", "#F2F2F7")
        self.fg2 = t.get("text_secondary", "#AEAEB2")
        self.accent = t.get("accent", "#0A84FF")
        self.accent_sub = t.get("accent_subtle", "#0A84FF1F")
        
        self._setup_ui()
        self._apply_style(0)
        
        # Shadow for depth
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(0, 8)
        self.setGraphicsEffect(shadow)

        self.drag_start_pos = None
        self.original_pos = None

    def _setup_ui(self):
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(SPACE["2xl"], SPACE["2xl"], SPACE["2xl"], SPACE["2xl"])
        self.lay.setSpacing(SPACE["md"])

        # Lang / Box info
        self.top_row = QHBoxLayout()
        self.lang_lbl = QLabel(self.word_data.get("lang", "EN").upper())
        self.lang_lbl.setStyleSheet(f"color: {self.fg2}; font-size: {TYPO['sm']}px; font-weight: bold; border: none;")
        self.top_row.addWidget(self.lang_lbl)
        self.top_row.addStretch()
        
        box = self.word_data.get("box", 1)
        self.box_lbl = QLabel(f"📦 Box {box}")
        self.box_lbl.setStyleSheet(f"color: {self.fg2}; font-size: {TYPO['xs']}px; border: none;")
        self.top_row.addWidget(self.box_lbl)
        self.lay.addLayout(self.top_row)
        
        self.lay.addStretch()

        # Word Text
        self.word_lbl = QLabel(self.word_data["word"])
        self.word_lbl.setAlignment(Qt.AlignCenter)
        self.word_lbl.setWordWrap(True)
        self.word_lbl.setStyleSheet(
            f"color: {self.fg}; font-size: {TYPO['3xl']}px; font-weight: 800;"
            f"font-family: {FONT_FALLBACK}; border: none; background: transparent;"
        )
        self.lay.addWidget(self.word_lbl)
        
        self.hint_lbl = QLabel("")
        self.hint_lbl.setAlignment(Qt.AlignCenter)
        self.hint_lbl.setWordWrap(True)
        self.hint_lbl.setStyleSheet(f"color: {self.accent}; font-size: {TYPO['md']}px; font-style: italic; border: none;")
        self.hint_lbl.hide()
        self.lay.addWidget(self.hint_lbl)
        
        self.lay.addStretch()
        
        self.flip_hint = QLabel("Çevirmek için tıkla")
        self.flip_hint.setAlignment(Qt.AlignCenter)
        self.flip_hint.setStyleSheet(f"color: {self.fg2}; font-size: {TYPO['xs']}px; border: none;")
        self.lay.addWidget(self.flip_hint)

    def _apply_style(self, drag_x: int):
        bg = self.s2
        border_color = self.bd
        
        if drag_x > 30:
            border_color = self.t.get("success", "#30D158")
        elif drag_x < -30:
            border_color = self.t.get("error", "#FF453A")
        elif self.is_back:
            bg = self.accent_sub
            border_color = self.accent
            
        self.setStyleSheet(
            f"SwipeCard {{ background: {bg}; border: 2px solid {border_color};"
            f"border-radius: {RADIUS['xl']}px; }}"
        )

    def flip(self):
        if self.is_back: return # Only flip once per card
        
        # Phase 1: Collapse width to 0
        self.anim1 = QPropertyAnimation(self, b"maximumWidth")
        self.anim1.setDuration(150)
        self.anim1.setStartValue(self.width())
        self.anim1.setEndValue(0)
        self.anim1.setEasingCurve(QEasingCurve.InQuad)
        self.anim1.finished.connect(self._swap_content)
        self.anim1.start()

    def _swap_content(self):
        self.is_back = True
        self.word_lbl.setText(self.word_data.get("translated", ""))
        self.word_lbl.setStyleSheet(
            f"color: {self.accent}; font-size: {TYPO['3xl']}px; font-weight: 800;"
            f"font-family: {FONT_FALLBACK}; border: none; background: transparent;"
        )
        ctx = self.word_data.get("context", "")
        if ctx:
            self.hint_lbl.setText(f"💡 {ctx}")
            self.hint_lbl.show()
            
        self.flip_hint.hide()
        self._apply_style(0)
        
        # Phase 2: Expand width back to normal
        self.anim2 = QPropertyAnimation(self, b"maximumWidth")
        self.anim2.setDuration(150)
        self.anim2.setStartValue(0)
        self.anim2.setEndValue(340)
        self.anim2.setEasingCurve(QEasingCurve.OutQuad)
        self.anim2.finished.connect(self.flipped.emit)
        self.anim2.start()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag_start_pos = e.globalPosition().toPoint()
            self.original_pos = self.pos()
            if hasattr(self, 'anim'):
                self.anim.stop()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        # Allow dragging only if flipped
        if not self.is_back:
            return super().mouseMoveEvent(e)
            
        if self.drag_start_pos is not None:
            delta = e.globalPosition().toPoint() - self.drag_start_pos
            new_pos = self.original_pos + delta
            self.move(new_pos.x(), self.original_pos.y() + int(delta.y() * 0.2))
            self._apply_style(delta.x())
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self.drag_start_pos is not None:
            delta = e.globalPosition().toPoint() - self.drag_start_pos
            self.drag_start_pos = None
            
            if not self.is_back:
                if abs(delta.x()) < 10 and abs(delta.y()) < 10:
                    self.flip()
                return super().mouseReleaseEvent(e)
            
            # If dragged far enough right
            if delta.x() > 100:
                self.animate_out(1)
            # If dragged far enough left
            elif delta.x() < -100:
                self.animate_out(-1)
            else:
                self.animate_back()
                
        super().mouseReleaseEvent(e)

    def animate_back(self):
        if not self.original_pos:
            return
        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setDuration(250)
        self.anim.setEndValue(self.original_pos)
        self.anim.setEasingCurve(QEasingCurve.OutBack)
        self.anim.start()
        self._apply_style(0)

    def animate_out(self, direction: int):
        end_x = self.parent().width() + 100 if direction > 0 else -self.width() - 100
        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setDuration(300)
        self.anim.setEndValue(QPoint(end_x, self.y()))
        self.anim.setEasingCurve(QEasingCurve.InQuad)
        self.anim.finished.connect(self.swiped_right.emit if direction > 0 else self.swiped_left.emit)
        self.anim.start()


class CardContainer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.card = None

    def set_card(self, card):
        if self.card:
            self.card.deleteLater()
        self.card = card
        if self.card:
            self.card.setParent(self)
            self.card.show()
            self._center_card()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._center_card()

    def _center_card(self):
        if self.card:
            cx = (self.width() - self.card.width()) // 2
            cy = (self.height() - self.card.height()) // 2
            self.card.move(cx, cy)
            self.card.original_pos = QPoint(cx, cy)


class FlashcardWin(EliteWin):
    """Swipeable Tinder-style flashcards with 3D Flip."""

    def __init__(self, sr_engine, cfg, audio_service=None):
        t = cfg.theme
        self._fs = {"title": "🃏 Flashcard"}
        super().__init__(t, 460, 600, self._fs["title"], pin=True, resizable=True)
        self.setMaximumSize(500, 700)
        self._sr = sr_engine
        self._cfg = cfg
        self._t = t
        self._audio = audio_service
        
        self.body = self.content

        self._words = []
        self._current_idx = 0

        self._load_words()
        self._build_ui()
        
        get_bus().session_started.emit("Flashcard")

    def closeEvent(self, e):
        get_bus().session_ended.emit("Flashcard")
        super().closeEvent(e)

    def _load_words(self):
        all_words = self._sr.get_all_words()
        all_words.sort(key=lambda x: (-x.get("difficulty", 5.0), x.get("stability", 0.0)))
        self._words = all_words
        self._current_idx = 0

    def _build_ui(self):
        self._clear_body()
        
        if not self._words:
            msg = QLabel("Henüz kelime yok\nÖnce birkaç kelime çevir ve kaydet!")
            msg.setAlignment(Qt.AlignCenter)
            msg.setStyleSheet(f"color: {self._t.get('text_secondary', '#AEAEB2')}; font-size: 16px; border: none;")
            self.body.addWidget(msg)
            self.body.addStretch()
            return
            
        # Stats row
        stats_row = QHBoxLayout()
        stats_row.setContentsMargins(SPACE["md"], 0, SPACE["md"], 0)
        
        self.counter_lbl = QLabel("")
        self.counter_lbl.setStyleSheet(f"color: {self._t.get('text_secondary', '#AEAEB2')}; font-size: 14px; border: none;")
        stats_row.addWidget(self.counter_lbl)
        stats_row.addStretch()
        
        # Controls
        tts_btn = QPushButton("🔊")
        tts_btn.setToolTip("Sesi Çal")
        tts_btn.setFixedSize(36, 36)
        tts_btn.setCursor(Qt.PointingHandCursor)
        tts_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {self._t.get('accent', '#0A84FF')};"
            f"border: 1px solid {self._t.get('border_default', '#2C2C2E')}; border-radius: 18px; font-size: 16px; }}"
            f"QPushButton:hover {{ background: {self._t.get('surface_3', '#1C1C1E')}; }}"
        )
        tts_btn.clicked.connect(self._play_current)
        stats_row.addWidget(tts_btn)
        
        shuffle_btn = QPushButton("🔀")
        shuffle_btn.setToolTip("Kartları Karıştır")
        shuffle_btn.setFixedSize(36, 36)
        shuffle_btn.setCursor(Qt.PointingHandCursor)
        shuffle_btn.setStyleSheet(tts_btn.styleSheet())
        shuffle_btn.clicked.connect(self._shuffle)
        stats_row.addWidget(shuffle_btn)
        
        self.body.addLayout(stats_row)

        # Card Container
        self.container = CardContainer()
        self.body.addWidget(self.container, 1)

        # Bottom buttons for alternative grading
        self.btn_row = QHBoxLayout()
        self.btn_row.setContentsMargins(SPACE["xl"], 0, SPACE["xl"], SPACE["lg"])
        self.btn_row.setSpacing(SPACE["2xl"])
        
        self.btn_left = QPushButton("Tekrar (Sola)")
        self.btn_left.setFixedHeight(48)
        self.btn_left.setCursor(Qt.PointingHandCursor)
        self.btn_left.setStyleSheet(
            f"QPushButton {{ background: {self._t.get('surface_2', '#141416')};"
            f"color: {self._t.get('error', '#FF453A')}; border: 1px solid {self._t.get('error', '#FF453A')};"
            f"border-radius: {RADIUS['xl']}px; font-weight: 700; font-size: 14px; }}"
            f"QPushButton:hover {{ background: {self._t.get('error_subtle', '#FF453A1F')}; }}"
            f"QPushButton:disabled {{ color: {self._t.get('text_secondary', '#AEAEB2')}; border-color: {self._t.get('border_default', '#2C2C2E')}; }}"
        )
        self.btn_left.clicked.connect(lambda: self.container.card.animate_out(-1) if self.container.card else None)
        
        self.btn_right = QPushButton("Biliyorum (Sağa)")
        self.btn_right.setFixedHeight(48)
        self.btn_right.setCursor(Qt.PointingHandCursor)
        self.btn_right.setStyleSheet(
            f"QPushButton {{ background: {self._t.get('surface_2', '#141416')};"
            f"color: {self._t.get('success', '#30D158')}; border: 1px solid {self._t.get('success', '#30D158')};"
            f"border-radius: {RADIUS['xl']}px; font-weight: 700; font-size: 14px; }}"
            f"QPushButton:hover {{ background: {self._t.get('success_subtle', '#30D1581F')}; }}"
            f"QPushButton:disabled {{ color: {self._t.get('text_secondary', '#AEAEB2')}; border-color: {self._t.get('border_default', '#2C2C2E')}; }}"
        )
        self.btn_right.clicked.connect(lambda: self.container.card.animate_out(1) if self.container.card else None)

        self.btn_row.addWidget(self.btn_left, 1)
        self.btn_row.addWidget(self.btn_right, 1)
        
        self.body.addLayout(self.btn_row)
        
        self._show_current()

    def _show_current(self):
        if self._current_idx >= len(self._words):
            self.container.set_card(None)
            self.counter_lbl.setText("Tüm kartlar bitti! 🎉")
            self.btn_left.hide()
            self.btn_right.hide()
            return
            
        self.btn_left.setEnabled(False)
        self.btn_left.setGraphicsEffect(None)
        self.btn_left.show()
        
        self.btn_right.setEnabled(False)
        self.btn_right.setGraphicsEffect(None)
        self.btn_right.show()
            
        self.counter_lbl.setText(f"{self._current_idx + 1} / {len(self._words)}")
        
        word_data = self._words[self._current_idx]
        card = SwipeCard(self._t, word_data)
        card.swiped_left.connect(lambda: self._handle_swipe(1)) # Again
        card.swiped_right.connect(lambda: self._handle_swipe(4)) # Good
        card.flipped.connect(self._on_card_flipped)
        
        self.container.set_card(card)
        self._start_time = time.monotonic()
        
        self._play_current()

    def _on_card_flipped(self):
        self.btn_left.setEnabled(True)
        self.btn_right.setEnabled(True)

    def _handle_swipe(self, grade):
        answer_ms = int((time.monotonic() - getattr(self, '_start_time', time.monotonic())) * 1000)
        
        speed_modifier = 0.0
        if answer_ms < 2000: speed_modifier = 0.3
        elif answer_ms < 5000: speed_modifier = 0.0
        elif answer_ms < 8000: speed_modifier = -0.2
        else: speed_modifier = -0.5
        
        adjusted_grade = max(1, min(4, round(grade + speed_modifier)))
        
        word_data = self._words[self._current_idx]
        lang = word_data.get("lang", "en")
        word = word_data["word"]
        
        updater = SRUpdater(self._sr, word, lang, adjusted_grade, answer_ms)
        QThreadPool.globalInstance().start(updater)
        
        get_bus().word_reviewed.emit({"word": word_data, "grade": adjusted_grade})
        
        if self._audio:
            if adjusted_grade >= 3:
                self._audio.play_sfx("correct")
            elif adjusted_grade <= 2:
                self._audio.play_sfx("wrong")
                
        self._current_idx += 1
        QTimer.singleShot(150, self._show_current)

    def _play_current(self):
        if self._audio and self._current_idx < len(self._words):
            self._audio.play(self._words[self._current_idx]["word"])

    def _shuffle(self):
        import random
        random.shuffle(self._words)
        self._current_idx = 0
        self._show_current()

    def keyPressEvent(self, e):
        if not self._words or self._current_idx >= len(self._words) or not self.container.card:
            super().keyPressEvent(e)
            return

        from PySide6.QtCore import Qt
        if e.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.container.card.flip()
        elif e.key() == Qt.Key_Left and self.container.card.is_back:
            self.container.card.animate_out(-1)
        elif e.key() == Qt.Key_Right and self.container.card.is_back:
            self.container.card.animate_out(1)
        else:
            super().keyPressEvent(e)

    def _clear_body(self):
        while self.body.count():
            item = self.body.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _clear_layout(self, layout):
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
            elif child.layout():
                self._clear_layout(child.layout())
