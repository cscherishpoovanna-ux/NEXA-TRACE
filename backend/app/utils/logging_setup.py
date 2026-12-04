"""
backend/app/utils/logging_setup.py
Structured logging configuration for the Flask application.
"""

import logging
import sys
from typing import Any


class JSONFormatter(logging.Formatter):
    """Simple JSON-line formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        import json
        import traceback

        log_obj: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        }
        if record.exc_info:
            log_obj["exception"] = traceback.format_exception(*record.exc_info)
        return json.dumps(log_obj)


def configure_logging(log_level: str = "DEBUG") -> None:
    """Configure root logger with JSON output to stdout."""
    level = getattr(logging, log_level.upper(), logging.DEBUG)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(JSONFormatter())

    root = logging.getLogger()
    root.setLevel(level)
    # Remove default handlers to avoid duplicate output
    root.handlers = []
    root.addHandler(handler)

