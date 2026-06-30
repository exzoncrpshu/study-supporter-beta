"""
Updater Service — GitHub Releases API
Checks GitHub for the latest release version.
"""
import urllib.request
import json
import threading
from packaging import version

from infra.config import VERSION
from infra.logger import get_logger

log = get_logger("updater")

GITHUB_API_URL = "https://api.github.com/repos/exzoncrp/study-supporter/releases/latest"

class UpdaterService:
    def __init__(self):
        self.update_available = False
        self.latest_version = ""
        self.download_url = ""
        self.changelog = ""
        
        self._start_check()

    def _start_check(self):
        threading.Thread(target=self._check, daemon=True, name="UpdaterThread").start()

    def _check(self):
        try:
            req = urllib.request.Request(GITHUB_API_URL, headers={"User-Agent": "StudySupporter/5.0", "Accept": "application/vnd.github.v3+json"})
            with urllib.request.urlopen(req, timeout=8) as r:
                raw = r.read().decode()
                try:
                    data = json.loads(raw)
                except (json.JSONDecodeError, ValueError):
                    log.debug("Updater: GitHub returned invalid JSON, skipping")
                    return
                
                # Tag name is usually something like '.0' or '5.0.0'
                tag_name = data.get("tag_name", "0.0.0").lstrip("vV")
                
                if version.parse(tag_name) > version.parse(VERSION):
                    self.update_available = True
                    self.latest_version = tag_name
                    self.download_url = data.get("html_url", "")
                    self.changelog = data.get("body", "")[:200] + "..."  # Truncated
                    log.info(f"Update available: {tag_name}")
        except Exception as e:
            log.debug(f"Updater check skipped: {e}")

updater = UpdaterService()
