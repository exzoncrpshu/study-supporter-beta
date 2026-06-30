"""
Atomic Writer — Safe file persistence with fsync + atomic swap.

Ensures no data loss even during power failures or crashes.
Uses: tmp write → fsync → os.replace (atomic on NTFS/ext4).
"""
import os
import json
import tempfile
from infra.logger import get_logger

log = get_logger("atomic_writer")


def atomic_write_json(path: str, data, indent: int = 2) -> bool:
    """
    Atomically write JSON data to a file.
    
    Process:
    1. Write to a .tmp file in the same directory
    2. fsync to guarantee data hits disk
    3. os.replace for atomic swap (NTFS/ext4 guaranteed)
    4. Keep .bak of previous file
    
    Returns True on success, False on failure.
    """
    tmp_path = path + ".tmp"
    bak_path = path + ".bak"
    
    try:
        # Step 1: Write to temp file
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
            # Step 2: Force flush to OS buffers
            f.flush()
            # Step 3: fsync — guarantee data is on disk
            os.fsync(f.fileno())
        
        # Step 4: Backup existing file (if exists)
        if os.path.exists(path):
            try:
                if os.path.exists(bak_path):
                    os.remove(bak_path)
                os.replace(path, bak_path)
            except Exception:
                pass  # Backup is best-effort
        
        # Step 5: Atomic replace
        os.replace(tmp_path, path)
        return True
        
    except Exception as e:
        log.error(f"Atomic write failed for {path}: {e}")
        # Cleanup temp file on failure
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return False


def atomic_write_text(path: str, content: str) -> bool:
    """Atomically write plain text to a file."""
    tmp_path = path + ".tmp"
    
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        
        os.replace(tmp_path, path)
        return True
        
    except Exception as e:
        log.error(f"Atomic text write failed for {path}: {e}")
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return False


def recover_from_tmp(path: str) -> bool:
    """
    Recovery: if .tmp exists but main file doesn't, promote .tmp.
    If main file is corrupted, try .bak fallback.
    Returns True if recovery was performed.
    """
    tmp_path = path + ".tmp"
    bak_path = path + ".bak"
    
    # Case 1: Main file missing, .tmp exists (crash during replace)
    if not os.path.exists(path) and os.path.exists(tmp_path):
        try:
            os.replace(tmp_path, path)
            log.info(f"Recovered {path} from .tmp")
            return True
        except Exception as e:
            log.error(f"Recovery from .tmp failed: {e}")
    
    # Case 2: Main file exists but corrupted
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                json.load(f)  # validate JSON
        except (json.JSONDecodeError, UnicodeDecodeError):
            log.warning(f"Corrupted file detected: {path}")
            # Try .bak
            if os.path.exists(bak_path):
                try:
                    with open(bak_path, "r", encoding="utf-8") as f:
                        json.load(f)  # validate .bak too
                    os.replace(bak_path, path)
                    log.info(f"Recovered {path} from .bak")
                    return True
                except Exception:
                    log.error(f"Backup also corrupted: {bak_path}")
            # Try .tmp as last resort
            if os.path.exists(tmp_path):
                try:
                    with open(tmp_path, "r", encoding="utf-8") as f:
                        json.load(f)
                    os.replace(tmp_path, path)
                    log.info(f"Recovered {path} from .tmp (last resort)")
                    return True
                except Exception:
                    pass
    
    return False
