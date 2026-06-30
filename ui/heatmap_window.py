"""
Heatmap / Analytics Window — Modern Grid Dashboard.

Features:
  - Left column: Struggle words heatmap
  - Right column: Circular streak & stats widgets
"""
from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QWidget, QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QRect, QTimer, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import QPainter, QColor, QBrush, QPen, QFont, QLinearGradient

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, ANIM, FONT_FAMILY, FONT_FALLBACK


class HeatmapBar(QWidget):
    """Animated gradient bar for difficulty score."""
    def __init__(self, word, count, score, max_score, t, parent=None):
        super().__init__(parent)
        self._word = word
        self._count = count
        self._target_ratio = min(score / max(max_score, 1e-6), 1.0)
        self._current_ratio = 0.0
        self._t = t
        self.setFixedHeight(40)
        
        self._anim = QPropertyAnimation(self, b"ratio")
        self._anim.setDuration(600)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(self._target_ratio)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def start_animation(self, delay_ms: int = 0):
        QTimer.singleShot(delay_ms, self._anim.start)

    def _get_ratio(self): return self._current_ratio
    def _set_ratio(self, val):
        self._current_ratio = val
        self.update()
    ratio = Property(float, _get_ratio, _set_ratio)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        s2 = self._t.get("surface_3", self._t.get("bg2", "#1C1C1E"))
        # Background bar
        p.setBrush(QColor(s2))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 26, w, 8, 4, 4)

        bar_w = max(int(w * self._current_ratio), 8)
        accent = QColor(self._t.get("accent", "#0A84FF"))
        error = QColor(self._t.get("error", "#FF453A"))
        
        grad = QLinearGradient(0, 0, bar_w, 0)
        grad.setColorAt(0, accent)
        grad.setColorAt(1, error if self._current_ratio > 0.6 else accent.lighter(130))
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(0, 26, bar_w, 8, 4, 4)

        # Text labels
        fg = self._t.get("text_primary", "#F2F2F7")
        p.setPen(QColor(fg))
        p.setFont(QFont(FONT_FAMILY, TYPO["sm"], QFont.DemiBold))
        p.drawText(QRect(0, 0, w - 40, 24), Qt.AlignBottom | Qt.AlignLeft, self._word)

        fg2 = self._t.get("text_tertiary", "#636366")
        p.setPen(QColor(fg2))
        p.setFont(QFont(FONT_FAMILY, TYPO["xs"]))
        p.drawText(QRect(w - 40, 0, 40, 24), Qt.AlignBottom | Qt.AlignRight, f"×{self._count}")
        p.end()


class CircularProgress(QWidget):
    """Apple Watch style circular progress widget."""
    def __init__(self, value, max_val, t, color_key="accent", icon="🔥", label="Streak", size=120):
        super().__init__()
        self.setFixedSize(size, size)
        self._t = t
        self._target_val = value
        self._max = max(max_val, 1)
        self._current_val = 0.0
        self._color_key = color_key
        self._icon = icon
        self._label = label
        
        self._anim = QPropertyAnimation(self, b"progress")
        self._anim.setDuration(1000)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(min(value / self._max, 1.0))
        self._anim.setEasingCurve(QEasingCurve.OutBack)

    def start_animation(self, delay=0):
        QTimer.singleShot(delay, self._anim.start)

    def _get_progress(self): return self._current_val
    def _set_progress(self, val):
        self._current_val = val
        self.update()
    progress = Property(float, _get_progress, _set_progress)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        
        s3 = self._t.get("surface_3", "#1C1C1E")
        color = QColor(self._t.get(self._color_key, "#0A84FF"))
        
        pen_bg = QPen(QColor(s3))
        pen_bg.setWidth(12)
        pen_bg.setCapStyle(Qt.RoundCap)
        
        p.setPen(pen_bg)
        rect = QRect(12, 12, w - 24, h - 24)
        p.drawArc(rect, 0, 360 * 16)
        
        pen_fg = QPen(color)
        pen_fg.setWidth(12)
        pen_fg.setCapStyle(Qt.RoundCap)
        p.setPen(pen_fg)
        
        span_angle = int(self._current_val * 360 * 16)
        p.drawArc(rect, 90 * 16, -span_angle)
        
        # Center text
        fg = self._t.get("text_primary", "#F2F2F7")
        fg2 = self._t.get("text_secondary", "#AEAEB2")
        
        val_str = str(self._target_val)
        val_font_size = TYPO["xl"] if len(val_str) > 3 else TYPO["2xl"]
        p.setPen(QColor(fg))
        p.setFont(QFont(FONT_FAMILY, val_font_size, QFont.Bold))
        # Draw number perfectly centered
        p.drawText(QRect(0, 0, w, h), Qt.AlignCenter, val_str)
        
        p.end()


class HeatmapWin(EliteWin):
    """Modern grid-based stats dashboard."""
    def __init__(self, analytics, cfg):
        t = cfg.theme
        lng = cfg.get("ui_lang", "en")
        title = "İstatistikler" if lng == "tr" else "Statistics"
        super().__init__(t, 640, 520, f"{title}", pin=True)
        self.setMaximumSize(700, 600)
        self._analytics = analytics
        self._t = t
        self._lng = lng
        
        # Redirect body to content so header isn't wiped
        self.body = self.content

        from services.discord_logger import telemetry
        telemetry.log_feature_open("Stats Dashboard")
        
        self._build_ui()

    def _build_ui(self):
        t = self._t
        fg = t.get("text_primary", "#F2F2F7")
        fg2 = t.get("text_secondary", "#AEAEB2")
        s2 = t.get("surface_2", "#141416")
        bd = t.get("border_default", "#2C2C2E")

        layout = QHBoxLayout()
        layout.setSpacing(SPACE["2xl"])
        
        # ── LEFT: Struggle Heatmap ──
        left_panel = QVBoxLayout()
        left_panel.setSpacing(SPACE["md"])
        
        title_lbl = QLabel("En Çok Zorlanılanlar" if self._lng == "tr" else "Struggle Words")
        title_lbl.setStyleSheet(f"color: {fg}; font-size: {TYPO['md']}px; font-weight: 800; border: none;")
        left_panel.addWidget(title_lbl)
        
        data = self._analytics.struggle_heatmap(top_n=8)
        if not data:
            empty = QLabel("Henüz yeterli veri yok." if self._lng == "tr" else "Not enough data yet.")
            empty.setStyleSheet(f"color: {fg2}; font-style: italic; border: none;")
            left_panel.addWidget(empty)
            left_panel.addStretch()
        else:
            sa = QScrollArea()
            sw = QWidget()
            sl = QVBoxLayout(sw)
            sl.setSpacing(SPACE["sm"])
            sa.setWidgetResizable(True)
            sa.setWidget(sw)
            sa.setStyleSheet("QScrollArea { border: none; background: transparent; }")
            
            max_score = max(d["difficulty"] for d in data)
            for rank, entry in enumerate(data, 1):
                row = QHBoxLayout()
                rank_lbl = QLabel(f"{rank}.")
                rank_lbl.setFixedWidth(20)
                rank_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['xs']}px; border: none;")
                
                bar = HeatmapBar(entry["word"], entry["count"], entry["difficulty"], max_score, t)
                bar.start_animation(delay_ms=rank * 50)
                
                row.addWidget(rank_lbl)
                row.addWidget(bar, 1)
                sl.addLayout(row)
            sl.addStretch()
            left_panel.addWidget(sa)
            
        layout.addLayout(left_panel, 6)
        
        # Divider
        div = QFrame()
        div.setFixedWidth(1)
        div.setStyleSheet(f"background: {bd}; border: none;")
        layout.addWidget(div)
        
        # ── RIGHT: Circular Widgets ──
        right_panel = QVBoxLayout()
        right_panel.setSpacing(SPACE["2xl"])
        
        # 1. Streak
        streak_val = self._analytics.current_streak()
        streak_max = 30 # example 30-day goal
        
        streak_layout = QVBoxLayout()
        streak_layout.setSpacing(SPACE["sm"])
        streak_widget = CircularProgress(
            streak_val, streak_max, t, color_key="accent", icon="", 
            label=""
        )
        streak_widget.start_animation(delay=200)
        
        streak_lbl = QLabel("Günlük Seri" if self._lng == "tr" else "Day Streak")
        streak_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['sm']}px; font-weight: 600; border: none;")
        streak_lbl.setAlignment(Qt.AlignCenter)
        
        streak_layout.addWidget(streak_widget, 0, Qt.AlignCenter)
        streak_layout.addWidget(streak_lbl)
        right_panel.addLayout(streak_layout)
        
        # 2. Total translations vs saved
        total_lookups = self._analytics.total_lookups()
        total_saved = self._analytics.total_saved()
        
        saved_layout = QVBoxLayout()
        saved_layout.setSpacing(SPACE["sm"])
        saved_widget = CircularProgress(
            total_saved, max(total_lookups, 1), t, color_key="success", icon="", 
            label=""
        )
        saved_widget.start_animation(delay=400)
        
        saved_lbl = QLabel("Kaydedildi" if self._lng == "tr" else "Words Saved")
        saved_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['sm']}px; font-weight: 600; border: none;")
        saved_lbl.setAlignment(Qt.AlignCenter)
        
        saved_layout.addWidget(saved_widget, 0, Qt.AlignCenter)
        saved_layout.addWidget(saved_lbl)
        right_panel.addLayout(saved_layout)
        
        # Quick summary texts
        summary = QLabel(f"<b>{total_lookups}</b> toplam çeviri" if self._lng == "tr" else f"<b>{total_lookups}</b> total lookups")
        summary.setAlignment(Qt.AlignCenter)
        summary.setStyleSheet(f"color: {fg2}; font-size: {TYPO['sm']}px; border: none;")
        right_panel.addWidget(summary)
        
        right_panel.addStretch()
        layout.addLayout(right_panel, 4)
        
        self.body.addLayout(layout)
