"""Post-repair closure — compliance reassessment, feedback and authorised case closure."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.store.database import DynamicsDatabase
from intune.compliance.engine import CompliancePolicyEngine
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.simulation.state import DeviceSimulationState


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class CaseFinalizationResult:
    status: str
    reason_codes: list[str]
    feedback_id: str | None = None
    compliance_state: str | None = None
    m15_event_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "feedback_id": self.feedback_id,
            "compliance_state": self.compliance_state,
            "m15_event_id": self.m15_event_id,
        }


class CaseResolutionFinalizer:
    def __init__(
        self,
        database: DynamicsDatabase,
        authz: DynamicsAuthorizationEngine | None = None,
    ) -> None:
        self._db = database
        self._authz = authz or DynamicsAuthorizationEngine()
        self._m15 = M15OutboundEventWriter(database)

    def finalize_after_repair(
        self,
        *,
        case_id: str,
        work_order_id: str,
        device_id: str | None,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
        device_simulation_path: Path | None = None,
        simulate_remediation: bool = True,
    ) -> CaseFinalizationResult:
        wo = self._db.get_workorder(work_order_id)
        if not wo:
            return CaseFinalizationResult("failed", ["WORK_ORDER_NOT_FOUND"])
        if wo["status"] not in ("completed", "delayed_completed"):
            return CaseFinalizationResult("failed", ["REPAIR_INCOMPLETE"])

        compliance_state = "unknown"
        if device_id and simulate_remediation:
            sim_path = device_simulation_path or Path(f"/tmp/nova-m14-finalize-{uuid.uuid4().hex}")
            workflow = DeviceLifecycleWorkflow(simulation=DeviceSimulationState(sim_path))
            workflow.simulate_remediation(device_id)
            assess = CompliancePolicyEngine(catalogue=workflow.catalogue).assess(device_id)
            compliance_state = assess.overall_state
            if assess.overall_state != "compliant":
                return CaseFinalizationResult(
                    "failed",
                    ["COMPLIANCE_REASSESSMENT_FAILED"],
                    compliance_state=compliance_state,
                )

        close = self.close_case(
            case_id=case_id,
            work_order_id=work_order_id,
            correlation_id=correlation_id,
            actor_role=actor_role,
            actor_employee_id=actor_employee_id,
            compliance_state=compliance_state,
        )
        if close.status != "success":
            return CaseFinalizationResult(
                close.status,
                close.reason_codes,
                compliance_state=compliance_state,
            )

        feedback_id = self._record_feedback(case_id, correlation_id)
        m15_id = self._emit_m15_closed(case_id, correlation_id)
        return CaseFinalizationResult(
            "success",
            ["CASE_CLOSED"],
            feedback_id=feedback_id,
            compliance_state=compliance_state,
            m15_event_id=m15_id,
        )

    def close_case(
        self,
        *,
        case_id: str,
        work_order_id: str,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
        compliance_state: str,
    ) -> CaseFinalizationResult:
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_case",
            operation="execute",
            actor_employee_id=actor_employee_id,
            owner_employee_id=None,
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        if not decision.permitted:
            return CaseFinalizationResult("denied", decision.reason_codes)

        case = self._db.get_case(case_id)
        if not case:
            return CaseFinalizationResult("failed", ["CASE_NOT_FOUND"])
        if case["status"] not in ("pending_closure", "resolved"):
            return CaseFinalizationResult("failed", ["CASE_NOT_READY_FOR_CLOSURE"])

        wo = self._db.get_workorder(work_order_id)
        if not wo or wo["status"] not in ("completed", "delayed_completed"):
            return CaseFinalizationResult("failed", ["REPAIR_INCOMPLETE"])
        if compliance_state != "compliant" and case.get("device_id"):
            return CaseFinalizationResult("failed", ["COMPLIANCE_REASSESSMENT_FAILED"])

        with self._db.transaction() as conn:
            conn.execute(
                """
                UPDATE d365_case
                SET status = 'closed', resolved_at_utc = ?, row_version = row_version + 1
                WHERE case_id = ? AND status IN ('pending_closure', 'resolved')
                """,
                (_utc_now(), case_id),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_case",
                record_id=case_id,
                actor_employee_id=actor_employee_id,
                operation="close",
                detail={"correlation_id": correlation_id, "work_order_id": work_order_id},
            )
        return CaseFinalizationResult("success", ["CASE_CLOSED"])

    def _record_feedback(self, case_id: str, correlation_id: str) -> str:
        feedback_id = f"FB-{uuid.uuid4().hex[:12].upper()}"
        with self._db.transaction() as conn:
            existing = conn.execute(
                "SELECT feedback_id FROM d365_customer_feedback WHERE case_id = ?",
                (case_id,),
            ).fetchone()
            if existing:
                return existing["feedback_id"]
            conn.execute(
                """
                INSERT INTO d365_customer_feedback(
                    feedback_id, case_id, score, correlation_id, created_at_utc
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (feedback_id, case_id, 4, correlation_id, _utc_now()),
            )
        return feedback_id

    def _emit_m15_closed(self, case_id: str, correlation_id: str) -> str:
        case = self._db.get_case(case_id)
        if not case:
            return ""
        event = M15SalesforceCaseSyncEvent(
            case_id=case_id,
            correlation_id=correlation_id,
            title=case["title"],
            status=case["status"],
            device_id=case.get("device_id"),
            requester_employee_id=case["requester_employee_id"],
        )
        return self._m15.emit_case_sync(event)