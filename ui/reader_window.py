import os
import string
import json
from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget,
    QFileDialog, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
    QGraphicsRectItem, QListWidget, QListWidgetItem, QStackedWidget,
    QSplitter, QTabWidget, QTextBrowser, QButtonGroup
)
from PySide6.QtCore import Qt, Signal, QRectF, QTimer, QPropertyAnimation, QEasingCurve, QRect
from PySide6.QtGui import QPixmap, QImage, QColor, QPainter, QBrush, QTextCharFormat, QTextCursor, QTextBlockFormat

from ui.base import EliteWin
from ui.design_tokens import TYPO, SPACE, RADIUS, FONT_FALLBACK
from infra.event_bus import get_bus
from infra.logger import log

# ─── COMPONENT: PdfNativeWidget ──────────────────────────────────────────────
class PdfNativeWidget(QGraphicsView):
    word_double_clicked = Signal(str, str, int, int) 

    def __init__(self, t, notebook_engine=None):
        super().__init__()
        self._t = t
        self._notebook = notebook_engine
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        
        bg = t.get("surface_0", "#000000")
        bd = t.get("border_default", "#2C2C2E")
        self.setStyleSheet(f"QGraphicsView {{ background: {bg}; border: 1px solid {bd}; border-radius: {RADIUS['md']}px; }}")

        self._pixmap_item = None
        self._current_page = None
        self._zoom = 1.0

    def set_page(self, page, zoom: float):
        import fitz
        self._current_page = page
        self._zoom = zoom
        self.scene.clear()
        
        if not page:
            return

        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix)
        
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        qpixmap = QPixmap.fromImage(img)

        self._pixmap_item = QGraphicsPixmapItem(qpixmap)
        self.scene.addItem(self._pixmap_item)
        self.setSceneRect(QRectF(qpixmap.rect()))

    def mouseDoubleClickEvent(self, event):
        if not self._current_page:
            return super().mouseDoubleClickEvent(event)

        scene_pos = self.mapToScene(event.pos())
        pdf_x = scene_pos.x() / self._zoom
        pdf_y = scene_pos.y() / self._zoom

        words = self._current_page.get_text("words")
        if not words:
            return super().mouseDoubleClickEvent(event)
            
        hit = next((w for w in words if w[0]-2 <= pdf_x <= w[2]+2 and w[1]-2 <= pdf_y <= w[3]+2), None)

        if hit:
            x0, y0, x1, y1, text, b_no, l_no, w_no = hit
            clicked_word = text.strip(string.punctuation)
            
            context = ""
            blocks = self._current_page.get_text("blocks")
            for b in blocks:
                if b[5] == b_no and b[6] == 0:
                    context = b[4].replace("\n", " ").strip()
                    break
            
            self.word_double_clicked.emit(clicked_word, context, event.pos().x(), event.pos().y())
            get_bus().reader_word_clicked.emit(clicked_word, context)
        
        super().mouseDoubleClickEvent(event)


# ─── COMPONENT: ReaderTextWidget ─────────────────────────────────────────────
class ReaderTextWidget(QTextBrowser):
    def __init__(self, t):
        super().__init__()
        self._t = t
        self.setOpenLinks(False)
        self.anchorClicked.connect(self._on_anchor_clicked)
        self.setReadOnly(True)
        self.setMouseTracking(True)
        
        bg = t.get("surface_1", "#1C1C1E")
        fg = t.get("text_primary", "#FFFFFF")
        self.setStyleSheet(f"QTextBrowser {{ background-color: {bg}; color: {fg}; font-family: Inter; font-size: 18px; line-height: 1.6; border: none; padding: 20px; }}")

        self._reveal_timer = QTimer()
        self._reveal_timer.setInterval(80)
        self._reveal_timer.timeout.connect(self._reveal_next)
        
        self._hover_timer = QTimer()
        self._hover_timer.setInterval(150)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.timeout.connect(self._apply_hover)
        self._last_hover_anchor = ""
        self._current_hover_anchor = ""

        # Focus Paragraph
        self.verticalScrollBar().valueChanged.connect(self._on_scroll)

    def load_page(self, html_content: str):
        paragraphs = html_content.split("</p>")
        self._reveal_queue = [p for p in paragraphs if p.strip()]
        self._reveal_index = 0
        self.clear()
        self._reveal_timer.start()

    def _reveal_next(self):
        if self._reveal_index >= len(self._reveal_queue):
            self._reveal_timer.stop()
            self._on_scroll() # init focus
            return
        current = self.toHtml()
        # insert at end
        self.setHtml(current + self._reveal_queue[self._reveal_index] + "</p>")
        self._reveal_index += 1

    def _on_anchor_clicked(self, url):
        parts = url.toString().split("::")
        if len(parts) >= 2:
            word = parts[1]
            get_bus().reader_word_clicked.emit(word, "")

    def mouseMoveEvent(self, event):
        anchor = self.anchorAt(event.pos())
        if anchor != self._current_hover_anchor:
            self._current_hover_anchor = anchor
            self._hover_timer.start()
        super().mouseMoveEvent(event)

    def _apply_hover(self):
        if self._last_hover_anchor == self._current_hover_anchor:
            return
        
        # Remove old underline
        if self._last_hover_anchor:
            self._set_anchor_format(self._last_hover_anchor, underline=False)
        # Apply new underline
        if self._current_hover_anchor:
            self._set_anchor_format(self._current_hover_anchor, underline=True)
            self.viewport().setCursor(Qt.PointingHandCursor)
        else:
            self.viewport().setCursor(Qt.IBeamCursor)
            
        self._last_hover_anchor = self._current_hover_anchor

    def _set_anchor_format(self, anchor_href: str, underline: bool):
        parts = anchor_href.split("::")
        if len(parts) < 2: return
        word = parts[1]
        
        cursor = self.document().find(word)
        while not cursor.isNull():
            fmt = cursor.charFormat()
            # If the format link matches our anchor
            if fmt.anchorHref() == anchor_href:
                fmt.setFontUnderline(underline)
                cursor.mergeCharFormat(fmt)
            cursor = self.document().find(word, cursor)

    def _on_scroll(self):
        # Focus Paragraph
        center_pos = self.viewport().rect().center()
        cursor = self.cursorForPosition(center_pos)
        center_block = cursor.block()
        
        doc = self.document()
        for i in range(doc.blockCount()):
            block = doc.findBlockByNumber(i)
            cursor = QTextCursor(block)
            fmt = QTextBlockFormat()
            # Since QTextBrowser doesn't support block opacity directly, we might change text color alpha
            # For simplicity, we just set block margin as a visual cue or use format foreground
            # Actually Qt Rich Text doesn't support block opacity well, we will tint foreground
            char_fmt = QTextCharFormat()
            if block == center_block:
                char_fmt.setForeground(QBrush(QColor(255, 255, 255, 255)))
            else:
                char_fmt.setForeground(QBrush(QColor(255, 255, 255, 100)))
            
            cursor.select(QTextCursor.BlockUnderCursor)
            cursor.mergeCharFormat(char_fmt)

    def update_word_color(self, word: str):
        cursor = self.document().find(word)
        while not cursor.isNull():
            fmt = QTextCharFormat()
            fmt.setBackground(QColor(80, 200, 100, 64)) # state=1 rengi
            cursor.mergeCharFormat(fmt)
            cursor = self.document().find(word, cursor)


# ─── COMPONENT: SideBySideWidget ─────────────────────────────────────────────
class SideBySideWidget(QSplitter):
    def __init__(self, t):
        super().__init__(Qt.Horizontal)
        self.pdf_view = PdfNativeWidget(t)
        self.translation_view = QTextBrowser()
        
        bg = t.get("surface_1", "#1C1C1E")
        fg = t.get("text_primary", "#FFFFFF")
        self.translation_view.setStyleSheet(f"QTextBrowser {{ background-color: {bg}; color: {fg}; font-family: Inter; font-size: 16px; padding: 10px; border: none; }}")
        
        self.addWidget(self.pdf_view)
        self.addWidget(self.translation_view)
        self.setSizes([600, 400])
        self._syncing = False
        
        self.pdf_view.verticalScrollBar().valueChanged.connect(lambda v: self._sync_scroll(v, self.translation_view.verticalScrollBar()))
        self.translation_view.verticalScrollBar().valueChanged.connect(lambda v: self._sync_scroll(v, self.pdf_view.verticalScrollBar()))

    def _sync_scroll(self, value, target_scrollbar):
        if self._syncing: return
        self._syncing = True
        target_scrollbar.setValue(value)
        self._syncing = False

    def set_translation(self, text: str):
        self.translation_view.setText(text)


# ─── COMPONENT: LibraryPanel ─────────────────────────────────────────────────
class LibraryPanel(QWidget):
    def __init__(self, t, reader_engine):
        super().__init__()
        self._t = t
        self.reader_engine = reader_engine
        self.setFixedWidth(220)
        
        bg = t.get("surface_2", "#141416")
        self.setStyleSheet(f"QWidget {{ background-color: {bg}; border-right: 1px solid #2C2C2E; }}")
        
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        
        self.add_btn = QPushButton("+ PDF Ekle")
        self.add_btn.setStyleSheet(f"QPushButton {{ background: {t.get('accent', '#0A84FF')}; color: white; border-radius: 8px; padding: 10px; font-weight: bold; }}")
        lay.addWidget(self.add_btn)
        
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("QListWidget { border: none; background: transparent; } QListWidget::item { padding: 10px; border-bottom: 1px solid #2C2C2E; } QListWidget::item:selected { background: #1C1C1E; }")
        lay.addWidget(self.list_widget)

    def load_library(self):
        self.list_widget.clear()
        items = self.reader_engine.get_library()
        for item in items:
            lw_item = QListWidgetItem(f"{item['title'][:20]}... \n% {item['read_percent']:.1f} okundu")
            lw_item.setData(Qt.UserRole, item['id'])
            self.list_widget.addItem(lw_item)


# ─── COMPONENT: InspectorPanel ───────────────────────────────────────────────
class InspectorPanel(QWidget):
    def __init__(self, t, sr_engine, ai_service):
        super().__init__()
        self._t = t
        self.sr_engine = sr_engine
        self.ai_service = ai_service
        self.setFixedWidth(0) # Initially hidden
        self.is_pinned = False
        
        self._current_word = ""
        self._current_translation = ""
        
        bg = t.get("surface_2", "#141416")
        self.setStyleSheet(f"QWidget {{ background-color: {bg}; border-left: 1px solid #2C2C2E; }}")
        
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        
        # Header
        header = QHBoxLayout()
        self.pin_btn = QPushButton("📌")
        self.pin_btn.setFixedSize(30, 30)
        self.pin_btn.setCheckable(True)
        self.pin_btn.clicked.connect(self._toggle_pin)
        header.addStretch()
        header.addWidget(self.pin_btn)
        lay.addLayout(header)
        
        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabWidget::pane { border: none; }")
        
        self.tab_trans = QTextBrowser()
        self.tab_ctx = QTextBrowser()
        self.tab_ai = QTextBrowser()
        
        self.tabs.addTab(self.tab_trans, "Çeviri")
        self.tabs.addTab(self.tab_ctx, "Bağlam")
        self.tabs.addTab(self.tab_ai, "AI Özet")
        lay.addWidget(self.tabs)
        
        # Save Button
        self.save_btn = QPushButton("Kaydet")
        self.save_btn.setStyleSheet(f"QPushButton {{ background: {t.get('success', '#30D158')}; color: white; padding: 10px; border-radius: 8px; font-weight: bold; }}")
        self.save_btn.clicked.connect(self._on_save_clicked)
        lay.addWidget(self.save_btn)

    def _toggle_pin(self, checked):
        self.is_pinned = checked
        if not checked and self._current_word == "":
            self.hide_panel()

    def show_panel(self):
        self.anim = QPropertyAnimation(self, b"minimumWidth")
        self.anim.setDuration(200)
        self.anim.setStartValue(self.width())
        self.anim.setEndValue(280)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.start()
        
        self.anim2 = QPropertyAnimation(self, b"maximumWidth")
        self.anim2.setDuration(200)
        self.anim2.setStartValue(self.width())
        self.anim2.setEndValue(280)
        self.anim2.setEasingCurve(QEasingCurve.OutCubic)
        self.anim2.start()

    def hide_panel(self):
        if self.is_pinned: return
        self.anim = QPropertyAnimation(self, b"minimumWidth")
        self.anim.setDuration(200)
        self.anim.setStartValue(self.width())
        self.anim.setEndValue(0)
        self.anim.start()
        
        self.anim2 = QPropertyAnimation(self, b"maximumWidth")
        self.anim2.setDuration(200)
        self.anim2.setStartValue(self.width())
        self.anim2.setEndValue(0)
        self.anim2.start()

    def handle_word(self, word, context):
        self._current_word = word
        self.show_panel()
        self.tabs.setCurrentIndex(0)
        
        self.tab_trans.setText("Çevriliyor...")
        self.tab_ctx.setText("Bağlam analiz ediliyor...")
        
        # Translate & Context via AI
        def ai_callback(res, req_type):
            if req_type == "trans":
                self._current_translation = res
                self.tab_trans.setText(f"<b>{word}</b><br><br>{res}")
            elif req_type == "ctx":
                self.tab_ctx.setText(res)
                
        # Fire AI requests (assuming ai_service has these capabilities or we mock it with direct translation engine)
        # Normally ai_service.request_analysis emits signal, but we can't easily distinguish. 
        # For this blueprint, we simulate direct usage.
        self.ai_service.request_analysis(word, context, "Türkçe")
        # We will catch this in the main window and route it here

    def _on_save_clicked(self):
        if not self._current_word: return
        
        self.sr_engine.update_word(self._current_word, 0)
        get_bus().reader_word_saved.emit(self._current_word, self._current_translation, "en")
        
        self.save_btn.setText("✓ Kaydedildi")
        QTimer.singleShot(1500, lambda: self.save_btn.setText("Kaydet"))


# ─── COMPONENT: ReaderWindow (Main) ──────────────────────────────────────────
class ReaderWindow(EliteWin):
    def __init__(self, reader_engine, sr_engine, ai_service, cfg):
        t = cfg.theme
        super().__init__(t, 1200, 800, "📖 Read & Learn", resizable=True)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        
        self.reader_engine = reader_engine
        self.sr_engine = sr_engine
        self.ai_service = ai_service
        self._cfg = cfg
        self._t = t
        
        self._current_text_id = -1
        self._current_page = 0
        self._total_pages = 1
        
        self._build_ui()
        
        get_bus().reader_word_clicked.connect(self._on_word_clicked)
        get_bus().reader_word_saved.connect(self._on_word_saved)
        
        self.ai_service.analysis_ready.connect(self._on_ai_ready)
        
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(5000)
        self._autosave_timer.timeout.connect(self._autosave_progress)
        self._autosave_timer.start()

    def _build_ui(self):
        t = self._t
        main_lay = QHBoxLayout()
        self.content.addLayout(main_lay)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)
        
        # Left: Library
        self.lib_panel = LibraryPanel(t, self.reader_engine)
        self.lib_panel.add_btn.clicked.connect(self._add_pdf)
        self.lib_panel.list_widget.itemClicked.connect(self._on_lib_item_clicked)
        main_lay.addWidget(self.lib_panel)
        
        # Center: Reader
        center_widget = QWidget()
        center_lay = QVBoxLayout(center_widget)
        center_lay.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(10, 10, 10, 10)
        
        # Mode Toggle
        self.mode_btn_group = QButtonGroup(self)
        self.btn_pdf = QPushButton("PDF")
        self.btn_reader = QPushButton("Reader")
        self.btn_side = QPushButton("Side-by-Side")
        for i, btn in enumerate([self.btn_pdf, self.btn_reader, self.btn_side]):
            btn.setCheckable(True)
            self.mode_btn_group.addButton(btn, i)
            toolbar.addWidget(btn)
        self.btn_reader.setChecked(True)
        self.mode_btn_group.buttonClicked.connect(self._change_mode)
        
        toolbar.addStretch()
        
        self.prev_btn = QPushButton("◀")
        self.prev_btn.clicked.connect(self._prev_page)
        toolbar.addWidget(self.prev_btn)
        
        self.page_lbl = QLabel("0 / 0")
        toolbar.addWidget(self.page_lbl)
        
        self.next_btn = QPushButton("▶")
        self.next_btn.clicked.connect(self._next_page)
        toolbar.addWidget(self.next_btn)
        
        center_lay.addLayout(toolbar)
        
        # Stack
        self.stack = QStackedWidget()
        self.pdf_native = PdfNativeWidget(t, None)
        self.reader_text = ReaderTextWidget(t)
        self.side_by_side = SideBySideWidget(t)
        
        self.stack.addWidget(self.pdf_native)
        self.stack.addWidget(self.reader_text)
        self.stack.addWidget(self.side_by_side)
        self.stack.setCurrentIndex(1) # Reader mode
        
        center_lay.addWidget(self.stack)
        main_lay.addWidget(center_widget, 1)
        
        # Right: Inspector
        self.inspector = InspectorPanel(t, self.sr_engine, self.ai_service)
        main_lay.addWidget(self.inspector)
        
        self.lib_panel.load_library()

    def _add_pdf(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDF Seç", "", "PDF Files (*.pdf)")
        if not path: return
        text_id = self.reader_engine.import_pdf(path)
        self.lib_panel.load_library()
        self._load_text(text_id)

    def _on_lib_item_clicked(self, item):
        text_id = item.data(Qt.UserRole)
        self._load_text(text_id)

    def _load_text(self, text_id):
        self._current_text_id = text_id
        prog = self.reader_engine.get_progress(text_id)
        self._current_page = prog.get("last_page", 0)
        
        # Needs to fetch total pages somehow, via library or query
        lib = self.reader_engine.get_library()
        for item in lib:
            if item["id"] == text_id:
                self._total_pages = item["total_pages"]
                break
                
        self._render_current_page()
        QTimer.singleShot(150, lambda: self.reader_text.verticalScrollBar().setValue(prog.get("scroll_position", 0)))

    def _render_current_page(self):
        self.page_lbl.setText(f"{self._current_page + 1} / {self._total_pages}")
        
        # Render Reader Text
        html = self.reader_engine.render_page_html(self._current_text_id, self._current_page)
        self.reader_text.load_page(html)
        
        # If AI Summary tab is focused, fetch summary
        self.inspector.tab_ai.setText("AI Özet Yükleniyor...")
        self.ai_service.request_analysis("SUMMARY", html[:1000], "Türkçe")

    def _change_mode(self, btn):
        idx = self.mode_btn_group.id(btn)
        self.stack.setCurrentIndex(idx)

    def _prev_page(self):
        if self._current_page > 0:
            self._current_page -= 1
            self._render_current_page()

    def _next_page(self):
        if self._current_page < self._total_pages - 1:
            self._current_page += 1
            self._render_current_page()

    def _on_word_clicked(self, word, context):
        if not context:
            context = self.reader_engine.get_sentence_for_word(self._current_text_id, self._current_page, word)
        self.inspector.handle_word(word, context)

    def _on_ai_ready(self, result, dict_data):
        # Very simple routing
        if "SUMMARY" in result:
            self.inspector.tab_ai.setText(result)
        else:
            self.inspector.tab_trans.setText(f"<b>{self.inspector._current_word}</b><br><br>{result}")

    def _on_word_saved(self, word, translation, lang):
        self.reader_text.update_word_color(word)

    def _autosave_progress(self):
        if self._current_text_id == -1: return
        scroll_val = self.reader_text.verticalScrollBar().value()
        scroll_max = self.reader_text.verticalScrollBar().maximum()
        percent = (scroll_val / scroll_max * 100) if scroll_max > 0 else 0
        self.reader_engine.save_progress(self._current_text_id, self._current_page, 0, scroll_val, percent)
