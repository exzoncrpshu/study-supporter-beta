"""
Toast Notification — Premium glassmorphism with slide animation.

changes:
 - Slide-from-right entrance animation
 - Glassmorphism background with accent left bar
 - Auto-close mini progress bar
 - Stacked toast positioning
 - Inter SemiBold typography
"""
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QApplication
from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, QPoint,
    Property, QRect,
)
from PySide6.QtGui import QFont, QPainter, QColor, QBrush, QPen, QLinearGradient

from ui.design_tokens import TYPO, SPACE, RADIUS, ANIM, FONT_FAMILY, FONT_FALLBACK


class _ToastProgressBar(QWidget):
    """Thin auto-depleting progress bar for toast lifetime."""

    def __init__(self, accent_color: str, bg_color: str, duration_ms: int):
        super().__init__()
        self.setFixedHeight(3)
        self._ratio = 1.0
        self._accent = QColor(accent_color)
        self._bg = QColor(bg_color)

        self._anim = QPropertyAnimation(self, b"ratio")
        self._anim.setDuration(duration_ms)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.setEasingCurve(QEasingCurve.Linear)

    def start(self):
        self._anim.start()

    def _get_ratio(self):
        return self._ratio

    def _set_ratio(self, val):
        self._ratio = val
        self.update()

    ratio = Property(float, _get_ratio, _set_ratio)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        # Background track
        p.setBrush(self._bg)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, w, h, 1, 1)
        # Fill
        fill_w = int(w * self._ratio)
        if fill_w > 0:
            p.setBrush(self._accent)
            p.drawRoundedRect(0, 0, fill_w, h, 1, 1)
        p.end()


class Toast(QWidget):
    """Premium toast notification with slide animation and progress bar."""

    _visible_toasts: list = []

    def __init__(self, message: str, t: dict, icon: str = "ℹ️",
                 duration_ms: int = 3000, toast_type: str = "info"):
        super().__init__()
        self.setWindowFlags(
            Qt.Tool | Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(340, 58)
        self._is_cleaned = False

        fg = t.get("text_primary", "#F2F2F7")
        s0 = t.get("surface_0", "#000000")
        s1 = t.get("surface_1", "#0A0A0C")
        s2 = t.get("surface_2", "#141416")
        bd = t.get("border_default", "#2C2C2E")
        accent = t.get("accent", "#0A84FF")

        # Type-based accent color
        type_colors = {
            "success": t.get("success", "#30D158"),
            "error":   t.get("error", "#FF453A"),
            "warning": t.get("warning", "#FFD60A"),
            "info":    accent,
        }
        bar_color = type_colors.get(toast_type, accent)

        # ── Main container with glassmorphism ──
        self.setStyleSheet(
            f"Toast {{ background: {s1}; border: 1px solid {bd};"
            f"border-radius: {RADIUS['md']}px;"
            f"border-left: 4px solid {bar_color}; }}"
        )

        main_lay = QVBoxLayout(self)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # Content row
        content = QWidget()
        content.setStyleSheet("background: transparent; border: none;")
        lay = QHBoxLayout(content)
        lay.setContentsMargins(SPACE["xl"], SPACE["md"], SPACE["xl"], SPACE["sm"])
        lay.setSpacing(SPACE["lg"])

        ico_lbl = QLabel(icon)
        ico_lbl.setStyleSheet(
            f"font-size: 22px; border: none; background: transparent;"
        )
        lay.addWidget(ico_lbl)

        msg_lbl = QLabel(message)
        msg_lbl.setStyleSheet(
            f"color: {fg}; font-size: {TYPO['sm']}px; font-weight: 600;"
            f"font-family: {FONT_FALLBACK}; border: none; background: transparent;"
        )
        msg_lbl.setWordWrap(True)
        lay.addWidget(msg_lbl, 1)

        main_lay.addWidget(content, 1)

        # Progress bar at bottom
        self._pbar = _ToastProgressBar(bar_color, s2, duration_ms)
        self._pbar.setStyleSheet("border: none; background: transparent;")
        main_lay.addWidget(self._pbar)

        # ── Position (slide target) ──
        self._target_pos = self._calc_position()

        # Start off-screen to the right
        start_x = self._target_pos.x() + 360
        self.move(start_x, self._target_pos.y())

        # ── Slide-in animation ──
        self.setWindowOpacity(0.0)
        self._opacity_anim = QPropertyAnimation(self, b"windowOpacity")
        self._opacity_anim.setDuration(200)
        self._opacity_anim.setStartValue(0.0)
        self._opacity_anim.setEndValue(0.96)
        self._opacity_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._slide_anim = QPropertyAnimation(self, b"pos")
        self._slide_anim.setDuration(350)
        self._slide_anim.setStartValue(QPoint(start_x, self._target_pos.y()))
        self._slide_anim.setEndValue(self._target_pos)
        self._slide_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._opacity_anim.start()
        self._slide_anim.start()

        # Start progress bar countdown
        QTimer.singleShot(100, self._pbar.start)

        # Auto-close timer
        QTimer.singleShot(duration_ms, self._fade_out)

        # Track
        Toast._visible_toasts.append(self)

    def _calc_position(self) -> QPoint:
        # Clean dead toasts
        Toast._visible_toasts = [t for t in Toast._visible_toasts
                                  if t is not None and not t._is_cleaned]
        scr = QApplication.primaryScreen().availableGeometry()
        offset = len(Toast._visible_toasts) * 66
        x = scr.width() - self.width() - 20
        y = scr.height() - self.height() - 20 - offset
        return QPoint(x, y)

    def _fade_out(self):
        # Slide out to the right + fade
        self._slide_anim.stop()
        self._opacity_anim.stop()

        end_x = self._target_pos.x() + 360
        self._slide_anim.setStartValue(self.pos())
        self._slide_anim.setEndValue(QPoint(end_x, self.pos().y()))
        self._slide_anim.setDuration(300)
        self._slide_anim.setEasingCurve(QEasingCurve.InCubic)
        self._slide_anim.finished.connect(self._cleanup)

        self._opacity_anim.setStartValue(self.windowOpacity())
        self._opacity_anim.setEndValue(0.0)
        self._opacity_anim.setDuration(300)

        self._slide_anim.start()
        self._opacity_anim.start()

    def _cleanup(self):
        self._is_cleaned = True
        if self in Toast._visible_toasts:
            Toast._visible_toasts.remove(self)
        self.close()
        self.deleteLater()


def show_toast(message: str, t: dict, icon: str = "ℹ️",
               toast_type: str = "info", duration_ms: int = 3000):
    """Convenience function to show a premium toast notification."""
    toast = Toast(message, t, icon, duration_ms, toast_type)
    toast.show()
    return toast
