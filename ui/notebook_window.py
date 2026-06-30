"""
Notebook Window — premium card design with delete, notes, tags, sorting, audio.

Features:
 - Word count header
 - Tag chips (POS badges)
 - Delete with confirmation
 - Inline note editing
 - Sort by: A-Z, Z-A, Date, Language
 - Hover effects on cards
 - Empty state illustration
 - Audio playback per word
"""
import datetime
import csv
import json

from PySide6.QtWidgets import (
    QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QScrollArea, QWidget,
    QFileDialog, QMessageBox, QFrame, QTextEdit,
    QGridLayout,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, FONT_FAMILY, FONT_FALLBACK
from ui.toast import show_toast
from infra.config import UILANG, LANG_FLAGS, POS_TR, POS_ICONS


def _relative_date(date_str: str, ui_lang: str = "tr") -> str:
    """Convert date string to relative time."""
    try:
        dt = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M")
        now = datetime.datetime.now()
        diff = (now - dt).days
        if diff == 0:
            if ui_lang == "tr":
                return "Bugün"
            return "Today"
        elif diff == 1:
            return "Dün" if ui_lang == "tr" else "Yesterday"
        elif diff < 7:
            return f"{diff} gün önce" if ui_lang == "tr" else f"{diff} days ago"
        elif diff < 30:
            w = diff // 7
            return f"{w} hafta önce" if ui_lang == "tr" else f"{w} weeks ago"
        else:
            return date_str
    except Exception:
        return date_str


class _WordCard(QWidget):
    """Single word card with premium hover effect."""

    def __init__(self, entry: dict, index: int, t: dict, lng: dict,
                 notebook, ui_lang: str, audio_service=None, parent_win=None):
        super().__init__()
        self._entry = entry
        self._index = index
        self._t = t
        self._nb = notebook
        self._audio = audio_service
        self._parent_win = parent_win
        self._hovered = False

        s1 = t.get("surface_1", t.get("bg2", "#0A0A0C"))
        s2 = t.get("surface_2", s1)
        bd = t.get("border_default", t.get("brd", "#2C2C2E"))
        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")

        self.setStyleSheet(
            f"QWidget {{ background: {s1}; border-radius: {RADIUS['md']}px;"
            f"border: 1px solid {bd}; }}"
        )

        cl = QVBoxLayout(self)
        cl.setContentsMargins(SPACE["xl"], SPACE["lg"], SPACE["xl"], SPACE["lg"])
        cl.setSpacing(SPACE["xs"])

        # Row 1: Word only (clean header)
        r1 = QHBoxLayout()
        r1.setSpacing(SPACE["md"])

        # POS indicator
        tags = entry.get("tags", [])
        pos_txt = "Word"
        if tags:
            for pos_key in POS_ICONS.keys():
                if POS_TR.get(pos_key, pos_key) in tags or pos_key in tags:
                    pos_txt = POS_TR.get(pos_key, pos_key).capitalize()
                    break

        word_lbl = QLabel(f"<b>{entry['original']}</b>")
        word_lbl.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['lg']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        word_lbl.setWordWrap(True)
        r1.addWidget(word_lbl, 1)
        cl.addLayout(r1)

        # Row 2: Translation
        trans_lbl = QLabel(entry["translated"])
        trans_lbl.setStyleSheet(
            f"color: {accent}; font-size: {TYPO['md']}px;"
            f"font-weight: 600; font-family: {FONT_FALLBACK}; border: none;"
        )
        trans_lbl.setWordWrap(True)
        cl.addWidget(trans_lbl)

        # Row 3: Tags + level + language + date
        meta = QHBoxLayout()
        meta.setSpacing(SPACE["sm"])

        # Only the tags
        valid_tags = [tg for tg in tags if len(tg) > 2 and tg not in ('tr', 'en', 'de')]
        for tag in valid_tags[:2]:
            chip = QLabel(f" {tag.capitalize()} ")
            chip.setStyleSheet(
                f"background: {t.get('accent_subtle', '#0A84FF1F')};"
                f"color: {accent}; font-size: {TYPO['2xs']}px;"
                f"border-radius: {RADIUS['xs']}px; padding: 1px 4px;"
                f"font-weight: 600; border: none;"
            )
            meta.addWidget(chip)

        meta.addStretch()

        # Relative date
        rel_date = _relative_date(entry.get("date", ""), ui_lang)
        date_lbl = QLabel(rel_date)
        date_lbl.setStyleSheet(
            f"color: {fg3}; font-size: {TYPO['2xs']}px; border: none;"
        )
        meta.addWidget(date_lbl)
        cl.addLayout(meta)

        # Row 4: Note display (if exists)
        note = entry.get("notes", "")
        if note:
            note_lbl = QLabel(note)
            note_lbl.setStyleSheet(
                f"color: {fg2}; font-size: {TYPO['xs']}px;"
                f"font-style: italic; border: none; padding-top: 4px;"
            )
            note_lbl.setWordWrap(True)
            cl.addWidget(note_lbl)

        # ── Row 5: Action buttons — labeled chip style ─────────────────
        s3 = t.get("surface_3", t.get("bg2", "#1C1C1E"))
        error_col = t.get("error", "#FF453A")
        action_chip_style = (
            f"QPushButton {{ background: {s2}; color: {fg3};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"font-size: {TYPO['2xs']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK}; padding: 4px 10px; }}"
            f"QPushButton:hover {{ background: {s3}; color: {accent};"
            f"border-color: {accent}; }}"
        )
        del_chip_style = (
            f"QPushButton {{ background: {s2}; color: {fg3};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"font-size: {TYPO['2xs']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK}; padding: 4px 10px; }}"
            f"QPushButton:hover {{ background: {t.get('error_subtle', '#FF453A1F')};"
            f"color: {error_col}; border-color: {error_col}; }}"
        )

        action_row = QHBoxLayout()
        action_row.setSpacing(SPACE["sm"])

        from ui.icons import get_icon
        
        # Audio chip
        if self._audio:
            listen_txt = lng.get("listen", "Dinle")
            snd_btn = QPushButton(f" {listen_txt}")
            snd_btn.setIcon(get_icon("play", fg3))
            snd_btn.setFixedHeight(30)
            snd_btn.setCursor(Qt.PointingHandCursor)
            snd_btn.setStyleSheet(action_chip_style)
            snd_btn.clicked.connect(lambda: self._audio.play(entry['original'], entry.get('dict_data', {})))
            action_row.addWidget(snd_btn)

        # Note chip (only if no note yet)
        self._cl = cl
        self._note_btn = None
        if not note:
            self._note_btn = QPushButton(f" {lng['add_note']}")
            self._note_btn.setIcon(get_icon("edit", fg3))
            self._note_btn.setFixedHeight(30)
            self._note_btn.setCursor(Qt.PointingHandCursor)
            self._note_btn.setStyleSheet(action_chip_style)
            self._note_btn.clicked.connect(lambda: self._add_note(index))
            action_row.addWidget(self._note_btn)

        # Delete chip
        del_txt = lng.get("delete", "Sil")
        del_btn = QPushButton(f" {del_txt}")
        del_btn.setIcon(get_icon("trash", fg3))
        del_btn.setFixedHeight(30)
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setStyleSheet(del_chip_style)
        del_btn.clicked.connect(lambda: self._delete(index))
        action_row.addWidget(del_btn)

        action_row.addStretch()
        cl.addLayout(action_row)

    def _delete(self, idx: int):
        entry = self._entry
        from services.discord_logger import telemetry
        telemetry.log_word_deleted(entry.get('original', ''), entry.get('lang', ''))
        self._nb.remove(idx)
        if self._parent_win:
            self._parent_win._build()

    def _add_note(self, idx: int):
        from PySide6.QtWidgets import QLineEdit
        self._note_edit = QLineEdit()
        self._note_edit.setPlaceholderText("Notunuzu yazın ve Enter'a basın...")
        s3 = self._t.get("surface_3", "#1C1C1E")
        bg_color = getattr(self, "s1", s3) # fallback
        bd_accent = self._t.get("accent", "#0A84FF")
        fg = self._t.get("text_primary", "#FFF")
        
        self._note_edit.setStyleSheet(
            f"QLineEdit {{ background: {s3}; color: {fg};"
            f"border: 1px solid {bd_accent}; border-radius: 4px;"
            f"padding: 4px 8px; font-size: {TYPO['xs']}px; margin-top: 4px; }}"
        )
        self._note_edit.returnPressed.connect(lambda: self._save_inline_note(idx))
        
        # Replace the button with the lineedit
        self._cl.replaceWidget(self._note_btn, self._note_edit)
        self._note_btn.hide()
        self._note_edit.setFocus()

    def _save_inline_note(self, idx: int):
        text = self._note_edit.text().strip()
        if text:
            self._nb.set_note(idx, text)
        if self._parent_win:
            self._parent_win._build()

    def enterEvent(self, e):
        self._hovered = True
        bd_accent = self._t.get("border_accent", self._t.get("accent", "#0A84FF"))
        s2 = self._t.get("surface_2", self._t.get("bg2", "#141416"))
        self.setStyleSheet(
            f"QWidget {{ background: {s2}; border-radius: {RADIUS['md']}px;"
            f"border: 1px solid {bd_accent}; }}"
        )
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        s1 = self._t.get("surface_1", self._t.get("bg2", "#0A0A0C"))
        bd = self._t.get("border_default", self._t.get("brd", "#2C2C2E"))
        self.setStyleSheet(
            f"QWidget {{ background: {s1}; border-radius: {RADIUS['md']}px;"
            f"border: 1px solid {bd}; }}"
        )
        super().leaveEvent(e)


class _GridCard(QWidget):
    """Compact grid card for kanban-style view."""

    def __init__(self, entry: dict, index: int, t: dict, lng: dict,
                 notebook, ui_lang: str, audio_service=None, parent_win=None):
        super().__init__()
        self._entry = entry
        self._index = index
        self._t = t
        self._nb = notebook
        self._audio = audio_service
        self._parent_win = parent_win
        self._hovered = False

        s1 = t.get("surface_1", t.get("bg2", "#0A0A0C"))
        s2 = t.get("surface_2", s1)
        s3 = t.get("surface_3", s2)
        bd = t.get("border_default", t.get("brd", "#2C2C2E"))
        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")

        self.setFixedHeight(140)
        self.setStyleSheet(
            f"QWidget {{ background: {s1}; border-radius: {RADIUS['md']}px;"
            f"border: 1px solid {bd}; }}"
        )

        cl = QVBoxLayout(self)
        cl.setContentsMargins(SPACE['lg'], SPACE['md'], SPACE['lg'], SPACE['md'])
        cl.setSpacing(SPACE['xs'])

        # POS indicator + Word
        tags = entry.get("tags", [])
        
        word_lbl = QLabel(f"<b>{entry['original'][:20]}</b>")
        word_lbl.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['md']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        cl.addWidget(word_lbl)

        # Translation
        trans_lbl = QLabel(entry['translated'][:30])
        trans_lbl.setStyleSheet(
            f"color: {accent}; font-size: {TYPO['sm']}px;"
            f"font-weight: 600; font-family: {FONT_FALLBACK}; border: none;"
        )
        trans_lbl.setWordWrap(True)
        cl.addWidget(trans_lbl)

        cl.addStretch()

        # Meta: date
        meta = QHBoxLayout()
        meta.setSpacing(SPACE['xs'])
        meta.addStretch()
        rel_date = _relative_date(entry.get('date', ''), ui_lang)
        date_lbl = QLabel(rel_date)
        date_lbl.setStyleSheet(f"color: {fg3}; font-size: {TYPO['2xs']}px; border: none;")
        meta.addWidget(date_lbl)
        cl.addLayout(meta)

        # Action buttons — visible on hover
        error_col = t.get('error', '#FF453A')
        action_chip_style = (
            f"QPushButton {{ background: {s2}; color: {fg3};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['xs']}px;"
            f"font-size: {TYPO['2xs']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK}; padding: 2px 6px; }}"
            f"QPushButton:hover {{ background: {s3}; color: {accent};"
            f"border-color: {accent}; }}"
        )
        del_chip_style = (
            f"QPushButton {{ background: {s2}; color: {fg3};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['xs']}px;"
            f"font-size: {TYPO['2xs']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK}; padding: 2px 6px; }}"
            f"QPushButton:hover {{ background: {t.get('error_subtle', '#FF453A1F')};"
            f"color: {error_col}; border-color: {error_col}; }}"
        )

        self._action_row = QHBoxLayout()
        self._action_row.setSpacing(SPACE['xs'])

        if self._audio:
            snd = QPushButton("\ud83d\udd0a")
            snd.setFixedSize(26, 22)
            snd.setCursor(Qt.PointingHandCursor)
            snd.setStyleSheet(action_chip_style)
            snd.clicked.connect(lambda: self._audio.play(entry['original'], entry.get('dict_data', {})))
            self._action_row.addWidget(snd)

        del_btn = QPushButton("\ud83d\uddd1\ufe0f")
        del_btn.setFixedSize(26, 22)
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.setStyleSheet(del_chip_style)
        del_btn.clicked.connect(lambda: self._delete(index))
        self._action_row.addWidget(del_btn)

        self._action_row.addStretch()

        self._action_widget = QWidget()
        self._action_widget.setLayout(self._action_row)
        self._action_widget.setStyleSheet("background: transparent; border: none;")
        self._action_widget.hide()
        cl.addWidget(self._action_widget)

    def _delete(self, idx: int):
        entry = self._entry
        from services.discord_logger import telemetry
        telemetry.log_word_deleted(entry.get('original', ''), entry.get('lang', ''))
        self._nb.remove(idx)
        if self._parent_win:
            self._parent_win._build()

    def enterEvent(self, e):
        self._hovered = True
        self._action_widget.show()
        bd_accent = self._t.get('border_accent', self._t.get('accent', '#0A84FF'))
        s2 = self._t.get('surface_2', self._t.get('bg2', '#141416'))
        self.setStyleSheet(
            f"QWidget {{ background: {s2}; border-radius: {RADIUS['md']}px;"
            f"border: 1px solid {bd_accent}; }}"
        )
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self._action_widget.hide()
        s1 = self._t.get('surface_1', self._t.get('bg2', '#0A0A0C'))
        bd = self._t.get('border_default', self._t.get('brd', '#2C2C2E'))
        self.setStyleSheet(
            f"QWidget {{ background: {s1}; border-radius: {RADIUS['md']}px;"
            f"border: 1px solid {bd}; }}"
        )
        super().leaveEvent(e)


class NotebookWin(EliteWin):
    def __init__(self, notebook, cfg, audio_service=None):
        t = cfg.theme
        lng = UILANG[cfg.ui_lang]
        super().__init__(t, 560, 680, lng["notebook"], pin=True)
        self._nb = notebook
        self._audio = audio_service
        self._t = t
        self._lng = lng
        self._ui_lang = cfg.ui_lang
        self._view_mode = "list"  # "list" or "grid"
        self._current_page = 0
        self._items_per_page = 50

        from services.discord_logger import telemetry
        telemetry.log_feature_open("Notebook")

        self._apply_base_styling()

    def _apply_base_styling(self):
        t = self._t
        lng = self._lng   # ← Fix: _apply_base_styling kendi scope'unda lng yoktu
        fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
        fg2 = t.get("text_secondary", t.get("fg2", "#AEAEB2"))
        fg3 = t.get("text_tertiary", fg2)
        accent = t.get("accent", "#0A84FF")
        s2 = t.get("surface_2", t.get("bg2", "#141416"))
        bd = t.get("border_default", t.get("brd", "#2C2C2E"))

        combo_style = (
            f"QComboBox {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"padding: {SPACE['xs']}px {SPACE['md']}px;"
            f"font-family: {FONT_FALLBACK}; font-size: {TYPO['sm']}px; }}"
            f"QComboBox:hover {{ border-color: {accent}; }}"
            f"QComboBox::drop-down {{ border: none; width: 20px; }}"
        )

        # ── Word count header ─────────────────────────────────────────────
        count = len(self._nb.items)
        self.count_lbl = QLabel(f"{count} {lng['words_count']}")
        self.count_lbl.setStyleSheet(
            f"color: {fg2}; font-size: {TYPO['sm']}px;"
            f"font-family: {FONT_FALLBACK}; border: none;"
        )
        self.body.addWidget(self.count_lbl)

        # ── Filter row ────────────────────────────────────────────────────
        fh = QHBoxLayout()
        fh.setSpacing(SPACE["sm"])

        self.df = QComboBox()
        
        df_all = "Tüm Zamanlar" if lng.get("today") == "Bugün" else "All Time"
        lf_all = "Tüm Diller" if lng.get("today") == "Bugün" else "All Languages"
        
        self.df.addItems([
            df_all,
            f"{lng['today']}",
            f"{lng['yesterday']}",
            f"{lng['this_week']}",
        ])
        self.df.setStyleSheet(combo_style)

        self.lf = QComboBox()
        self.lf.addItem(lf_all, "all")
        for lang in sorted({it.get("lang", "en") for it in self._nb.items}):
            self.lf.addItem(f"{lang.upper()}", lang)
        self.lf.setStyleSheet(combo_style)

        # Sort combo
        self.sf = QComboBox()
        self.sf.addItems([
            f"{lng['sort_date']}",
            f"{lng['sort_az']}",
            f"{lng['sort_za']}",
            f"{lng['sort_lang']}",
        ])
        self.sf.setStyleSheet(combo_style)

        self.df.currentIndexChanged.connect(self._on_filter_changed)
        self.lf.currentIndexChanged.connect(self._on_filter_changed)
        self.sf.currentIndexChanged.connect(self._on_filter_changed)

        fh.addWidget(self.df)
        fh.addWidget(self.lf)
        fh.addWidget(self.sf)

        from ui.icons import get_icon
        # View toggle (list / grid)
        self._view_btn = QPushButton()
        self._view_btn.setIcon(get_icon("layers", fg2))
        self._view_btn.setFixedSize(34, 30)
        self._view_btn.setCursor(Qt.PointingHandCursor)
        self._view_btn.setToolTip("Liste / Grid")
        self._view_btn.setStyleSheet(
            f"QPushButton {{ background: {s2};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px; }}"
            f"QPushButton:hover {{ border-color: {accent}; }}"
        )
        self._view_btn.clicked.connect(self._toggle_view)
        fh.addWidget(self._view_btn)

        self.body.addLayout(fh)

        # ── Search ────────────────────────────────────────────────────────
        self.sch = QLineEdit()
        self.sch.setPlaceholderText(lng["search"])
        self.sch.setStyleSheet(
            f"QLineEdit {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"padding: {SPACE['md']}px {SPACE['lg']}px;"
            f"font-family: {FONT_FALLBACK}; }}"
            f"QLineEdit:focus {{ border-color: {accent}; }}"
        )
        
        # Debounce timer for search
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)
        self._search_timer.timeout.connect(self._on_filter_changed)
        
        self.sch.textChanged.connect(self._search_timer.start)
        self.body.addWidget(self.sch)

        # ── Scroll area ───────────────────────────────────────────────────
        self.sa = QScrollArea()
        self.sw = QWidget()
        self.sl = QVBoxLayout(self.sw)
        self.sl.setSpacing(SPACE["md"])
        self.sl.setContentsMargins(0, 0, 0, 0)
        self.sa.setWidgetResizable(True)
        self.sa.setWidget(self.sw)
        self.sa.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.body.addWidget(self.sa)

        # ── Export / Import row ────────────────────────────────────────────
        exp_row = QHBoxLayout()
        exp_row.setSpacing(SPACE["md"])

        from ui.icons import get_icon
        
        imp = QPushButton(f" {lng['import']}")
        imp.setIcon(get_icon("download", fg))
        imp.setFixedHeight(34)
        imp.setCursor(Qt.PointingHandCursor)
        imp.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"font-family: {FONT_FALLBACK}; font-size: {TYPO['sm']}px; padding: 0 10px; }}"
            f"QPushButton:hover {{ border-color: {accent}; }}"
        )
        imp.clicked.connect(self._import)

        exp = QPushButton(f" {lng['export']}")
        exp.setIcon(get_icon("upload", fg))
        exp.setFixedHeight(34)
        exp.setCursor(Qt.PointingHandCursor)
        exp.setStyleSheet(
            f"QPushButton {{ background: {s2}; color: {fg};"
            f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
            f"font-family: {FONT_FALLBACK}; font-size: {TYPO['sm']}px; padding: 0 10px; }}"
            f"QPushButton:hover {{ border-color: {accent}; }}"
        )
        exp.clicked.connect(self._export)

        exp_row.addStretch()
        exp_row.addWidget(imp)
        exp_row.addWidget(exp)
        self.body.addLayout(exp_row)

        self._build()

    def _toggle_view(self):
        """Toggle between list and grid view modes."""
        from ui.icons import get_icon
        fg2 = self._t.get("text_secondary", self._t.get("fg2", "#AEAEB2"))
        
        if self._view_mode == "list":
            self._view_mode = "grid"
            self._view_btn.setText("")
            self._view_btn.setIcon(get_icon("dashboard", fg2))
            self._view_btn.setToolTip("Grid → Liste")
        else:
            self._view_mode = "list"
            self._view_btn.setText("")
            self._view_btn.setIcon(get_icon("layers", fg2))
            self._view_btn.setToolTip("Liste → Grid")
        self._on_filter_changed()

    def _on_filter_changed(self):
        self._current_page = 0
        self._build()

    def _prev_page(self):
        if self._current_page > 0:
            self._current_page -= 1
            self._build()
            self.sa.verticalScrollBar().setValue(0)

    def _next_page(self):
        self._current_page += 1
        self._build()
        self.sa.verticalScrollBar().setValue(0)

    def refresh_theme(self, t: dict):
        """Live theme refresh for all cards and inputs."""
        super().refresh_theme(t)
        self._t = t
        self._lng = UILANG[self._ui_lang]
        # Clear all existing body widgets before rebuilding to prevent duplicates
        while self.body.count():
            item = self.body.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # Recursively clear nested layouts
                def _clear_layout(layout):
                    while layout.count():
                        child = layout.takeAt(0)
                        if child.widget():
                            child.widget().deleteLater()
                        elif child.layout():
                            _clear_layout(child.layout())
                _clear_layout(item.layout())
        self._apply_base_styling()

    def _build(self):
        # Clear
        while self.sl.count():
            item = self.sl.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        q = self.sch.text().lower()
        df = self.df.currentIndex()
        lf = self.lf.currentData()
        sf = self.sf.currentIndex()
        now = datetime.datetime.now()

        # Filter
        filtered = []
        for i, entry in enumerate(self._nb.items):
            if q and q not in entry["original"].lower() and q not in entry["translated"].lower():
                continue
            if lf != "all" and entry.get("lang") != lf:
                continue
            try:
                date = datetime.datetime.strptime(entry["date"], "%Y-%m-%d %H:%M")
                diff = (now - date).days
                if df == 1 and diff > 0:
                    continue
                if df == 2 and diff != 1:
                    continue
                if df == 3 and diff > 7:
                    continue
            except Exception:
                pass
            filtered.append((i, entry))

        # Sort
        if sf == 1:  # A-Z
            filtered.sort(key=lambda x: x[1]["original"].lower())
        elif sf == 2:  # Z-A
            filtered.sort(key=lambda x: x[1]["original"].lower(), reverse=True)
        elif sf == 3:  # Language
            filtered.sort(key=lambda x: x[1].get("lang", ""))

        # Update count
        self.count_lbl.setText(
            f"📚 {len(filtered)} / {len(self._nb.items)} {self._lng['words_count']}"
        )

        total_pages = max(1, (len(filtered) + self._items_per_page - 1) // self._items_per_page)
        if self._current_page >= total_pages:
            self._current_page = max(0, total_pages - 1)
            
        start_idx = self._current_page * self._items_per_page
        end_idx = start_idx + self._items_per_page
        page_items = filtered[start_idx:end_idx]

        if not filtered:
            # Empty state
            empty = QLabel(
                f"<div style='text-align:center; padding: 40px 0;'>"
                f"<span style='font-size: 48px;'>\ud83d\udcd6</span><br><br>"
                f"<b>{self._lng['no_words']}</b><br>"
                f"<span style='color:{self._t.get('text_tertiary', '#636366')};'>"
                f"{self._lng['no_words_desc']}</span></div>"
            )
            fg = self._t.get("text_primary", self._t.get("fg", "#F2F2F7"))
            empty.setStyleSheet(
                f"color: {fg}; font-size: {TYPO['md']}px;"
                f"font-family: {FONT_FALLBACK}; border: none;"
            )
            empty.setAlignment(Qt.AlignCenter)
            self.sl.addWidget(empty)
        elif self._view_mode == "grid":
            # Grid layout: 2 columns
            grid = QGridLayout()
            grid.setSpacing(SPACE['md'])
            for idx, (orig_idx, entry) in enumerate(page_items):
                card = _GridCard(
                    entry, orig_idx, self._t, self._lng,
                    self._nb, self._ui_lang, audio_service=self._audio, parent_win=self,
                )
                row_pos = idx // 2
                col_pos = idx % 2
                grid.addWidget(card, row_pos, col_pos)
            
            grid_widget = QWidget()
            grid_widget.setLayout(grid)
            grid_widget.setStyleSheet("background: transparent; border: none;")
            self.sl.addWidget(grid_widget)
        else:
            for orig_idx, entry in page_items:
                card = _WordCard(
                    entry, orig_idx, self._t, self._lng,
                    self._nb, self._ui_lang, audio_service=self._audio, parent_win=self,
                )
                self.sl.addWidget(card)
        
        # Pagination Controls
        if total_pages > 1:
            pag_row = QHBoxLayout()
            pag_row.addStretch()
            
            s2 = self._t.get("surface_2", "#141416")
            bd = self._t.get("border_default", "#2C2C2E")
            fg = self._t.get("text_primary", "#F2F2F7")
            accent = self._t.get("accent", "#0A84FF")
            
            btn_style = (
                f"QPushButton {{ background: {s2}; color: {fg};"
                f"border: 1px solid {bd}; border-radius: {RADIUS['sm']}px;"
                f"font-family: {FONT_FALLBACK}; font-size: {TYPO['md']}px; font-weight: bold; }}"
                f"QPushButton:hover {{ border-color: {accent}; color: {accent}; }}"
                f"QPushButton:disabled {{ opacity: 0.5; }}"
            )
            
            btn_prev = QPushButton("<")
            btn_prev.setFixedSize(32, 32)
            btn_prev.setStyleSheet(btn_style)
            btn_prev.setEnabled(self._current_page > 0)
            btn_prev.clicked.connect(self._prev_page)
            
            lbl_page = QLabel(f" {self._current_page + 1} / {total_pages} ")
            lbl_page.setStyleSheet(f"color: {fg}; font-size: {TYPO['sm']}px; font-weight: bold;")
            
            btn_next = QPushButton(">")
            btn_next.setFixedSize(32, 32)
            btn_next.setStyleSheet(btn_style)
            btn_next.setEnabled(self._current_page < total_pages - 1)
            btn_next.clicked.connect(self._next_page)
            
            pag_row.addWidget(btn_prev)
            pag_row.addWidget(lbl_page)
            pag_row.addWidget(btn_next)
            pag_row.addStretch()
            
            pag_widget = QWidget()
            pag_widget.setLayout(pag_row)
            self.sl.addWidget(pag_widget)

        self.sl.addStretch()

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Dışa Aktar / Export", "StudySupporter_Notebook", "CSV Excel Uyumlu (*.csv);;TSV Tab-Separated (*.tsv)"
        )
        if path:
            try:
                # Use tab separator for .tsv, semicolon for .csv (better for TR excel)
                delim = "\t" if path.endswith(".tsv") else ";"
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    w = csv.writer(f, delimiter=delim)
                    w.writerow(["Orijinal", "Çeviri", "Dil", "Etiketler", "Not", "Tarih"])
                    for it in self._nb.items:
                        # Prevent Excel row breakage by replacing newlines with spaces
                        orig = str(it.get("original", "")).replace("\n", " ").replace("\r", "")
                        trans = str(it.get("translated", "")).replace("\n", " ").replace("\r", "")
                        notes = str(it.get("notes", "")).replace("\n", " ").replace("\r", "")
                        tags = ", ".join(it.get("tags", []))
                        w.writerow([orig, trans, it.get("lang", "").upper(), tags, notes, it.get("date", "")])
                show_toast("✓ Defter başarıyla dışa aktarıldı.", self._t, "✅", "success")
                from services.discord_logger import telemetry
                telemetry.log_notebook_action("Export", len(self._nb.items))
            except Exception as e:
                show_toast(f"Hata: {e}", self._t, "⚠️", "error")

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "İçe Aktar / Import", "",
            "CSV (*.csv);;TSV (*.tsv);;JSON (*.json)"
        )
        if not path:
            return
        try:
            imported = 0
            if path.endswith(".json"):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data:
                    if isinstance(item, dict) and "original" in item and "translated" in item:
                        added = self._nb.add(
                            item["original"], item["translated"],
                            item.get("lang", "en"), None
                        )
                        if added:
                            imported += 1
            else:
                delim = "\t" if path.endswith(".tsv") else ";"
                with open(path, "r", encoding="utf-8-sig") as f:
                    reader = csv.reader(f, delimiter=delim)
                    header = next(reader, None)  # skip header
                    for row in reader:
                        if len(row) >= 2:
                            orig, trans = row[0].strip(), row[1].strip()
                            lang = row[2].strip().lower() if len(row) > 2 else "en"
                            if orig and trans:
                                added = self._nb.add(orig, trans, lang, None)
                                if added:
                                    imported += 1
            self._build()
            show_toast(f"✓ {imported} kelime içe aktarıldı.", self._t, "📥", "success")
            from services.discord_logger import telemetry
            telemetry.log_notebook_action("Import", imported)
        except Exception as e:
            show_toast(f"Import hatası: {e}", self._t, "⚠️", "error")
