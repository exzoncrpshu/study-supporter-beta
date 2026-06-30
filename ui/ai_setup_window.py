"""
AI Setup Window — Wizard to configure Gemini API Key.
"""
import webbrowser
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QWidget
from PySide6.QtCore import Qt

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, FONT_FALLBACK
from infra.config import UILANG

class AISetupWin(EliteWin):
    def __init__(self, cfg):
        t = cfg.theme
        lng = UILANG.get(cfg.ui_lang, UILANG["en"])
        super().__init__(t, 450, 400, "🤖 Yapay Zeka Entegrasyonu")
        
        self._cfg = cfg
        self._t = t
        self._build_ui()

    def _build_ui(self):
        t = self._t
        fg = t.get("text_primary", "#F2F2F7")
        fg2 = t.get("text_secondary", "#AEAEB2")
        accent = t.get("accent", "#0A84FF")
        s2 = t.get("surface_2", "#141416")
        s3 = t.get("surface_3", "#2C2C2E")
        bd = t.get("border_default", "#2C2C2E")

        # Info Text
        info_lbl = QLabel(
            "StudySupporter yapay zeka özelliklerini (bağlamsal analiz, örnek cümleler) "
            "kullanabilmek için Google Gemini API anahtarına ihtiyacınız var.\n\n"
            "Anahtar tamamen ücretsizdir ve dakikada 15 istek hakkı sunar."
        )
        info_lbl.setWordWrap(True)
        info_lbl.setStyleSheet(f"color: {fg2}; font-size: {TYPO['sm']}px; line-height: 1.5; border: none;")
        self.body.addWidget(info_lbl)

        # How to get
        link_btn = QPushButton("🔑 Google AI Studio'dan Anahtar Al")
        link_btn.setCursor(Qt.PointingHandCursor)
        link_btn.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {accent};"
            f"border: 1px solid {accent}; border-radius: {RADIUS['sm']}px;"
            f"padding: {SPACE['sm']}px; font-weight: bold; }}"
            f"QPushButton:hover {{ background: {s3}; }}"
        )
        link_btn.clicked.connect(lambda: webbrowser.open("https://aistudio.google.com/app/apikey"))
        self.body.addWidget(link_btn)

        self.body.addSpacing(SPACE["lg"])

        # Input
        input_lbl = QLabel("API Anahtarınız:")
        input_lbl.setStyleSheet(f"color: {fg}; font-weight: bold; font-size: {TYPO['sm']}px; border: none;")
        self.body.addWidget(input_lbl)

        self.api_input = QLineEdit(self._cfg.get("gemini_api_key", ""))
        self.api_input.setPlaceholderText("AIzaSy...")
        self.api_input.setEchoMode(QLineEdit.Password)
        self.api_input.setStyleSheet(
            f"QLineEdit {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"padding: {SPACE['md']}px; font-family: monospace; font-size: {TYPO['sm']}px; }}"
            f"QLineEdit:focus {{ border-color: {accent}; }}"
        )
        self.body.addWidget(self.api_input)

        self.body.addStretch()

        # Save Button
        save_btn = QPushButton("Kaydet ve Aktifleştir")
        save_btn.setFixedHeight(46)
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.setStyleSheet(
            f"QPushButton {{ background: {accent}; color: white;"
            f"border-radius: {RADIUS['xl']}px; font-weight: 800;"
            f"font-size: {TYPO['md']}px; border: none; }}"
            f"QPushButton:hover {{ background: {t.get('accent_hover', accent)}; }}"
        )
        save_btn.clicked.connect(self._save_api_key)
        self.body.addWidget(save_btn)

    def _save_api_key(self):
        key = self.api_input.text().strip()
        self._cfg.save(gemini_api_key=key)
        
        from ui.toast import show_toast
        show_toast("Yapay Zeka ayarları güncellendi!", self._t, "🤖", "success")
        self.fade_close()
