# infra/coord_utils.py

from PySide6.QtGui import QGuiApplication
from PySide6.QtCore import QPoint

def to_logical(physical_x: int, physical_y: int) -> QPoint:
    """
    Fiziksel piksel (pynput, Win32 API) -> Qt mantıksal piksel.
    Kullan: pynput koordinatları için.
    """
    ratio = QGuiApplication.primaryScreen().devicePixelRatio()
    return QPoint(int(physical_x / ratio), int(physical_y / ratio))

def qt_pos(qt_x: int, qt_y: int) -> QPoint:
    """
    Qt içi koordinat (QCursor.pos, event.pos) -> doğrudan kullan, dönüşüm yapma.
    Kullan: QCursor.pos(), event.globalPosition()
    """
    return QPoint(int(qt_x), int(qt_y))
