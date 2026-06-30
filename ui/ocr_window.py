"""
OCR Window — Transparent overlay for screen capture and OCR.
"""
from PySide6.QtWidgets import QWidget, QRubberBand
from PySide6.QtCore import Qt, Signal, QRect
from PySide6.QtGui import QPainter, QColor
import threading

class OcrWindow(QWidget):
    ocr_done = Signal(str, int, int) # text, x, y

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        
        # Desktop geometry
        from PySide6.QtWidgets import QApplication
        screen_rect = QApplication.primaryScreen().geometry()
        self.setGeometry(screen_rect)
        
        self.rubberband = QRubberBand(QRubberBand.Rectangle, self)
        self.origin = None

    def paintEvent(self, event):
        # Draw a semi-transparent dark overlay
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.origin = event.pos()
            self.rubberband.setGeometry(QRect(self.origin, event.pos()).normalized())
            self.rubberband.show()

    def mouseMoveEvent(self, event):
        if self.origin:
            self.rubberband.setGeometry(QRect(self.origin, event.pos()).normalized())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            rect = self.rubberband.geometry()
            self.rubberband.hide()
            self.hide()
            
            # Map to global coordinates
            global_rect = QRect(self.mapToGlobal(rect.topLeft()), self.mapToGlobal(rect.bottomRight()))
            bbox = (global_rect.left(), global_rect.top(), global_rect.right(), global_rect.bottom())
            
            # Run OCR in background
            gpos = event.globalPosition().toPoint()
            threading.Thread(target=self._run_ocr, args=(bbox, gpos.x(), gpos.y()), daemon=True).start()

    def _run_ocr(self, bbox, x, y):
        try:
            from PIL import ImageGrab
            import pytesseract
            
            # Note: Tesseract must be installed on the system and in PATH, or specify pytesseract.pytesseract.tesseract_cmd
            img = ImageGrab.grab(bbox=bbox)
            text = pytesseract.image_to_string(img).strip()
            
            if text:
                # Thread-safe: marshal signal emission to main thread via QMetaObject
                from PySide6.QtCore import QMetaObject, Qt, Q_ARG
                QMetaObject.invokeMethod(
                    self, "_emit_ocr_done",
                    Qt.QueuedConnection,
                    Q_ARG(str, text),
                    Q_ARG(int, x),
                    Q_ARG(int, y),
                )
        except Exception as e:
            from infra.logger import get_logger
            get_logger("ocr").error(f"OCR failed: {e}")

    def _emit_ocr_done(self, text: str, x: int, y: int):
        """Slot called on main thread to safely emit the signal."""
        self.ocr_done.emit(text, x, y)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide()
