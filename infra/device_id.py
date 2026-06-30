"""
Device ID — Anonymous device identification.

Generates a UUID4 on first launch, persists to APPDATA.
Used in Discord telemetry footers to distinguish devices.
"""
import os
import uuid

from infra.config import APP_DATA_DIR
from infra.logger import get_logger

log = get_logger("device_id")

_DEVICE_ID_FILE = os.path.join(APP_DATA_DIR, "device_id")
_cached_id: str | None = None


def get_device_id() -> str:
    """Get or create a persistent anonymous device ID."""
    global _cached_id
    if _cached_id:
        return _cached_id

    # Try to read existing ID
    if os.path.exists(_DEVICE_ID_FILE):
        try:
            with open(_DEVICE_ID_FILE, "r", encoding="utf-8") as f:
                _cached_id = f.read().strip()
                if _cached_id:
                    return _cached_id
        except Exception:
            pass

    # Generate new ID
    _cached_id = str(uuid.uuid4())[:12]  # Short form: first 12 chars
    try:
        os.makedirs(os.path.dirname(_DEVICE_ID_FILE), exist_ok=True)
        with open(_DEVICE_ID_FILE, "w", encoding="utf-8") as f:
            f.write(_cached_id)
        log.info(f"New device ID generated: {_cached_id}")
    except Exception as e:
        log.warning(f"Could not persist device ID: {e}")

    return _cached_id


def get_short_id() -> str:
    """Get a shortened version for embed footers."""
    return get_device_id()[:8]
