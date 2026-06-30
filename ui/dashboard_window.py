"""
Dashboard Window — The main hub for StudySupporter.

Features:
  - Welcome message & stats overview
  - Quick launch buttons for Quiz, Flashcard, and Match Game
  - Access to Notebook, Stats, and Settings
"""
from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QWidget, QGridLayout, QFrame, QProgressBar
)
from PySide6.QtCore import Qt

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, FONT_FALLBACK
from infra.event_bus import get_bus
from infra.config import UILANG


class DashboardWin(EliteWin):
    """Main hub window for StudySupporter."""

    def __init__(self, cfg, sr_engine, notebook):
        t = cfg.theme
        self._cfg = cfg
        self._sr = sr_engine
        self._nb = notebook
        self._t = t
        
        lng = UILANG.get(cfg.ui_lang, UILANG["en"])
        title = "StudySupporter Dashboard"
        super().__init__(t, 500, 600, title, pin=False, resizable=True)
        self.setMinimumSize(500, 600)
        self.setMaximumSize(600, 800)
        
        # We redirect body to content so header isn't wiped if we clear it (though we won't clear it here)
        self.body = self.content

        # Telemetry
        from services.discord_logger import telemetry
        telemetry.log_feature_open("Dashboard")

        self._build_ui()

    def _build_ui(self):
        t = self._t
        lng = UILANG.get(self._cfg.ui_lang, UILANG["en"])
        
        fg = t.get("text_primary", "#F2F2F7")
        fg2 = t.get("text_secondary", "#AEAEB2")
        accent = t.get("accent", "#0A84FF")
        s2 = t.get("surface_2", "#141416")
        s3 = t.get("surface_3", s2)
        bd = t.get("border_default", "#2C2C2E")
        
        bus = get_bus()

        # ── Welcome & Stats ──
        stats = self._sr.get_stats()
        due_count = stats.get("due_today", 0)
        total_words = len(self._nb.items)
        
        welcome_lbl = QLabel("👋 Hoş Geldin!")
        welcome_lbl.setAlignment(Qt.AlignCenter)
        welcome_lbl.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['2xl']}px; font-weight: 800;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self.body.addWidget(welcome_lbl)
        
        empty_state_msg = " 🎉 Harika!" if due_count == 0 else ""
        stat_text = f"Defterinde <b><font color='{accent}'>{total_words}</font></b> kelime var. Bugün <b><font color='{accent}'>{due_count}</font></b> kelime tekrar bekliyor.{empty_state_msg}"
        stat_lbl = QLabel(stat_text)
        stat_lbl.setAlignment(Qt.AlignCenter)
        stat_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['sm']}px; border: none;")
        self.body.addWidget(stat_lbl)
        
        self.body.addSpacing(SPACE["md"])

        # ── Daily Goal Progress ──
        daily_goal = self._cfg.get("daily_goal", 20)
        reviewed = stats.get("reviewed_today", 0)
        progress_pct = min(100, int((reviewed / daily_goal) * 100)) if daily_goal > 0 else 100
        
        prog_row = QHBoxLayout()
        prog_lbl = QLabel("Günlük Hedef:")
        prog_lbl.setStyleSheet(f"color: {fg}; font-size: {TYPO['sm']}px; font-weight: bold;")
        
        prog_bar = QProgressBar()
        prog_bar.setValue(progress_pct)
        prog_bar.setTextVisible(False)
        prog_bar.setFixedHeight(12)
        # 3.0: Modernized progress bar
        prog_bg = t.get("surface_3", "#2D2D3D")
        prog_bar.setStyleSheet(
            f"QProgressBar {{ border: none; border-radius: 6px; background-color: {prog_bg}; }}"
            f"QProgressBar::chunk {{ background-color: {accent}; border-radius: 6px; }}"
        )
        
        prog_val_lbl = QLabel(f"%{progress_pct} ({reviewed}/{daily_goal})")
        prog_val_lbl.setStyleSheet(f"color: {fg}; font-size: {TYPO['sm']}px; font-weight: bold;")
        
        prog_row.addWidget(prog_lbl)
        prog_row.addWidget(prog_bar, 1)
        prog_row.addWidget(prog_val_lbl)
        self.body.addLayout(prog_row)

        self.body.addSpacing(SPACE["xl"])
        
        # ── Learning Modules (Card UI) ──
        learn_lbl = QLabel(lng.get("learning_modules", "Öğrenme Modülleri"))
        learn_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['xs']}px; font-weight: 700; border: none;")
        self.body.addWidget(learn_lbl)
        
        grid = QGridLayout()
        grid.setHorizontalSpacing(SPACE["md"])
        grid.setVerticalSpacing(SPACE["md"])
        grid.setRowMinimumHeight(0, 85)
        grid.setRowMinimumHeight(1, 85)
        
        from ui.icons import get_icon

        class ModuleCard(QFrame):
            def __init__(self, icon_name, title, subtitle, callback, highlight=False):
                super().__init__()
                self.callback = callback
                self.setCursor(Qt.PointingHandCursor)
                self.setFixedHeight(85)
                
                lay = QVBoxLayout(self)
                lay.setContentsMargins(SPACE["md"], SPACE["md"], SPACE["md"], SPACE["md"])
                lay.setSpacing(4)
                
                # Icon + Title row
                top_row = QHBoxLayout()
                
                icon_color = "#FFFFFF" if highlight else accent
                icon_lbl = QLabel()
                icon_lbl.setPixmap(get_icon(icon_name, icon_color).pixmap(24, 24))
                top_row.addWidget(icon_lbl)
                
                title_color = "white" if highlight else accent
                title_lbl = QLabel(title)
                title_lbl.setStyleSheet(f"color: {title_color}; font-weight: 800; font-size: {TYPO['md']}px; border: none; background: transparent;")
                top_row.addWidget(title_lbl)
                top_row.addStretch()
                
                lay.addLayout(top_row)
                
                # Subtitle
                sub_color = "rgba(255,255,255,0.7)" if highlight else fg2
                sub_lbl = QLabel(subtitle)
                sub_lbl.setStyleSheet(f"color: {sub_color}; font-size: {TYPO['xs']}px; border: none; background: transparent;")
                lay.addWidget(sub_lbl)
                
                lay.addStretch()
                
                # Styles
                if highlight:
                    bg = accent
                    border = f"1px solid {accent}"
                    hover_bg = t.get('accent_hover', accent)
                    hover_border = f"1px solid {t.get('accent_pressed', accent)}"
                else:
                    bg = s2
                    border = f"1px solid {t.get('border_subtle', '#3A3A4A')}"
                    hover_bg = s3
                    hover_border = f"1px solid {accent}"
                    
                self.setStyleSheet(
                    f"QFrame {{ background: {bg}; border: {border}; border-radius: {RADIUS['lg']}px; }}"
                    f"QFrame:hover {{ background: {hover_bg}; border: {hover_border}; }}"
                )
                
            def mousePressEvent(self, e):
                if e.button() == Qt.LeftButton:
                    self.callback()
                super().mousePressEvent(e)

        quiz_card = ModuleCard("edit", lng.get("quiz_title", "Kelime Quiz"), lng.get("quiz_desc", "Öğrendiklerini test et"), lambda: bus.open_quiz.emit(), highlight=(due_count > 0))
        grid.addWidget(quiz_card, 0, 0)
        
        fc_card = ModuleCard("layers", lng.get("fc_title", "Flashcard"), lng.get("fc_desc", "Hızlı kelime ezberi"), lambda: bus.open_flashcard.emit())
        grid.addWidget(fc_card, 0, 1)
        
        match_card = ModuleCard("gamepad", lng.get("match_title", "Eşleştirme"), lng.get("match_desc", "Eğlenerek pekiştir"), lambda: bus.open_match_game.emit())
        grid.addWidget(match_card, 1, 0, 1, 2)
        
        self.body.addLayout(grid)
        self.body.addSpacing(SPACE["xl"])
        
        # ── Divider ──
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {bd}; border: none;")
        self.body.addWidget(div)
        self.body.addSpacing(SPACE["md"])
        
        # ── Tools (Grid Layout) ──
        tools_lbl = QLabel(lng.get("tools", "Araçlar"))
        tools_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['xs']}px; font-weight: 700; border: none;")
        self.body.addWidget(tools_lbl)
        
        tools_grid = QGridLayout()
        tools_grid.setSpacing(SPACE["md"])
        
        def _make_tool_btn(icon_name, text, callback):
            btn = QPushButton(f"  {text}")
            btn.setIcon(get_icon(icon_name, fg))
            btn.setFixedHeight(40)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(
                f"QPushButton {{ background: {s2}; color: {fg};"
                f"border: 1px solid {bd}; border-radius: {RADIUS['md']}px; font-weight: 600;"
                f"font-size: {TYPO['sm']}px; font-family: {FONT_FALLBACK}; text-align: center; }}"
                f"QPushButton:hover {{ border-color: {accent}; background: {s3}; }}"
            )
            btn.clicked.connect(callback)
            return btn
            
        tools_grid.addWidget(_make_tool_btn("book", lng.get("notebook", "Defter"), lambda: bus.open_notebook.emit()), 0, 0)
        tools_grid.addWidget(_make_tool_btn("bar-chart", lng.get("stats", "İstatistik"), lambda: bus.open_heatmap.emit()), 0, 1)
        tools_grid.addWidget(_make_tool_btn("file-text", lng.get("pdf_reader", "PDF Oku"), lambda: bus.open_reader.emit()), 0, 2)
        
        tools_grid.addWidget(_make_tool_btn("settings", lng.get("settings", "Ayarlar"), lambda: bus.open_settings.emit()), 1, 0)
        tools_grid.addWidget(_make_tool_btn("cpu", lng.get("ai_setup", "Yapay Zeka"), lambda: bus.open_ai_setup.emit()), 1, 1)
        tools_grid.addWidget(_make_tool_btn("wand", lng.get("wizard", "Sihirbaz"), lambda: bus.open_onboarding.emit()), 1, 2)
        
        self.body.addLayout(tools_grid)
        self.body.addStretch()
        
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self.adjustSize)
