"""
Backup Service — ZIP-based backup & restore.

Creates a single ZIP containing:
  - config.json
  - notebook.json
  - analytics.db
  - cache.db
"""
import os
import zipfile
import datetime
from infra.config import APP_DATA_DIR, CONFIG_FILE, NOTEBOOK_FILE
from infra.logger import get_logger

log = get_logger("backup")

_BACKUP_FILES = [
    ("config.json",    CONFIG_FILE),
    ("notebook.json",  os.path.join(APP_DATA_DIR, "notebook.json")),
    ("analytics.db",   os.path.join(APP_DATA_DIR, "analytics.db")),
    ("cache.db",       os.path.join(APP_DATA_DIR, "cache.db")),
    ("spaced_repetition.json", os.path.join(APP_DATA_DIR, "spaced_repetition.json")),
]


def create_backup(dest_path: str | None = None) -> str:
    """
    Create a ZIP backup of all app data.
    Returns the path to the created ZIP file.
    """
    if not dest_path:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_path = os.path.join(APP_DATA_DIR, f"backup_{ts}.zip")

    with zipfile.ZipFile(dest_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, path in _BACKUP_FILES:
            if os.path.exists(path):
                zf.write(path, name)
                log.debug(f"Backed up: {name}")

    log.info(f"Backup created: {dest_path}")
    return dest_path


def restore_backup(zip_path: str) -> bool:
    """
    Restore app data from a ZIP backup.
    Returns True on success.
    """
    if not os.path.exists(zip_path):
        log.error(f"Backup file not found: {zip_path}")
        return False

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for name, dest in _BACKUP_FILES:
                if name in zf.namelist():
                    data = zf.read(name)
                    with open(dest, "wb") as f:
                        f.write(data)
                    log.debug(f"Restored: {name}")
        log.info(f"Backup restored from: {zip_path}")
        return True
    except Exception as e:
        log.error(f"Restore failed: {e}")
        return False


def list_backups() -> list[dict]:
    """List available backups in APP_DATA_DIR."""
    backups = []
    for f in os.listdir(APP_DATA_DIR):
        if f.startswith("backup_") and f.endswith(".zip"):
            path = os.path.join(APP_DATA_DIR, f)
            stat = os.stat(path)
            backups.append({
                "name": f,
                "path": path,
                "size": stat.st_size,
                "date": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            })
    return sorted(backups, key=lambda x: x["date"], reverse=True)
