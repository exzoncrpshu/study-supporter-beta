"""
DPI Service — Windows DPI authority.

Sets per-process DPI awareness using SetProcessDpiAwarenessContext
(Win10 1607+), falls back to shcore for older Windows.
Qt scaling is DISABLED; this service is the single source of truth.
"""
import sys
import ctypes
from infra.logger import get_logger

log = get_logger("dpi")


def apply_dpi_awareness():
    """Call once before QApplication is created."""
    if sys.platform != "win32":
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
        log.debug("DPI awareness: PER_MONITOR_V2")
        return
    except Exception:
        pass
    try:
        # PROCESS_PER_MONITOR_DPI_AWARE = 2
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        log.debug("DPI awareness: shcore PROCESS_PER_MONITOR_DPI_AWARE")
    except Exception as e:
        log.warning(f"DPI setup failed: {e}")


def get_dpi_for_window(hwnd: int) -> int:
    """Return DPI for a given HWND, fallback 96."""
    if sys.platform != "win32":
        return 96
    try:
        return ctypes.windll.user32.GetDpiForWindow(hwnd)
    except Exception:
        return 96


def scale(px: int, hwnd: int | None = None) -> int:
    """Scale a pixel value by the window's DPI factor."""
    dpi = get_dpi_for_window(hwnd) if hwnd else 96
    return int(px * dpi / 96)
