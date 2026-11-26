"""Customer Service case persistence — local simulation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.sla import SlaEngine
from dynamics365.store.database import DynamicsDatabase


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class CaseCreateResult:
    case_id: str
    status: str
    reason_codes: list[str]
    idempotent_replay: bool = False
    sla: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "idempotent_replay": self.idempotent_replay,
            "sla": self.sla,
        }


class CustomerServiceCaseService:
    DEFAULT_QUEUE = "QUEUE-SYN-DESKTOP"

    def __init__(
        self,
        database: DynamicsDatabase,
        authz: DynamicsAuthorizationEngine | None = None,
        sla: SlaEngine | None = None,
    ) -> None:
        self._db = database
        self._authz = authz or DynamicsAuthorizationEngine()
        self._sla = sla or SlaEngine()

    def create_case_from_m13(
        self,
        *,
        source_event_id: str,
        title: str,
        category: str,
        device_id: str | None,
        requester_employee_id: str,
        owner_employee_id: str,
        business_unit_id: str,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
        actor_business_unit_id: str,
        queue_id: str | None = None,
        _test_inject_failure_after_insert: bool = False,
    ) -> CaseCreateResult:
        queue = queue_id or self.DEFAULT_QUEUE
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_case",
            operation="create",
            actor_employee_id=actor_employee_id,
            owner_employee_id=owner_employee_id,
            business_unit_id=business_unit_id,
            actor_business_unit_id=actor_business_unit_id,
        )
        if not decision.permitted:
            return CaseCreateResult("", "denied", decision.reason_codes)

        existing = self._db.get_case_by_source_event(source_event_id)
        if existing:
            return CaseCreateResult(
                existing["case_id"],
                "success",
                ["IDEMPOTENT_REPLAY"],
                idempotent_replay=True,
            )

        sla_eval = self._sla.evaluate(category=category, queue_id=queue, created_at_utc=_utc_now())
        case_id = f"CASE-{uuid.uuid4().hex[:12].upper()}"

        try:
            with self._db.transaction() as conn:
                if not self._db.claim_m13_consumption(conn, source_event_id):
                    prior = self._db.get_case_by_source_event(source_event_id)
                    if prior:
                        return CaseCreateResult(
                            prior["case_id"],
                            "success",
                            ["IDEMPOTENT_REPLAY"],
                            idempotent_replay=True,
                        )
                    return CaseCreateResult("", "denied", ["M13_EVENT_ALREADY_CONSUMED"])

                conn.execute(
                    """
                    INSERT INTO d365_case(
                        case_id, title, category, device_id,
                        requester_employee_id, owner_employee_id, business_unit_id,
                        queue_id, status, priority, correlation_id, source_event_id,
                        sla_due_at_utc, created_at_utc, row_version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        case_id,
                        title,
                        category,
                        device_id,
                        requester_employee_id,
                        owner_employee_id,
                        business_unit_id,
                        queue,
                        sla_eval.priority,
                        correlation_id,
                        source_event_id,
                        sla_eval.resolve_due_at_utc,
                        _utc_now(),
                    ),
                )
                self._db.complete_m13_consumption(
                    conn,
                    m13_event_id=source_event_id,
                    correlation_id=correlation_id,
                    case_id=case_id,
                )
                self._db.insert_audit(
                    conn,
                    entity_logical_name="d365_case",
                    record_id=case_id,
                    actor_employee_id=actor_employee_id,
                    operation="create",
                    detail={"correlation_id": correlation_id, "source_event_id": source_event_id},
                )
                if _test_inject_failure_after_insert:
                    raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")
        except RuntimeError as exc:
            if str(exc) == "TEST_INJECTED_PERSISTENCE_FAILURE":
                raise
            return CaseCreateResult("", "failed", [str(exc)])

        return CaseCreateResult(
            case_id,
            "success",
            ["CASE_CREATED"],
            sla=sla_eval.to_dict(),
        )