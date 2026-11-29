"""Structured JSON logging with redaction for the custom application runtime."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone
from typing import Any


_REDACT_PATTERNS = (
    (re.compile(r"FIXTURE-[A-Z0-9-]+", re.I), "[REDACTED_FIXTURE]"),
    (re.compile(r"Bearer\s+\S+", re.I), "Bearer [REDACTED]"),
    (re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I), "[REDACTED_UUID]"),
)


def redact_text(value: str) -> str:
    out = value
    for pattern, replacement in _REDACT_PATTERNS:
        out = pattern.sub(replacement, out)
    return out


def redact_structure(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: redact_structure(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_structure(v) for v in obj]
    if isinstance(obj, str):
        return redact_text(obj)
    return obj


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_text(record.getMessage()),
        }
        if hasattr(record, "nova_fields"):
            payload.update(redact_structure(record.nova_fields))  # type: ignore[attr-defined]
        return json.dumps(payload, sort_keys=True)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("nova.custom_app")
    if logger.handlers:
        return logger
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def log_event(logger: logging.Logger, message: str, **fields: Any) -> None:
    record = logger.makeRecord(logger.name, logging.INFO, __file__, 0, message, (), None)
    record.nova_fields = fields  # type: ignore[attr-defined]
    logger.handle(record)