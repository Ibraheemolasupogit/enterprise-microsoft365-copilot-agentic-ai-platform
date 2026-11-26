"""Typed outbound integration contracts for M15 — no Salesforce implementation."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from dynamics365.store.database import DynamicsDatabase


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class M15SalesforceCaseSyncEvent:
    """Outbound contract for M15 CRM sync — design-only envelope."""

    case_id: str
    correlation_id: str
    title: str
    status: str
    device_id: str | None
    requester_employee_id: str
    integration_target: str = "salesforce_service_cloud"
    implementation_status: Literal["planned_m15"] = "planned_m15"
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "correlation_id": self.correlation_id,
            "title": self.title,
            "status": self.status,
            "device_id": self.device_id,
            "requester_employee_id": self.requester_employee_id,
            "integration_target": self.integration_target,
            "implementation_status": self.implementation_status,
            "synthetic": self.synthetic,
            "salesforce_record_persisted": False,
        }


class M15OutboundEventWriter:
    def __init__(self, database: DynamicsDatabase) -> None:
        self._db = database

    def emit_case_sync(self, event: M15SalesforceCaseSyncEvent) -> str:
        event_id = f"OUT-{uuid.uuid4().hex[:12].upper()}"
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO d365_outbound_event(
                    event_id, integration_target, event_type, correlation_id,
                    payload_json, created_at_utc
                ) VALUES (?, ?, 'salesforce_case_sync', ?, ?, ?)
                """,
                (
                    event_id,
                    event.integration_target,
                    event.correlation_id,
                    json.dumps(event.to_dict(), sort_keys=True),
                    _utc_now(),
                ),
            )
        return event_id