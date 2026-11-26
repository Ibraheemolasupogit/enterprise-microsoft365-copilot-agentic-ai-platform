"""Structured audit records for tool and REST invocations."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ToolAuditRecord:
    execution_id: str
    correlation_id: str | None
    transport: str
    tool_name: str
    outcome: str
    reason_codes: list[str] = field(default_factory=list)
    latency_ms: float | None = None
    identity: dict[str, Any] | None = None
    timestamp_utc: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "correlation_id": self.correlation_id,
            "transport": self.transport,
            "tool_name": self.tool_name,
            "outcome": self.outcome,
            "reason_codes": self.reason_codes,
            "latency_ms": self.latency_ms,
            "identity": self.identity,
            "timestamp_utc": self.timestamp_utc,
        }


class AuditLog:
    def __init__(self) -> None:
        self._records: list[ToolAuditRecord] = []

    def append(self, record: ToolAuditRecord) -> None:
        self._records.append(record)

    def list_records(self) -> list[dict[str, Any]]:
        return [r.to_dict() for r in self._records]

    def new_execution_id(self) -> str:
        return f"EX-{uuid.uuid4().hex[:12].upper()}"


GLOBAL_AUDIT_LOG = AuditLog()