"""Idempotent consumption of M13 nova_integrationevent records."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.paths import M13_WORKFLOW_DB
from dynamics365.store.database import DynamicsDatabase
from power_platform.store.database import WorkflowDatabase


@dataclass
class M13ConsumptionResult:
    event_id: str
    status: str
    reason_codes: list[str]
    case_id: str | None = None
    idempotent_replay: bool = False
    correlation_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "case_id": self.case_id,
            "idempotent_replay": self.idempotent_replay,
            "correlation_id": self.correlation_id,
        }


class M13IntegrationInbox:
    def __init__(
        self,
        dynamics_db: DynamicsDatabase,
        m13_db_path: Path | None = None,
        case_service: CustomerServiceCaseService | None = None,
    ) -> None:
        self._dynamics = dynamics_db
        self._m13 = WorkflowDatabase(m13_db_path or M13_WORKFLOW_DB)
        self._cases = case_service or CustomerServiceCaseService(dynamics_db)

    def consume_pending(self, *, actor_role: str = "d365_integration") -> list[M13ConsumptionResult]:
        results: list[M13ConsumptionResult] = []
        pending = self._m13.list_integration_events_pending_dynamics()
        for row in pending:
            results.append(self.consume_event(row, actor_role=actor_role))
        return results

    def consume_event(
        self,
        event_row: dict[str, Any],
        *,
        actor_role: str = "d365_integration",
        _test_defer_m13_ack: bool = False,
    ) -> M13ConsumptionResult:
        event_id = event_row["event_id"]
        correlation_id = event_row["correlation_id"]
        payload = json.loads(event_row["payload_json"])
        event_type = event_row["event_type"]

        if event_type != "service_case_create_request":
            self._m13.mark_integration_event_persisted(event_id)
            return M13ConsumptionResult(
                event_id,
                "skipped",
                ["UNSUPPORTED_EVENT_TYPE"],
                correlation_id=correlation_id,
            )

        sr = None
        if payload.get("service_request_id"):
            sr = self._m13.get_service_request(payload["service_request_id"])

        title = (sr or {}).get("title") or payload.get("title") or "Service request from M13"
        category = (sr or {}).get("category") or payload.get("category") or "endpoint_management"
        device_id = (sr or {}).get("device_id") or payload.get("device_id")
        requester = (sr or {}).get("requester_employee_id") or payload.get("requester_employee_id") or "STAFF-SYN-00007"
        business_unit = (sr or {}).get("business_unit_id") or payload.get("business_unit_id") or "BU-SYN-CLINICAL"

        created = self._cases.create_case_from_m13(
            source_event_id=event_id,
            title=title,
            category=category,
            device_id=device_id,
            requester_employee_id=requester,
            owner_employee_id=requester,
            business_unit_id=business_unit,
            correlation_id=correlation_id,
            actor_role=actor_role,
            actor_employee_id="STAFF-SYN-00005",
            actor_business_unit_id="BU-SYN-IT",
        )
        if created.status != "success":
            return M13ConsumptionResult(
                event_id,
                created.status,
                created.reason_codes,
                correlation_id=correlation_id,
            )

        if created.idempotent_replay and not _test_defer_m13_ack:
            marked = self._m13.mark_integration_event_persisted(event_id)
            if not marked:
                with self._m13._connect() as conn:
                    row = conn.execute(
                        "SELECT dynamics_persisted FROM nova_integrationevent WHERE event_id = ?",
                        (event_id,),
                    ).fetchone()
                if row and int(row["dynamics_persisted"]) != 1:
                    return M13ConsumptionResult(
                        event_id,
                        "failed",
                        ["M13_MARK_PERSISTED_FAILED"],
                        case_id=created.case_id,
                        idempotent_replay=True,
                        correlation_id=correlation_id,
                    )

        if _test_defer_m13_ack:
            return M13ConsumptionResult(
                event_id,
                "success",
                ["M13_ACK_DEFERRED_FOR_RETRY"],
                case_id=created.case_id,
                correlation_id=correlation_id,
            )

        marked = self._m13.mark_integration_event_persisted(event_id)
        if not marked and not created.idempotent_replay:
            return M13ConsumptionResult(
                event_id,
                "failed",
                ["M13_MARK_PERSISTED_FAILED"],
                case_id=created.case_id,
                correlation_id=correlation_id,
            )

        return M13ConsumptionResult(
            event_id,
            "success",
            created.reason_codes,
            case_id=created.case_id,
            idempotent_replay=created.idempotent_replay,
            correlation_id=correlation_id,
        )