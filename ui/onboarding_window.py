"""
Onboarding Window — First-run setup wizard.

3-step premium wizard:
  Step 1: Language selection (target language)
  Step 2: Theme selection (6 themes + auto)
  Step 3: How to use (animated tutorial)
"""
from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QWidget, QFrame, QGridLayout,
)
from PySide6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve,
    QParallelAnimationGroup, QPoint, QTimer,
    Signal,
)
from PySide6.QtGui import QFont

from ui.base import EliteWin
from ui.design_tokens import (
    TYPO, SPACE, RADIUS, ANIM, FONT_FAMILY, FONT_FALLBACK,
    THEMES as TOKEN_THEMES, THEME_ORDER,
)
from infra.config import UILANG, LANGUAGES, LANG_FLAGS


class OnboardingWin(EliteWin):
    """Premium 3-step onboarding wizard for first-time users."""

    onboarding_complete = Signal()

    def __init__(self, cfg):
        t = cfg.theme
        super().__init__(t, 500, 520, resizable=True)
        self.setMaximumSize(520, 600)
        self._cfg = cfg
        self._t = t
        self._step = 0
        self._total_steps = 3
        self._selected_lang = cfg.lang
        self._selected_theme = cfg.theme_key
        self._pinned = True  # Can't auto-close

        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")
        s2 = t.get("surface_2", t.get("bg2", "#141416"))

        # ── Build step 1 ──
        self._step_container = QWidget()
        self._step_layout = QVBoxLayout(self._step_container)
        self._step_layout.setContentsMargins(0, 0, 0, 0)
        self._step_layout.setSpacing(SPACE["md"])
        self.body.addWidget(self._step_container, 1)

        # ── Step indicator dots ──
        self._dots_row = QHBoxLayout()
        self._dots_row.setSpacing(SPACE["sm"])
        self._dots_row.addStretch()
        self._dot_labels = []
        for i in range(self._total_steps):
            dot = QLabel("●" if i == 0 else "○")
            dot.setStyleSheet(
                f"color: {accent if i == 0 else fg3}; font-size: {TYPO['lg']}px; border: none;"
            )
            self._dot_labels.append(dot)
            self._dots_row.addWidget(dot)
        self._dots_row.addStretch()
        self.body.addLayout(self._dots_row)

        # ── Navigation buttons ──
        nav = QHBoxLayout()
        nav.setSpacing(SPACE["lg"])

        self._back_btn = QPushButton("← Geri")
        self._back_btn.setFixedHeight(44)
        self._back_btn.setCursor(Qt.PointingHandCursor)
        self._back_btn.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 1px solid {t.get('border_default', '#2C2C2E')};"
            f"border-radius: {RADIUS['xl']}px; font-weight: 600;"
            f"font-size: {TYPO['md']}px; font-family: {FONT_FALLBACK}; }}"
            f"QPushButton:hover {{ border-color: {accent}; color: {accent}; }}"
        )
        self._back_btn.clicked.connect(self._go_back)
        self._back_btn.hide()
        nav.addWidget(self._back_btn, 1)

        self._next_btn = QPushButton("İleri →")
        self._next_btn.setFixedHeight(44)
        self._next_btn.setCursor(Qt.PointingHandCursor)
        self._next_btn.setStyleSheet(
            f"QPushButton {{ background: {accent}; color: white;"
            f"border: none; border-radius: {RADIUS['xl']}px; font-weight: 800;"
            f"font-size: {TYPO['md']}px; font-family: {FONT_FALLBACK}; }}"
            f"QPushButton:hover {{ background: {t.get('accent_hover', accent)}; }}"
            f"QPushButton:pressed {{ background: {t.get('accent_pressed', accent)}; }}"
        )
        self._next_btn.clicked.connect(self._go_next)
        nav.addWidget(self._next_btn, 1)

        self.body.addLayout(nav)

        # Build first step
        self._build_step(0)

        # Center on screen
        from PySide6.QtWidgets import QApplication
        scr = QApplication.primaryScreen().availableGeometry()
        self.move(
            (scr.width() - self.width()) // 2,
            (scr.height() - self.height()) // 2,
        )

    def _update_dots(self):
        accent = self._t.get("accent", "#0A84FF")
        fg3 = self._t.get("text_tertiary", "#636366")
        for i, dot in enumerate(self._dot_labels):
            if i == self._step:
                dot.setText("●")
                dot.setStyleSheet(f"color: {accent}; font-size: {TYPO['lg']}px; border: none;")
            elif i < self._step:
                dot.setText("●")
                dot.setStyleSheet(f"color: {accent}; font-size: {TYPO['lg']}px; border: none; opacity: 0.5;")
            else:
                dot.setText("○")
                dot.setStyleSheet(f"color: {fg3}; font-size: {TYPO['lg']}px; border: none;")

    def _clear_step(self):
        while self._step_layout.count():
            item = self._step_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                def _clear(layout):
                    while layout.count():
                        child = layout.takeAt(0)
                        if child.widget():
                            child.widget().deleteLater()
                        elif child.layout():
                            _clear(child.layout())
                _clear(item.layout())

    def _build_step(self, step: int):
        self._clear_step()
        self._step = step
        self._update_dots()

        lng = UILANG.get(self._cfg.ui_lang, UILANG["tr"])

        if step == 0:
            self._build_lang_step()
            self._back_btn.hide()
            self._next_btn.setText("İleri →")
        elif step == 1:
            self._build_theme_step()
            self._back_btn.show()
            self._next_btn.setText("İleri →")
        elif step == 2:
            self._build_tutorial_step()
            self._back_btn.show()
            self._next_btn.setText("🚀 Başlayalım!")

    def _build_lang_step(self):
        """Step 1: Target language selection."""
        fg = self._t.get("text_primary", "#F2F2F7")
        fg2 = self._t.get("text_secondary", "#AEAEB2")
        accent = self._t.get("accent", "#0A84FF")
        s2 = self._t.get("surface_2", "#141416")
        bd = self._t.get("border_default", "#2C2C2E")

        # Title
        emoji = QLabel("🌍")
        emoji.setAlignment(Qt.AlignCenter)
        emoji.setStyleSheet(f"font-size: 48px; border: none;")
        self._step_layout.addWidget(emoji)

        title = QLabel("Hangi dili öğrenmek istiyorsun?")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['xl']}px; font-weight: 700;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self._step_layout.addWidget(title)

        subtitle = QLabel("Çeviri hedef dilini seç. Daha sonra değiştirebilirsin.")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(
            f"color: {fg2}; font-size: {TYPO['sm']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self._step_layout.addWidget(subtitle)

        self._step_layout.addSpacing(SPACE["lg"])

        # Language grid (3 columns)
        grid = QGridLayout()
        grid.setSpacing(SPACE["md"])

        popular = ["tr", "en", "de", "es", "fr", "it", "ru", "ja", "ko", "pt", "ar", "zh"]
        self._lang_buttons = {}

        for i, lang_code in enumerate(popular):
            flag = LANG_FLAGS.get(lang_code, "🏳️")
            name = LANGUAGES.get(lang_code, lang_code)
            btn = QPushButton(f"{flag}\n{name}")
            btn.setFixedSize(130, 64)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setProperty("lang_code", lang_code)
            btn.clicked.connect(lambda checked, lc=lang_code: self._select_lang(lc))
            self._lang_buttons[lang_code] = btn

            row, col = i // 3, i % 3
            grid.addWidget(btn, row, col)

        self._step_layout.addLayout(grid)
        self._update_lang_styles()
        self._step_layout.addStretch()

    def _select_lang(self, lang_code: str):
        self._selected_lang = lang_code
        self._update_lang_styles()

    def _update_lang_styles(self):
        accent = self._t.get("accent", "#0A84FF")
        s2 = self._t.get("surface_2", "#141416")
        fg = self._t.get("text_primary", "#F2F2F7")
        fg3 = self._t.get("text_tertiary", "#636366")
        bd = self._t.get("border_default", "#2C2C2E")

        for code, btn in self._lang_buttons.items():
            is_sel = code == self._selected_lang
            if is_sel:
                btn.setStyleSheet(
                    f"QPushButton {{ background: {accent}; color: white;"
                    f"border: 2px solid {accent}; border-radius: {RADIUS['md']}px;"
                    f"font-weight: 700; font-size: {TYPO['sm']}px;"
                    f"font-family: {FONT_FALLBACK}; }}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton {{ background: {s2}; color: {fg};"
                    f"border: 1px solid {bd}; border-radius: {RADIUS['md']}px;"
                    f"font-size: {TYPO['sm']}px;"
                    f"font-family: {FONT_FALLBACK}; }}"
                    f"QPushButton:hover {{ border-color: {accent}; }}"
                )

    def _build_theme_step(self):
        """Step 2: Theme selection."""
        fg = self._t.get("text_primary", "#F2F2F7")
        fg2 = self._t.get("text_secondary", "#AEAEB2")
        accent = self._t.get("accent", "#0A84FF")
        s2 = self._t.get("surface_2", "#141416")
        bd = self._t.get("border_default", "#2C2C2E")

        emoji = QLabel("🎨")
        emoji.setAlignment(Qt.AlignCenter)
        emoji.setStyleSheet(f"font-size: 48px; border: none;")
        self._step_layout.addWidget(emoji)

        title = QLabel("Temani Seç")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['xl']}px; font-weight: 700;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self._step_layout.addWidget(title)

        subtitle = QLabel("Gözüne en uygun temayı seç. İstediğin zaman değiştirebilirsin.")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(
            f"color: {fg2}; font-size: {TYPO['sm']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self._step_layout.addWidget(subtitle)

        self._step_layout.addSpacing(SPACE["lg"])

        # Theme grid (3 columns)
        grid = QGridLayout()
        grid.setSpacing(SPACE["md"])

        self._theme_buttons = {}
        all_themes = THEME_ORDER + ["auto"]

        for i, key in enumerate(all_themes):
            if key == "auto":
                icon_txt = "🔄"
                name = "Otomatik"
                swatch_bg = s2
                swatch_accent = accent
            else:
                theme = TOKEN_THEMES[key]
                icon_txt = theme["icon"]
                name = theme["name"]
                swatch_bg = theme.get("surface_0", "#000")
                swatch_accent = theme.get("accent", "#0A84FF")

            btn = QPushButton(f"{icon_txt}\n{name}")
            btn.setFixedSize(130, 72)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda checked, k=key: self._select_theme(k))
            self._theme_buttons[key] = btn

            row, col = i // 3, i % 3
            grid.addWidget(btn, row, col)

        self._step_layout.addLayout(grid)
        self._update_theme_styles()
        self._step_layout.addStretch()

    def _select_theme(self, key: str):
        self._selected_theme = key
        self._update_theme_styles()

    def _update_theme_styles(self):
        accent = self._t.get("accent", "#0A84FF")
        s2 = self._t.get("surface_2", "#141416")
        fg = self._t.get("text_primary", "#F2F2F7")
        bd = self._t.get("border_default", "#2C2C2E")

        for key, btn in self._theme_buttons.items():
            is_sel = key == self._selected_theme
            if key == "auto":
                swatch_bg = s2
            else:
                swatch_bg = TOKEN_THEMES[key].get("surface_0", "#000")

            if is_sel:
                btn.setStyleSheet(
                    f"QPushButton {{ background: {swatch_bg}; color: white;"
                    f"border: 3px solid {accent}; border-radius: {RADIUS['md']}px;"
                    f"font-weight: 700; font-size: {TYPO['sm']}px;"
                    f"font-family: {FONT_FALLBACK}; }}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton {{ background: {swatch_bg}; color: {fg};"
                    f"border: 1px solid {bd}; border-radius: {RADIUS['md']}px;"
                    f"font-size: {TYPO['sm']}px;"
                    f"font-family: {FONT_FALLBACK}; }}"
                    f"QPushButton:hover {{ border-color: {accent}; border-width: 2px; }}"
                )

    def _build_tutorial_step(self):
        """Step 3: How to use tutorial."""
        fg = self._t.get("text_primary", "#F2F2F7")
        fg2 = self._t.get("text_secondary", "#AEAEB2")
        fg3 = self._t.get("text_tertiary", fg2)
        accent = self._t.get("accent", "#0A84FF")
        s2 = self._t.get("surface_2", "#141416")
        bd = self._t.get("border_default", "#2C2C2E")
        success = self._t.get("success", "#30D158")

        emoji = QLabel("🚀")
        emoji.setAlignment(Qt.AlignCenter)
        emoji.setStyleSheet(f"font-size: 56px; border: none;")
        self._step_layout.addWidget(emoji)

        title = QLabel("Hazırsın!")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['2xl']}px; font-weight: 800;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self._step_layout.addWidget(title)

        self._step_layout.addSpacing(SPACE["xl"])

        # Tutorial steps
        steps = [
            ("1️⃣", "Metin Seç", "Herhangi bir yerde metin seç — çeviri balonu belirir."),
            ("2️⃣", "Çevir", "Balona tıkla — çeviri anında gösterilir."),
            ("3️⃣", "Kaydet", "Beğendiğin kelimeleri defterine kaydet ve tekrar et."),
        ]

        for icon, step_title, desc in steps:
            step_widget = QWidget()
            step_widget.setStyleSheet(
                f"background: {s2}; border-radius: {RADIUS['md']}px;"
                f"border: 1px solid {bd};"
            )
            step_lay = QHBoxLayout(step_widget)
            step_lay.setContentsMargins(SPACE['lg'], SPACE['md'], SPACE['lg'], SPACE['md'])
            step_lay.setSpacing(SPACE['lg'])

            icon_lbl = QLabel(icon)
            icon_lbl.setStyleSheet(f"font-size: {TYPO['2xl']}px; border: none; background: transparent;")
            icon_lbl.setFixedWidth(36)
            step_lay.addWidget(icon_lbl)

            text_lay = QVBoxLayout()
            text_lay.setSpacing(2)
            t_lbl = QLabel(step_title)
            t_lbl.setStyleSheet(
                f"color: {fg}; font-weight: 700; font-size: {TYPO['md']}px;"
                f"font-family: {FONT_FALLBACK}; border: none; background: transparent;"
            )
            d_lbl = QLabel(desc)
            d_lbl.setStyleSheet(
                f"color: {fg2}; font-size: {TYPO['sm']}px;"
                f"font-family: {FONT_FALLBACK}; border: none; background: transparent;"
            )
            d_lbl.setWordWrap(True)
            text_lay.addWidget(t_lbl)
            text_lay.addWidget(d_lbl)
            step_lay.addLayout(text_lay, 1)

            self._step_layout.addWidget(step_widget)

        self._step_layout.addSpacing(SPACE["md"])

        # Hotkey chips
        chip_row = QHBoxLayout()
        chip_row.setSpacing(SPACE["md"])
        chip_row.addStretch()

        chip_style = (
            f"background: {s2}; color: {fg3}; border: 1px solid {bd};"
            f"border-radius: {RADIUS['xs']}px; padding: 4px 10px;"
            f"font-size: {TYPO['xs']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK};"
        )

        for shortcut, name in [("Ctrl+Shift+N", "Defter"), ("Ctrl+Shift+S", "Ayarlar")]:
            chip = QLabel(f"⌨ {shortcut}: {name}")
            chip.setStyleSheet(chip_style)
            chip_row.addWidget(chip)

        chip_row.addStretch()
        self._step_layout.addLayout(chip_row)

        self._step_layout.addStretch()

    def _go_next(self):
        if self._step < self._total_steps - 1:
            self._build_step(self._step + 1)
        else:
            self._finish()

    def _go_back(self):
        if self._step > 0:
            self._build_step(self._step - 1)

    def _finish(self):
        """Save selections and close."""
        self._cfg.save(
            lang=self._selected_lang,
            theme=self._selected_theme,
        )
        # Mark onboarding as done
        self._cfg._c["onboarding_done"] = True
        self._cfg._persist()

        self.onboarding_complete.emit()
        self.fade_close()
