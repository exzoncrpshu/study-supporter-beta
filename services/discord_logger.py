"""
Discord Logger — Telemetry & Logging via Webhooks

Mega Upgrade:
  - Device ID footer on all embeds
  - Batch queue (5s flush interval, max 10 embeds per message)
  - Rate-limit handling (HTTP 429 → Retry-After)
  - Offline resilience (pending logs saved to disk)
  - Extended log methods: config_change, word_saved, word_deleted,
    notebook_action, feature_open, audio_play, startup_metrics,
    daily_auto_digest
  - Enhanced existing methods: is_cache_hit, module/severity for errors
"""
import urllib.request
import urllib.parse
import json
import base64
import queue
import threading
import datetime
import traceback
import sys
import os
import time
from collections import defaultdict

from infra.logger import get_logger
from infra.device_id import get_short_id
from infra.config import APP_DATA_DIR

log = get_logger("discord_telemetry")


_B64_WEBHOOKS = {
    "translations":  "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4NzQyMDkxNDU5NjQ0NjI4OS8yZmd1dVJXWS1yeXE0dkE4M1U3ei0tNF9zNHF6TjBvQmFBdVdhZml3eHdvUWl0bmdDVmpYV0QxcnNzNjdtb1I2WUFQNA==",
    "errors":        "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4NzQyMTA1ODkyMjQ1MTA5NC9TbHBtMmJxek4wZ0xNN19oemRfbHhGZTBIb3ZHbVFGNUJXSno3Z29FN0xjWFJiZGp0VnlDMUh3bVN1Unhvc2pVX3RHeg==",
    "daily_digest":  "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4NzQyMDk5OTIzMzMwNjgxNy9JMDIyRHIwRFlpU2s5NTQyN0xuV2k4M1FWSXFJanY3WVFtRko1TnQ3SDlDMGVyS0dJNnJzZTFWZVRzTmF2Y2pvU1NUVA==",
    "app_lifecycle": "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4ODU2NzM3MDIxNjkwMjg2Ny96bUxoMGJQUUVYQmxGQ1dRNWNBZGJ3QmNEMkZ6b1ZGX3NuUXd5OU0tQVVIanFCcTZvYlZ6UHRPZXpCaWE2Uy1IUjVqbg==",
    "feature_usage": "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4ODU2NzQ4ODI0NDQ4MjIyOS92UUY1d1BNR1BHQ3hlQ2RFRTNqTjJ3ajZvVDdrdEJaY2VIQklFQ1puODNXM183NFFvMVNFLUFDWDhMMmI4b29RSHRWaA==",
    "performance":   "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4OTkwMTc0OTgyODQ1MjQ4My9SMF8tZlA2VkxpRHlNX3BvN1VPNF83cmFOZFVDeTcwQTJpU2g0OG1CM2FGeWduQWdNRzA0UWlwMUNVVTJSazVMS3ZmYQ==",
    "feedback":      "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTQ4NzQyMDgzMzgzMDkyODQ5OC8yRHZqZzFueG90SC0wdnFuV2thQTdsRkl4ekp5dFE5VnYzOXVaTnNzVTBZZ0pPZS1tQzd1ZnJpM1NEdkpPRGhWb3NOMw=="
}

_PENDING_FILE = os.path.join(APP_DATA_DIR, ".pending_logs.json")
_BATCH_INTERVAL = 5.0      # Flush batched embeds every 5 seconds
_MAX_EMBEDS_PER_MSG = 10   # Discord max
_MAX_QUEUE_SIZE = 100       # Drop old entries if exceeded


def _get_webhook(channel: str) -> str:
    # 1. Environment Variable
    env_key = f"WEBHOOK_{channel.upper()}"
    if env_key in os.environ:
        return os.environ[env_key]
        
    # 2. Local .env file
    env_path = os.path.join(APP_DATA_DIR, ".env")
    if os.path.exists(env_path):
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith(f"{env_key}="):
                        return line.split("=", 1)[1].strip()
        except Exception:
            pass
            
    # 3. Fallback to Obfuscated Default
    try:
        return base64.b64decode(_B64_WEBHOOKS.get(channel, "")).decode("utf-8")
    except Exception:
        return ""


def _now_iso() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"


def _footer() -> dict:
    """Device ID footer for all embeds."""
    return {"text": f"Device: {get_short_id()}"}


class DiscordLogger:
    def __init__(self):
        self._q: queue.Queue = queue.Queue(maxsize=_MAX_QUEUE_SIZE)
        self._stop = threading.Event()
        self._batches: dict[str, list] = defaultdict(list)
        self._last_send: dict[str, float] = {}
        self._thread = threading.Thread(
            target=self._worker, daemon=True, name="DiscordTelemetry"
        )
        self._thread.start()

    # ═══════════════════════════════════════════════════════════════════════
    # ── Translation Logs ──────────────────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def log_translation(self, text: str, result: str, lang: str,
                        duration_ms: int, source: str = "Auto",
                        is_cache_hit: bool = False):
        words = len(text.split())
        word_type = "tek kelime" if words == 1 else f"{words} kelime" if words <= 4 else "cümle"
        cache_tag = "💾 Cache" if is_cache_hit else f"🌐 {source}"

        embed = {
            "title": f"📖 {text[:30]} → {result[:30]}",
            "color": 3447003,
            "fields": [
                {"name": "Dil", "value": lang, "inline": True},
                {"name": "Süre", "value": f"{duration_ms}ms", "inline": True},
                {"name": "Kaynak", "value": cache_tag, "inline": True},
                {"name": "Tip", "value": word_type, "inline": True},
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("translations", embed)

        if duration_ms > 1500:
            self.log_performance("Translation Slow", f"Took {duration_ms}ms for '{text[:20]}'")

    # ═══════════════════════════════════════════════════════════════════════
    # ── Error Logs ────────────────────────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def log_error(self, ctx_msg: str, exc: Exception = None,
                  module: str = "Unknown", user_action: str = ""):
        desc = ctx_msg
        if exc:
            tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            desc = f"```python\n{tb[:1800]}\n```"

        # Severity coloring
        is_critical = exc is not None
        color = 15158332 if is_critical else 15844367  # Red or Orange
        severity = "🔴 Critical" if is_critical else "🟡 Warning"

        fields = [{"name": "Severity", "value": severity, "inline": True}]
        if module != "Unknown":
            fields.append({"name": "Modül", "value": module, "inline": True})
        if user_action:
            fields.append({"name": "Aksiyon", "value": user_action, "inline": True})
            
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory().percent
            fields.append({"name": "Sistem Yükü", "value": f"CPU: %{cpu} | RAM: %{mem}", "inline": False})
        except ImportError:
            pass

        embed = {
            "title": f"⚠️ {ctx_msg[:200]}",
            "description": desc,
            "color": color,
            "fields": fields,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("errors", embed)

    # ═══════════════════════════════════════════════════════════════════════
    # ── Lifecycle Logs ────────────────────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def log_lifecycle(self, event: str, details: str = ""):
        color = 3066993 if "Start" in event else 9807270
        embed = {
            "title": f"🚀 {event}",
            "description": details,
            "color": color,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("app_lifecycle", embed)

    def log_config_change(self, key: str, old_value: str, new_value: str):
        """Log configuration changes (theme, language, etc.)."""
        embed = {
            "title": f"🔧 Config Changed: {key}",
            "color": 3066993,
            "fields": [
                {"name": "Eski", "value": str(old_value)[:50], "inline": True},
                {"name": "Yeni", "value": str(new_value)[:50], "inline": True},
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("app_lifecycle", embed)

    # ═══════════════════════════════════════════════════════════════════════
    # ── Feature Usage Logs ────────────────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def log_usage(self, feature: str):
        embed = {
            "title": f"🎯 Feature: {feature}",
            "color": 16776960,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    def log_feature_open(self, feature_name: str):
        """Log when a window/feature is opened."""
        embed = {
            "title": f"📂 Opened: {feature_name}",
            "color": 16776960,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    def log_word_saved(self, word: str, lang: str, source: str = "ResultWin"):
        """Log when a word is saved to notebook."""
        embed = {
            "title": f"💾 Saved: {word[:30]}",
            "color": 3066993,
            "fields": [
                {"name": "Dil", "value": lang, "inline": True},
                {"name": "Kaynak", "value": source, "inline": True},
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    def log_word_deleted(self, word: str, lang: str):
        """Log when a word is deleted from notebook."""
        embed = {
            "title": f"🗑️ Deleted: {word[:30]}",
            "color": 15158332,
            "fields": [{"name": "Dil", "value": lang, "inline": True}],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    def log_notebook_action(self, action: str, count: int):
        """Log notebook export/import actions."""
        emoji = "📤" if "export" in action.lower() else "📥"
        embed = {
            "title": f"{emoji} Notebook {action}: {count} words",
            "color": 16776960,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    def log_audio_play(self, word: str, success: bool):
        """Log pronunciation playback."""
        status = "✅" if success else "❌"
        embed = {
            "title": f"🔊 Audio {status}: {word[:30]}",
            "color": 3066993 if success else 15844367,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    # ═══════════════════════════════════════════════════════════════════════
    # ── Performance Logs ──────────────────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def log_performance(self, metric: str, details: str):
        embed = {
            "title": f"⏱️ Performance: {metric}",
            "description": details,
            "color": 15844367,
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("performance", embed)

    def log_startup_metrics(self, boot_time_ms: int, word_count: int, cache_size: int):
        """Log application startup performance."""
        embed = {
            "title": "⚡ Startup Metrics",
            "color": 3066993,
            "fields": [
                {"name": "Boot Time", "value": f"{boot_time_ms}ms", "inline": True},
                {"name": "Words", "value": str(word_count), "inline": True},
                {"name": "Cache", "value": str(cache_size), "inline": True},
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("performance", embed)

    # ═══════════════════════════════════════════════════════════════════════
    # ── Feedback & Digest ─────────────────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def log_feedback(self, text: str, contact: str = "Anonymous"):
        embed = {
            "title": "🗣️ Yeni Geri Bildirim!",
            "description": text,
            "color": 10181046,
            "fields": [{"name": "Kullanıcı", "value": contact, "inline": False}],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feedback", embed)

    def log_digest(self, total: int, saved: int, streak: int):
        embed = {
            "title": f"📊 Günlük Rapor — {datetime.date.today().isoformat()}",
            "color": 3066993,
            "fields": [
                {"name": "Toplam Çeviri", "value": str(total), "inline": True},
                {"name": "Kaydedilen", "value": str(saved), "inline": True},
                {"name": "Streak", "value": f"🔥 {streak} gün", "inline": True}
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("daily_digest", embed)

    def log_daily_auto_digest(self, analytics_svc=None):
        """Auto-called at end of day for summary. Requires AnalyticsService."""
        if analytics_svc is None:
            return
        try:
            total = analytics_svc.total_lookups()
            saved = analytics_svc.total_saved()
            streak = analytics_svc.current_streak()
            wotw = analytics_svc.word_of_the_week() or "—"

            embed = {
                "title": f"📊 Auto Digest — {datetime.date.today().isoformat()}",
                "color": 3066993,
                "fields": [
                    {"name": "Toplam Çeviri", "value": str(total), "inline": True},
                    {"name": "Kaydedilen", "value": str(saved), "inline": True},
                    {"name": "Streak", "value": f"🔥 {streak} gün", "inline": True},
                    {"name": "En Çok Aranan", "value": wotw, "inline": True},
                ],
                "footer": _footer(),
                "timestamp": _now_iso()
            }
            self._enqueue("daily_digest", embed)
        except Exception as e:
            log.warning(f"Auto digest failed: {e}")

    # ═══════════════════════════════════════════════════════════════════════
    # ── Internal: Queue + Batch Worker ────────────────────────────────────
    # ═══════════════════════════════════════════════════════════════════════

    def _enqueue(self, channel: str, embed: dict):
        """Add embed to queue. Drop oldest if full."""
        try:
            self._q.put_nowait((channel, embed))
        except queue.Full:
            try:
                self._q.get_nowait()  # Drop oldest
            except queue.Empty:
                pass
            try:
                self._q.put_nowait((channel, embed))
            except queue.Full:
                log.warning("Discord log queue overflow — dropping message")

    def _worker(self):
        """Background worker: drain queue, batch by channel, flush periodically."""
        last_flush = time.monotonic()

        # Load any pending offline logs
        self._load_pending()

        while not self._stop.is_set():
            # Drain queue into per-channel batches
            try:
                while True:
                    channel, embed = self._q.get_nowait()
                    self._batches[channel].append(embed)
                    self._q.task_done()
            except queue.Empty:
                pass

            # Flush if interval elapsed
            now = time.monotonic()
            if (now - last_flush) >= _BATCH_INTERVAL:
                self._flush_all()
                last_flush = now

            time.sleep(0.5)  # Check every 500ms

        # Final flush on shutdown
        try:
            while True:
                channel, embed = self._q.get_nowait()
                self._batches[channel].append(embed)
        except queue.Empty:
            pass
        self._flush_all()

    def _flush_all(self):
        """Send all batched embeds, respecting Discord's 10 embed limit."""
        for channel in list(self._batches.keys()):
            embeds = self._batches.pop(channel, [])
            if not embeds:
                continue

            url = _get_webhook(channel)
            if not url:
                continue

            # Send in chunks of 10
            for i in range(0, len(embeds), _MAX_EMBEDS_PER_MSG):
                chunk = embeds[i:i + _MAX_EMBEDS_PER_MSG]
                success = self._send(url, {"embeds": chunk})
                if not success:
                    # Save to pending file for later retry
                    self._save_pending(channel, chunk)

    def _send(self, url: str, payload: dict) -> bool:
        """HTTP POST to Discord. Handles rate limits."""
        try:
            req = urllib.request.Request(url, method="POST")
            req.add_header('Content-Type', 'application/json')
            req.add_header('User-Agent', 'StudySupporter-Bot/4.1')
            data = json.dumps(payload).encode('utf-8')
            resp = urllib.request.urlopen(req, data=data, timeout=8.0)
            return True
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Rate limited — read Retry-After
                retry_after = float(e.headers.get("Retry-After", "5"))
                log.warning(f"Discord rate limited. Retry after {retry_after}s")
                time.sleep(min(retry_after, 30))
                # Retry once
                try:
                    req = urllib.request.Request(url, method="POST")
                    req.add_header('Content-Type', 'application/json')
                    req.add_header('User-Agent', 'StudySupporter-Bot/4.1')
                    urllib.request.urlopen(req, data=data, timeout=8.0)
                    return True
                except Exception:
                    return False
            else:
                log.warning(f"Discord HTTP error {e.code}: {e.reason}")
                return False
        except Exception as e:
            log.warning(f"Discord send error: {e}")
            return False

    # ── Offline persistence ───────────────────────────────────────────────

    def _save_pending(self, channel: str, embeds: list):
        """Save unsent embeds to disk for later retry."""
        try:
            pending = []
            if os.path.exists(_PENDING_FILE):
                with open(_PENDING_FILE, "r", encoding="utf-8") as f:
                    pending = json.load(f)
            pending.extend([{"channel": channel, "embed": e} for e in embeds])
            # Keep max 200 pending entries
            pending = pending[-200:]
            with open(_PENDING_FILE, "w", encoding="utf-8") as f:
                json.dump(pending, f, ensure_ascii=False)
        except Exception as e:
            log.warning(f"Could not save pending logs: {e}")

    def _load_pending(self):
        """Load and re-enqueue pending offline logs."""
        if not os.path.exists(_PENDING_FILE):
            return
        try:
            with open(_PENDING_FILE, "r", encoding="utf-8") as f:
                pending = json.load(f)
            if pending:
                for item in pending:
                    ch = item.get("channel", "")
                    embed = item.get("embed", {})
                    if ch and embed:
                        self._batches[ch].append(embed)
                log.info(f"Loaded {len(pending)} pending Discord logs")
            # Clear the file
            os.remove(_PENDING_FILE)
        except Exception as e:
            log.warning(f"Could not load pending logs: {e}")

    def shutdown(self):
        self._stop.set()
        self._thread.join(timeout=5.0)

    # ── Learning feature telemetry ───────────────────────────────────

    def log_quiz_complete(self, total: int, correct: int, pct: int):
        """Log quiz session completion."""
        embed = {
            "title": f"📝 Quiz Complete: {correct}/{total} ({pct}%)",
            "color": 3066993 if pct >= 70 else 15158332,
            "fields": [
                {"name": "Total", "value": str(total), "inline": True},
                {"name": "Correct", "value": str(correct), "inline": True},
                {"name": "Score", "value": f"{pct}%", "inline": True},
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)

    def log_match_game_complete(self, elapsed: float, errors: int):
        """Log match game completion."""
        embed = {
            "title": f"🎮 Match Game: {elapsed:.1f}s, {errors} errors",
            "color": 3066993 if errors == 0 else 16776960,
            "fields": [
                {"name": "Time", "value": f"{elapsed:.1f}s", "inline": True},
                {"name": "Errors", "value": str(errors), "inline": True},
            ],
            "footer": _footer(),
            "timestamp": _now_iso()
        }
        self._enqueue("feature_usage", embed)


# Global instance
telemetry = DiscordLogger()
