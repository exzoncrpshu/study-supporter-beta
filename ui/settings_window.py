"""
Settings Window — grouped, themed, icon-rich.

Groups:
  🌐 Çeviri: target language, UI language
  🎨 Görünüm: 6 theme segmented picker
  ⚡ Sistem: auto-start, fullscreen mode
"""
import os, sys, subprocess

from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QComboBox,
    QFrame, QWidget, QLineEdit, QTextEdit,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPainter, QColor, QBrush, QPen, QFont

from ui.base import EliteWin, ToggleSwitch
from ui.design_tokens import (
    TYPO, SPACE, RADIUS, FONT_FAMILY, FONT_FALLBACK,
    THEMES as TOKEN_THEMES, THEME_ORDER,
)
from infra.config import UILANG, LANGUAGES, LANG_FLAGS, VERSION
from services.discord_logger import telemetry
from services.backup_service import create_backup, restore_backup
from ui.toast import show_toast


# ── Auto-start helpers ─────────────────────────────────────────────────────

def _startup_lnk() -> str:
    return os.path.join(
        os.environ.get("APPDATA", os.path.expanduser("~")),
        "Microsoft", "Windows", "Start Menu", "Programs", "Startup",
        "StudySupporter.lnk",
    )


def is_auto_start() -> bool:
    return os.path.exists(_startup_lnk())


def set_auto_start(on: bool):
    lnk = _startup_lnk()
    if on:
        try:
            exe = sys.executable
            from infra.config import EXE_DIR
            ps = (
                f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
                f"$s.TargetPath='{exe}';"
                f"$s.Arguments='--silent';"
                f"$s.WorkingDirectory='{EXE_DIR}';"
                f"$s.Save()"
            )
            subprocess.run(["powershell", "-Command", ps], capture_output=True)
        except Exception:
            pass
    else:
        try:
            os.remove(lnk)
        except Exception:
            pass


# ── Theme Picker Widget ───────────────────────────────────────────────────

class ThemePicker(QWidget):
    """Grid of theme swatches with selection indicator."""
    from PySide6.QtCore import Signal
    theme_changed = Signal(str)

    def __init__(self, t: dict, current_key: str, parent=None):
        super().__init__(parent)
        self._t = t
        self._selected = current_key
        self.setFixedHeight(52)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(SPACE["sm"])

        self._buttons = {}
        for key in THEME_ORDER:
            theme = TOKEN_THEMES[key]
            btn = QPushButton()
            btn.setFixedSize(48, 44)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip(f"{theme['icon']} {theme['name']}")
            btn.setProperty("theme_key", key)
            btn.clicked.connect(lambda checked, k=key: self._select(k))
            self._buttons[key] = btn
            lay.addWidget(btn)

        # Also add "auto" option
        auto_btn = QPushButton("🔄")
        auto_btn.setFixedSize(48, 44)
        auto_btn.setCursor(Qt.PointingHandCursor)
        auto_btn.setToolTip("Otomatik / Auto")
        auto_btn.setProperty("theme_key", "auto")
        auto_btn.clicked.connect(lambda: self._select("auto"))
        self._buttons["auto"] = auto_btn
        lay.addWidget(auto_btn)
        lay.addStretch()

        self._update_styles()

    def _select(self, key: str):
        self._selected = key
        self._update_styles()
        self.theme_changed.emit(key)

    def _update_styles(self):
        accent = self._t.get("accent", "#0A84FF")
        s2 = self._t.get("surface_2", self._t.get("bg2", "#141416"))
        s3 = self._t.get("surface_3", s2)
        bd = self._t.get("border_default", self._t.get("brd", "#2C2C2E"))

        for key, btn in self._buttons.items():
            is_sel = key == self._selected

            if key == "auto":
                bg = accent if is_sel else s2
                fg_c = "#FFFFFF" if is_sel else self._t.get("text_primary", "#F2F2F7")
                border = accent if is_sel else bd
                btn.setStyleSheet(
                    f"QPushButton {{ background: {bg}; color: {fg_c};"
                    f"border: 2px solid {border}; border-radius: {RADIUS['sm']}px;"
                    f"font-size: {TYPO['lg']}px; }}"
                    f"QPushButton:hover {{ background: {s3}; }}"
                )
            else:
                theme = TOKEN_THEMES[key]
                swatch_bg = theme.get("surface_0", "#000")
                swatch_accent = theme.get("accent", "#0A84FF")
                border = accent if is_sel else bd
                border_w = "3px" if is_sel else "1px"
                btn.setStyleSheet(
                    f"QPushButton {{ background: qlineargradient("
                    f"x1:0,y1:0,x2:1,y2:1,"
                    f"stop:0 {swatch_bg}, stop:0.7 {swatch_bg}, stop:1 {swatch_accent});"
                    f"border: {border_w} solid {border}; border-radius: {RADIUS['sm']}px; }}"
                    f"QPushButton:hover {{ border-color: {swatch_accent}; }}"
                )

    @property
    def selected_key(self) -> str:
        return self._selected


# ── Settings Window ────────────────────────────────────────────────────────

class SettingsWin(EliteWin):
    def __init__(self, cfg):
        t = cfg.theme
        lng = UILANG[cfg.ui_lang]
        super().__init__(t, 460, 720, lng["settings"], pin=True)
        self._cfg = cfg
        self._t = t
        self._lng = lng

        telemetry.log_feature_open("Settings")

        # Create Scroll Area
        from PySide6.QtWidgets import QScrollArea
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.scroll_container = QWidget()
        self.scroll_container.setStyleSheet("background: transparent;")
        self.scroll_layout = QVBoxLayout(self.scroll_container)
        self.scroll_layout.setContentsMargins(0, 0, 10, 0)
        self.scroll_layout.setSpacing(SPACE["md"])
        
        self.scroll.setWidget(self.scroll_container)
        self.body.addWidget(self.scroll)

        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")
        s1 = t.get("surface_1", t.get("bg2", "#0A0A0C"))
        s2 = t.get("surface_2", s1)
        bd = t.get("border_default", t.get("brd", "#2C2C2E"))
        bs = t.get("border_subtle", bd)

        combo_style = (
            f"QComboBox {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"padding: {SPACE['sm']}px {SPACE['lg']}px;"
            f"font-family: {FONT_FALLBACK}; font-weight: 500; }}"
            f"QComboBox:hover {{ border-color: {accent}; background: {s2}; }}"
            f"QComboBox::drop-down {{ border: none; width: 24px; }}"
        )

        # ── GROUP: Translation ────────────────────────────────────────────
        self._add_group_header(lng["group_translation"])

        self.lc = QComboBox()
        self.lc.setStyleSheet(combo_style)
        for k, v in LANGUAGES.items():
            self.lc.addItem(f"{LANG_FLAGS.get(k, '🏳️')} {v}", k)
        self.lc.setCurrentIndex(
            next((i for i, (k, _) in enumerate(LANGUAGES.items()) if k == cfg.lang), 0)
        )
        self._setting_row(lng["tgt_lang"], lng["desc_target_lang"], self.lc)

        # ── GROUP: Appearance ─────────────────────────────────────────────
        self._add_group_header(lng["group_appearance"])

        theme_lbl = QLabel(lng["theme"])
        theme_lbl.setStyleSheet(
            f"color: {fg}; font-weight: 600; font-size: {TYPO['md']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self.scroll_layout.addWidget(theme_lbl)

        self.theme_picker = ThemePicker(t, cfg.get("theme", "auto"))
        self.theme_picker.theme_changed.connect(lambda k: self._cfg.save(theme=k))
        self.scroll_layout.addWidget(self.theme_picker)

        # UI language
        self.uic = QComboBox()
        self.uic.setStyleSheet(combo_style)
        self.uic.addItem("🇹🇷 Türkçe", "tr")
        self.uic.addItem("🇬🇧 English", "en")
        self.uic.addItem("🇩🇪 Deutsch", "de")
        ui_idx = {"tr": 0, "en": 1, "de": 2}.get(cfg.ui_lang, 0)
        self.uic.setCurrentIndex(ui_idx)
        self._setting_row(lng["app_ui"], lng["desc_ui_lang"], self.uic)

        # ── GROUP: System ─────────────────────────────────────────────────
        self._add_group_header(lng["group_system"])

        self.dash_tgl = ToggleSwitch(t, cfg.get("show_dashboard_on_startup", True))
        self._setting_row(lng.get("show_dashboard", "Show Dashboard on Startup"), "", self.dash_tgl)

        self.tgl = ToggleSwitch(t, is_auto_start())
        self._setting_row(lng["auto_start"], lng["desc_auto_start"], self.tgl)

        self.gtgl = ToggleSwitch(t, cfg.stealth_mode)
        self._setting_row(lng["game_mode"], lng["desc_game_mode"], self.gtgl)
        
        # Popup Duration Slider
        from PySide6.QtWidgets import QSlider, QHBoxLayout
        pd_row = QHBoxLayout()
        self.pd_slider = QSlider(Qt.Horizontal)
        self.pd_slider.setRange(5, 20)
        self.pd_slider.setValue(cfg.get("popup_duration", 15))
        self.pd_slider.setStyleSheet(f"QSlider::handle:horizontal {{ background: {accent}; border-radius: 5px; width: 10px; }}")
        
        self.pd_val_lbl = QLabel(f"{self.pd_slider.value()} sn")
        self.pd_val_lbl.setStyleSheet(f"color: {fg}; font-weight: bold; font-family: {FONT_FALLBACK};")
        self.pd_slider.valueChanged.connect(lambda v: self.pd_val_lbl.setText(f"{v} sn"))
        
        pd_row.addWidget(self.pd_slider)
        pd_row.addWidget(self.pd_val_lbl)
        
        pd_widget = QWidget()
        pd_widget.setLayout(pd_row)
        self._setting_row(lng.get("popup_duration", "Popup Kapanma Süresi"), lng.get("desc_popup_duration", "Çeviri penceresinin açık kalma süresi (sn)"), pd_widget)



        # ── Apply button ──────────────────────────────────────────────────
        self.scroll_layout.addSpacing(SPACE["xl"])
        apply_btn = QPushButton(lng["apply"])
        apply_btn.setFixedHeight(46)
        apply_btn.setCursor(Qt.PointingHandCursor)
        apply_btn.setStyleSheet(
            f"QPushButton {{ background: {accent}; color: white;"
            f"border-radius: {RADIUS['xl']}px; font-weight: 800;"
            f"font-size: {TYPO['md']}px; border: none; }}"
            f"QPushButton:hover {{ background: {t.get('accent_hover', accent)}; }}"
        )
        apply_btn.clicked.connect(self._apply)
        self.scroll_layout.addWidget(apply_btn)

        # ── GROUP: Data Management ─────────────────────────────────────────
        self._add_group_header(lng.get("group_data", "💾 VERİ YÖNETİMİ"))
        
        bk_row = QHBoxLayout()
        bk_row.setSpacing(SPACE["md"])

        bk_btn = QPushButton(lng.get("backup", "💾 Yedekle"))
        bk_btn.setFixedHeight(36)
        bk_btn.setCursor(Qt.PointingHandCursor)
        bk_btn.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"font-size: {TYPO['xs']}px; font-weight: 600; }}"
            f"QPushButton:hover {{ border-color: {accent}; }}"
        )
        bk_btn.clicked.connect(self._backup)
        bk_row.addWidget(bk_btn)

        rs_btn = QPushButton(lng.get("restore", "📥 Geri Yükle"))
        rs_btn.setFixedHeight(36)
        rs_btn.setCursor(Qt.PointingHandCursor)
        rs_btn.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"font-size: {TYPO['xs']}px; font-weight: 600; }}"
            f"QPushButton:hover {{ border-color: {accent}; }}"
        )
        rs_btn.clicked.connect(self._restore)
        bk_row.addWidget(rs_btn)
        
        data_widget = QWidget()
        data_widget.setLayout(bk_row)
        self._setting_row("Notebook Verileri", "Tüm kelime ve ayarları bilgisayarına kaydet", data_widget)

        # ── GROUP: Feedback ───────────────────────────────────────────────
        self._add_group_header(lng.get("feedback_title", "📬 GERİ BİLDİRİM"))

        fb_row = QHBoxLayout()
        self._feedback_input = QLineEdit()
        self._feedback_input.setPlaceholderText(lng.get("feedback_placeholder", "Hata veya öneri..."))
        self._feedback_input.setStyleSheet(
            f"QLineEdit {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"padding: {SPACE['sm']}px; font-size: {TYPO['sm']}px; }}"
            f"QLineEdit:focus {{ border-color: {accent}; }}"
        )
        
        fb_btn = QPushButton("Gönder")
        fb_btn.setCursor(Qt.PointingHandCursor)
        fb_btn.setStyleSheet(
            f"QPushButton {{ background: {accent}; color: white;"
            f"border-radius: {RADIUS['sm']}px; padding: {SPACE['sm']}px {SPACE['md']}px; font-weight: bold; }}"
        )
        fb_btn.clicked.connect(self._send_feedback)
        
        fb_row.addWidget(self._feedback_input, 1)
        fb_row.addWidget(fb_btn)
        self.scroll_layout.addLayout(fb_row)

        # Version footer
        ver = QLabel(f"StudySupporter v{VERSION}")
        ver.setAlignment(Qt.AlignCenter)
        ver.setStyleSheet(
            f"color: {fg3}; font-size: {TYPO['2xs']}px; border: none;"
        )
        self.scroll_layout.addWidget(ver)

    def _add_group_header(self, text: str):
        """Add group separator with title."""
        self.scroll_layout.addSpacing(SPACE["lg"])
        lbl = QLabel(text)
        accent = self._t.get("accent", "#0A84FF")
        lbl.setStyleSheet(
            f"color: {accent}; font-weight: 800;"
            f"font-size: {TYPO['xs']}px; letter-spacing: 1px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self.scroll_layout.addWidget(lbl)
        sep = QFrame()
        sep.setFixedHeight(1)
        bd = self._t.get("border_subtle", self._t.get("brd", "#1A1A1C"))
        sep.setStyleSheet(f"background: {bd}; border: none;")
        self.scroll_layout.addWidget(sep)

    def _setting_row(self, label: str, description: str, widget):
        """Setting row with label, description, and control widget."""
        row = QHBoxLayout()
        row.setSpacing(SPACE["md"])

        left = QVBoxLayout()
        left.setSpacing(1)
        lbl = QLabel(label)
        fg = self._t.get("text_primary", self._t.get("fg", "#F2F2F7"))
        lbl.setStyleSheet(
            f"color: {fg}; font-weight: 600; font-size: {TYPO['md']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        left.addWidget(lbl)

        if description:
            desc = QLabel(description)
            fg3 = self._t.get("text_tertiary", self._t.get("fg2", "#636366"))
            desc.setStyleSheet(
                f"color: {fg3}; font-size: {TYPO['xs']}px;"
                f"font-family: {FONT_FALLBACK}; border: none;"
            )
            desc.setWordWrap(True)
            left.addWidget(desc)

        row.addLayout(left, 1)
        row.addWidget(widget)
        self.scroll_layout.addLayout(row)

    def _apply(self):
        old_theme = self._cfg.theme_key
        old_lang = self._cfg.lang
        old_ui = self._cfg.ui_lang
        
        new_theme = self.theme_picker.selected_key
        new_lang = self.lc.currentData()
        new_ui_lang = self.uic.currentData()
        
        lang_changed = (new_ui_lang != self._cfg.ui_lang)

        self._cfg.save(
            lang=new_lang,
            theme=new_theme,
            ui=new_ui_lang,
            stealth_mode=self.gtgl._checked,
            show_dashboard_on_startup=self.dash_tgl._checked,
            popup_duration=self.pd_slider.value()
        )
        set_auto_start(self.tgl._checked)
        
        if lang_changed:
            from PySide6.QtCore import QProcess
            import sys
            QProcess.startDetached(sys.executable, sys.argv)
            from PySide6.QtWidgets import QApplication
            QApplication.quit()
        
        self.fade_close()

    def _send_feedback(self):
        text = self._feedback_input.text().strip()
        if not text:
            return
        telemetry.log_feedback(text)
        self._feedback_input.clear()
        show_toast(
            self._lng.get("feedback_sent", "✓ Sent!"),
            self._t, "✅", "success"
        )

    def _backup(self):
        try:
            create_backup()
            show_toast(
                self._lng.get("backup_done", "✓ Backup created!"),
                self._t, "💾", "success"
            )
        except Exception as e:
            show_toast(f"Backup failed: {e}", self._t, "⚠️", "error")

    def _restore(self):
        try:
            from PySide6.QtWidgets import QFileDialog
            from services.backup_service import list_backups
            # Try auto-finding latest backup first
            backups = list_backups()
            if backups:
                zip_path = backups[0]["path"]
            else:
                zip_path, _ = QFileDialog.getOpenFileName(
                    self, "Restore Backup", "", "ZIP Files (*.zip)"
                )
            if not zip_path:
                return
            restore_backup(zip_path)
            show_toast(
                self._lng.get("restore_done", "✓ Restored!"),
                self._t, "📥", "success"
            )
        except Exception as e:
            show_toast(f"Restore failed: {e}", self._t, "⚠️", "error")
