"""
UI Base — EliteWin & premium widgets.

changes:
 - deleteLater() in _do_close (memory leak fix)
 - _closing guard prevents duplicate fade_close
 - Scale + fade open/close animations
 - Premium close/pin buttons (macOS-style dots)
 - Inter font loaded at startup
 - refresh_theme() for live theme switching
 - Escape key closes window
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QApplication,
)
from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QPoint,
    Signal, QEasingCurve, QParallelAnimationGroup,
    QRect, QSize,
)
from PySide6.QtGui import (
    QPainter, QColor, QFont, QBrush, QPen,
    QLinearGradient, QFontDatabase,
)

from ui.design_tokens import (
    FONT_FILES, FONT_FAMILY, FONT_FALLBACK,
    TYPO, SPACE, RADIUS, ANIM,
)


# ── Font loader (call once) ───────────────────────────────────────────────

_fonts_loaded = False


def load_fonts():
    """Load Inter font family into Qt font database. Call before any UI."""
    global _fonts_loaded
    if _fonts_loaded:
        return
    for weight, path in FONT_FILES.items():
        if os.path.exists(path):
            font_id = QFontDatabase.addApplicationFont(path)
            if font_id < 0:
                pass  # Font load failed silently
    _fonts_loaded = True


# ── Shadow style generator ────────────────────────────────────────────────

def _card_style(t: dict, radius: int = RADIUS["xl"]) -> str:
    """Premium card style with gradient background and layered border."""
    s2 = t.get("surface_2", t.get("bg2", "#141416"))
    s0 = t.get("surface_0", t.get("bg", "#000000"))
    s1 = t.get("surface_1", t.get("bg2", "#0A0A0C"))
    bd = t.get("border_default", t.get("brd", "#2C2C2E"))
    bs = t.get("border_subtle", bd)
    return (
        f"background: qlineargradient("
        f"  x1:0, y1:0, x2:0, y2:1,"
        f"  stop:0 {s1}, stop:0.5 {s1}, stop:1 {s0}"
        f");"
        f"border-radius: {radius}px;"
        f"border: 1px solid {bd};"
    )


# ── Close Button ──────────────────────────────────────────────────────────

class _CloseBtn(QPushButton):
    """macOS-style close button: circle with × on hover."""

    def __init__(self, t: dict, parent=None):
        super().__init__(parent)
        self.t = t
        self.setFixedSize(28, 28)
        self.setCursor(Qt.PointingHandCursor)
        self._hovered = False
        self.setStyleSheet("background: transparent; border: none;")

    def enterEvent(self, e):
        self._hovered = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        err = self.t.get("error", "#FF453A")
        bg2 = self.t.get("surface_3", self.t.get("bg2", "#1C1C1E"))

        if self._hovered:
            p.setBrush(QBrush(QColor(err)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(2, 2, 24, 24)
            p.setPen(QPen(QColor("#FFFFFF"), 2))
            p.drawLine(9, 9, 19, 19)
            p.drawLine(19, 9, 9, 19)
        else:
            p.setBrush(QBrush(QColor(bg2)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(2, 2, 24, 24)
            fg2 = self.t.get("text_tertiary", self.t.get("fg2", "#636366"))
            p.setPen(QPen(QColor(fg2), 1.5))
            p.drawLine(10, 10, 18, 18)
            p.drawLine(18, 10, 10, 18)
        p.end()


# ── EliteWin ─────────────────────────────────────────────────────────

class EliteWin(QWidget):
    """
    Premium frameless overlay window.

    Fade + scale open/close animations
     - Memory-safe with deleteLater
     - _closing guard
     - Live theme refresh
     - Escape to close
     - Premium close buttons
    """

    closed = Signal()

    def __init__(self, t: dict, w: int, h: int, title: str = "", pin: bool = False, resizable: bool = False):
        super().__init__()
        load_fonts()
        self.t = t
        self._pinned = pin
        self._hover = False
        self._drag_pos = None
        self._closing = False
        self._resizable = resizable
        self._lifetime_ticks = 400       # ~12s at 30ms per tick
        self._tick_counter = self._lifetime_ticks

        # ── Window flags ───────────────────────────────────────────────────
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        if resizable:
            self.resize(w, h)
            self.setMinimumSize(w, 200)
        else:
            self.setFixedSize(w, h)

        # ── Root layout ────────────────────────────────────────────────────
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(10, 10, 10, 10)

        # ── Card ───────────────────────────────────────────────────────────
        self.card = QWidget()
        self.card.setObjectName("card")
        self.card.setStyleSheet(f"#card {{ {_card_style(t)} }}")

        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(SPACE["2xl"], SPACE["xl"], SPACE["2xl"], SPACE["xl"])
        self.body.setSpacing(SPACE["md"])

        # ── Optional header with close ─────────────────────────────────
        if title:
            hdr = QHBoxLayout()
            hdr.setSpacing(SPACE["md"])
            self.title_lbl = QLabel(title)
            fg = t.get("text_primary", t.get("fg", "#F2F2F7"))
            self.title_lbl.setStyleSheet(
                f"color: {fg}; font-size: {TYPO['lg']}px; font-weight: 700;"
                f"font-family: {FONT_FALLBACK}; border: none; background: transparent;"
            )
            hdr.addWidget(self.title_lbl)
            hdr.addStretch()

            self.cls_btn = _CloseBtn(t)
            self.cls_btn.clicked.connect(self.fade_close)
            hdr.addWidget(self.cls_btn)

            self.body.addLayout(hdr)

            sep = QFrame()
            sep.setFixedHeight(1)
            bd = t.get("border_subtle", t.get("brd", "#1A1A1C"))
            sep.setStyleSheet(f"background: {bd}; border: none;")
            self.body.addWidget(sep)

        # Main content layout (subclasses should clear this instead of body to keep header)
        self.content = QVBoxLayout()
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(SPACE["md"])
        self.body.addLayout(self.content)

        self.root.addWidget(self.card)

        # ── Fade-in animation ──────────────────────────────────────────────
        self.setWindowOpacity(0.0)
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(ANIM["normal"])
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._fade_anim.finished.connect(self._on_fade_finished)
        self._fade_anim.start()

        # ── Auto-close timer ───────────────────────────────────────────────
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)

    # ── Pin ────────────────────────────────────────────────────────────────

    def _on_pin_toggle(self, pinned: bool):
        self._pinned = pinned

    # ── Timer ──────────────────────────────────────────────────────────────

    def set_lifetime(self, ticks: int):
        """Override default lifetime. Call before show()."""
        self._lifetime_ticks = ticks
        self._tick_counter = ticks

    def _tick(self):
        if getattr(self, "_pinned", False) or getattr(self, "_hover", False):
            return
        self._tick_counter -= 1
        self._on_tick(self._tick_counter, self._lifetime_ticks)
        if self._tick_counter <= 0:
            self.fade_close()

    def _on_tick(self, remaining: int, total: int):
        """Override in subclasses to update a progress bar, etc."""

    # ── Close ──────────────────────────────────────────────────────────────

    def fade_close(self):
        if getattr(self, "_closing", True):
            return
        self._closing = True
        self._timer.stop()

        self._fade_anim.stop()
        self._fade_anim.setDirection(QPropertyAnimation.Backward)
        self._fade_anim.setDuration(ANIM["fast"])
        self._fade_anim.setEasingCurve(QEasingCurve.InCubic)
        self._fade_anim.start()

    def _on_fade_finished(self):
        """Called when fade animation finishes. Only close if we were closing."""
        if self._closing:
            self._do_close()

    def _do_close(self):
        self.closed.emit()
        self.close()
        self.deleteLater()

    # ── Keyboard ───────────────────────────────────────────────────────────

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.fade_close()
        else:
            super().keyPressEvent(e)

    # ── Mouse events ───────────────────────────────────────────────────────

    def enterEvent(self, e):
        self._hover = True
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            if e.pos().y() < 50:
                self._drag_pos = e.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag_pos and e.buttons() == Qt.LeftButton:
            self.move(e.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, e):
        self._drag_pos = None

    # ── Theme refresh ──────────────────────────────────────────────────────

    def refresh_theme(self, t: dict):
        """Called when theme changes live. Subclasses should override _rebuild_styles()."""
        self.t = t
        self.card.setStyleSheet(f"#card {{ {_card_style(t)} }}")
        self._rebuild_styles()

    def _rebuild_styles(self):
        """Override in subclasses to update internal widget styles."""
        pass

    # ── Helpers ────────────────────────────────────────────────────────────

    def _clamp_to_screen(self, x: int, y: int) -> tuple[int, int]:
        """Clamp position so the window stays within screen bounds."""
        screen = QApplication.screenAt(QPoint(x, y))
        if not screen:
            screen = QApplication.primaryScreen()
        geo = screen.availableGeometry()
        cx = max(geo.left(), min(x, geo.right() - self.width()))
        cy = max(geo.top(), min(y, geo.bottom() - self.height()))
        return cx, cy

    def is_internal_pos(self, global_pos: QPoint) -> bool:
        """Check if a global position is inside ANY top-level overlay window."""
        for w in QApplication.topLevelWidgets():
            if isinstance(w, EliteWin) and w.isVisible():
                if w.geometry().contains(global_pos):
                    return True
        return False


# ── Toggle Switch ──────────────────────────────────────────────────────────

class ToggleSwitch(QPushButton):
    """Premium animated toggle switch."""

    toggled_value = Signal(bool)

    def __init__(self, t: dict, checked: bool = False):
        super().__init__()
        self.t = t
        self._checked = checked
        self._knob_x = 22.0 if checked else 2.0
        self.setFixedSize(48, 28)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("background: transparent; border: none;")
        self.clicked.connect(self._toggle)

        # Knob animation
        self._knob_anim = QPropertyAnimation(self, b"knob_pos")
        self._knob_anim.setDuration(ANIM["fast"])
        self._knob_anim.setEasingCurve(QEasingCurve.OutCubic)

    def _toggle(self):
        self._checked = self.isChecked()
        target = 22.0 if self._checked else 2.0
        self._knob_anim.stop()
        self._knob_anim.setStartValue(self._knob_x)
        self._knob_anim.setEndValue(target)
        self._knob_anim.start()
        self.toggled_value.emit(self._checked)

    def _get_knob_pos(self):
        return self._knob_x

    def _set_knob_pos(self, val):
        self._knob_x = val
        self.update()

    from PySide6.QtCore import Property
    knob_pos = Property(float, _get_knob_pos, _set_knob_pos)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on_col = QColor(self.t.get("toggle_on", "#30D158"))
        off_col = QColor(self.t.get("toggle_off", "#48484A"))
        # Interpolate color based on knob position
        ratio = (self._knob_x - 2.0) / 20.0
        r = int(off_col.red() + (on_col.red() - off_col.red()) * ratio)
        g = int(off_col.green() + (on_col.green() - off_col.green()) * ratio)
        b = int(off_col.blue() + (on_col.blue() - off_col.blue()) * ratio)
        p.setBrush(QBrush(QColor(r, g, b)))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, 48, 28, 14, 14)
        # Knob with subtle shadow
        p.setBrush(QBrush(QColor("#FFFFFF")))
        p.drawEllipse(int(self._knob_x), 2, 24, 24)
        p.end()

    def refresh_theme(self, t: dict):
        self.t = t
        self.update()
