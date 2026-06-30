"""
Stability Shield — self-healing subsystem wrappers.

Backoff actually enforced with time.sleep, auto-reset after cooldown window.
"""
import traceback
import time
import threading
from typing import Any, Callable
from infra.logger import get_logger

log = get_logger("stability")

# Per-subsystem restart counters and backoff
_restart_counts: dict[str, int] = {}
_last_restart: dict[str, float] = {}
_MAX_RESTARTS = 5
_BACKOFF_SECONDS = 2.0
_COOLDOWN_WINDOW = 30.0   # Auto-reset counter after 30s of stability


class SubsystemError(Exception):
    pass


class stability_shield:
    """
    Context manager that catches and logs all exceptions from a subsystem.
    Tracks restart count; after _MAX_RESTARTS gives up and logs critical.
    Enforces backoff delay between restarts.
    Auto-resets counter after COOLDOWN_WINDOW seconds of stability.
    """

    def __init__(self, name: str, reraise: bool = False):
        self._name    = name
        self._reraise = reraise

    def __enter__(self):
        # Auto-reset: if enough time has passed since last error, clear counter
        now = time.monotonic()
        last = _last_restart.get(self._name, 0.0)
        if last and (now - last) > _COOLDOWN_WINDOW:
            _restart_counts.pop(self._name, None)
            _last_restart.pop(self._name, None)
        return self

    def __exit__(self, exc_type, exc_val, tb):
        if exc_type is None:
            return False  # No exception

        err = "".join(traceback.format_exception(exc_type, exc_val, tb))
        count = _restart_counts.get(self._name, 0) + 1
        _restart_counts[self._name] = count

        now = time.monotonic()
        last = _last_restart.get(self._name, 0.0)
        _last_restart[self._name] = now

        if count > _MAX_RESTARTS:
            log.critical(
                f"Subsystem '{self._name}' exceeded max restarts ({_MAX_RESTARTS}). "
                f"Giving up.\n{err}"
            )
        else:
            # Enforce backoff delay (only in background threads, never block UI)
            cooldown = max(0.0, _BACKOFF_SECONDS - (now - last))
            is_main_thread = threading.current_thread() is threading.main_thread()
            if cooldown > 0 and count > 1 and not is_main_thread:
                log.warning(
                    f"Subsystem '{self._name}' backoff: sleeping {cooldown:.1f}s"
                )
                time.sleep(cooldown)
            log.error(
                f"Subsystem '{self._name}' error (restart #{count}):\n{err}"
            )

        if self._reraise:
            return False  # propagate
        return True        # suppress


def safe_call(subsystem: str, fn: Callable, *args, default: Any = None, **kwargs) -> Any:
    """
    Call fn(*args, **kwargs) inside a stability shield.
    Returns default on failure rather than crashing.
    """
    with stability_shield(subsystem):
        return fn(*args, **kwargs)
    return default


def reset_counter(subsystem: str):
    """Call after a successful restart to clear the failure count."""
    _restart_counts.pop(subsystem, None)
    _last_restart.pop(subsystem, None)


def is_healthy(subsystem: str) -> bool:
    """True if the subsystem hasn't exceeded its restart budget."""
    return _restart_counts.get(subsystem, 0) <= _MAX_RESTARTS
