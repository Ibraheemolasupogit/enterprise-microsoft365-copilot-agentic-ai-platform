"""Sanitised audit logging for Graph operations."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

SECRET_PATTERN = re.compile(r"(token|secret|password|bearer)", re.I)


@dataclass
class AuditLog:
    entries: list[dict[str, Any]] = field(default_factory=list)

    def record(
        self,
        *,
        correlation_id: str,
        operation: str,
        provider: str,
        status: str,
        detail: dict[str, Any] | None = None,
    ) -> None:
        safe_detail = self._sanitize(detail or {})
        self.entries.append(
            {
                "correlation_id": correlation_id,
                "operation": operation,
                "provider": provider,
                "status": status,
                "detail": safe_detail,
            }
        )

    def _sanitize(self, data: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in data.items():
            if SECRET_PATTERN.search(k):
                out[k] = "<redacted>"
            elif isinstance(v, dict):
                out[k] = self._sanitize(v)
            else:
                out[k] = v
        return out

    def to_json(self) -> str:
        return json.dumps(self.entries, indent=2, sort_keys=True) + "\n"