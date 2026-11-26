"""In-memory orchestration audit buffer for evidence generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AuditRecord:
    event_type: str
    payload: dict[str, Any]


class OrchestrationAuditLog:
    def __init__(self) -> None:
        self._records: list[AuditRecord] = []

    def record(self, event_type: str, payload: dict[str, Any]) -> None:
        self._records.append(AuditRecord(event_type=event_type, payload=payload))

    def list_records(self) -> list[dict[str, Any]]:
        return [{"event_type": r.event_type, "payload": r.payload} for r in self._records]

    def reset(self) -> None:
        self._records.clear()


GLOBAL_ORCHESTRATION_AUDIT = OrchestrationAuditLog()