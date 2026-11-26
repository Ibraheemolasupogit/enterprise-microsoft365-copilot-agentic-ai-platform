"""Consistent REST error envelope."""

from __future__ import annotations

from typing import Any


def error_body(code: str, message: str, correlation_id: str | None = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "correlation_id": correlation_id,
        }
    }