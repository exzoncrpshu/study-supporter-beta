"""
Structured JSON logger with rotating files.
Async writes via QueueHandler — never blocks UI thread.
Zero remote telemetry.
"""
import logging
import logging.handlers
import json
import os
import queue
import datetime
from infra.config import CRASH_LOG, APP_DATA_DIR

LOG_FILE = os.path.join(APP_DATA_DIR, "app.log")

_queue: queue.Queue = queue.Queue(-1)
_listener: logging.handlers.QueueListener | None = None


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts":    datetime.datetime.utcnow().isoformat(),
            "level": record.levelname,
            "msg":   record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging() -> logging.Logger:
    global _listener

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(_JsonFormatter())

    # Queue handler for async writes
    queue_handler = logging.handlers.QueueHandler(_queue)
    _listener = logging.handlers.QueueListener(_queue, file_handler, respect_handler_level=True)
    _listener.start()

    root = logging.getLogger("StudySupporter")
    root.setLevel(logging.DEBUG)
    root.addHandler(queue_handler)
    return root


def get_logger(name: str = "StudySupporter") -> logging.Logger:
    return logging.getLogger(name)


def shutdown():
    if _listener:
        _listener.stop()

# Alias for backward compatibility and to fix ImportError in reader_window.py
log = get_logger()
