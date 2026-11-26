"""Executable local business workflows bound to M12 action contracts."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import M14ServiceCaseRequest, ToolInvocationPlan
from intune.contracts import ServiceCaseContractStub
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from power_platform.authorization import DataverseAuthorizationEngine
from power_platform.store.database import WorkflowDatabase

ROLE_TO_DATAVERSE: dict[str, str] = {
    "ROLE-EMPLOYEE": "nova_employee",
    "ROLE-HELPDESK": "nova_helpdesk",
    "ROLE-SERVICE-DESK-LEAD": "nova_approver",
}


@dataclass
class WorkflowRunResult:
    status: str
    reason_codes: list[str]
    service_request_id: str | None = None
    requisition_id: str | None = None
    execution_id: str | None = None
    correlation_id: str | None = None
    approval_id: str | None = None
    integration_event: dict[str, Any] | None = None
    idempotent_replay: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "service_request_id": self.service_request_id,
            "requisition_id": self.requisition_id,
            "execution_id": self.execution_id,
            "correlation_id": self.correlation_id,
            "integration_event": self.integration_event,
            "idempotent_replay": self.idempotent_replay,
            "dynamics_persisted": False,
        }


class WorkflowExecutionService:
    """Connects M12 validated actions to durable workflow persistence."""

    def _validate_idempotent_replay(
        self,
        *,
        idempotency_key: str,
        requester_employee_id: str,
        plan: ToolInvocationPlan,
        owner_employee_id: str,
        business_unit_id: str,
        table_logical_name: str,
        role_logical_name: str,
    ) -> tuple[bool, list[str]]:
        action = self._db.get_action_request_by_idempotency(idempotency_key)
        if not action:
            return False, ["IDEMPOTENT_ACTION_NOT_FOUND"]
        if action["requester_employee_id"] != requester_employee_id:
            return False, ["IDEMPOTENT_REPLAY_ACTOR_DENIED"]
        stored_params = json.loads(action["parameters_json"])
        if stored_params != plan.parameters:
            return False, ["IDEMPOTENT_REPLAY_PARAMETER_MISMATCH"]
        decision = self._auth.authorize(
            role_logical_name=role_logical_name,
            table_logical_name=table_logical_name,
            operation="execute",
            actor_employee_id=requester_employee_id,
            owner_employee_id=owner_employee_id,
            business_unit_id=business_unit_id,
            actor_business_unit_id=business_unit_id,
        )
        if not decision.permitted:
            return decision.permitted, decision.reason_codes
        return True, []

    def __init__(self, database: WorkflowDatabase) -> None:
        self._db = database
        backend = SqliteApprovalBackend(database)
        self._authz = TransactionAuthorizationEngine(approval_backend=backend)
        self._auth = DataverseAuthorizationEngine()

    def correlation_id(
        self,
        *,
        session_id: str,
        device_id: str | None,
        scenario_key: str,
    ) -> str:
        raw = f"{scenario_key}|{session_id}|{device_id or 'none'}"
        return f"CORR-M13-{uuid.uuid5(uuid.NAMESPACE_URL, raw).hex[:16]}"

    def submit_service_request(
        self,
        *,
        plan: ToolInvocationPlan,
        role_id: str,
        requester_employee_id: str,
        approver_employee_id: str,
        approval_id: str | None,
        business_unit_id: str,
        session_id: str,
        scenario_key: str = "service_request",
        device_evidence_ref: str | None = None,
        user_message: str = "",
        auto_approve: bool = False,
    ) -> WorkflowRunResult:
        owner = requester_employee_id
        idempotency_key = plan.parameters.get("idempotency_key")
        role_logical = ROLE_TO_DATAVERSE.get(role_id, "nova_employee")
        if idempotency_key:
            existing = self._db.find_workflow_by_idempotency(idempotency_key)
            if existing:
                ok, reasons = self._validate_idempotent_replay(
                    idempotency_key=idempotency_key,
                    requester_employee_id=requester_employee_id,
                    plan=plan,
                    owner_employee_id=owner,
                    business_unit_id=business_unit_id,
                    table_logical_name="nova_servicerequest",
                    role_logical_name=role_logical,
                )
                if not ok:
                    return WorkflowRunResult("denied", reasons)
                events = self._db.integration_events_for_correlation(existing["correlation_id"])
                return WorkflowRunResult(
                    "success",
                    ["IDEMPOTENT_REPLAY"],
                    service_request_id=existing["entity_id"],
                    execution_id=existing["execution_id"],
                    correlation_id=existing["correlation_id"],
                    integration_event=events[-1] if events else None,
                    idempotent_replay=True,
                )
        decision = self._auth.authorize(
            role_logical_name=role_logical,
            table_logical_name="nova_servicerequest",
            operation="create",
            actor_employee_id=requester_employee_id,
            owner_employee_id=owner,
            business_unit_id=business_unit_id,
            actor_business_unit_id=business_unit_id,
        )
        if not decision.permitted:
            return WorkflowRunResult("denied", decision.reason_codes)

        correlation_id = self.correlation_id(
            session_id=session_id,
            device_id=plan.parameters.get("device_id"),
            scenario_key=scenario_key,
        )

        if not approval_id:
            approval, reasons = self._authz.create_approval_request(
                plan=plan,
                requester_employee_id=requester_employee_id,
                approver_employee_id=approver_employee_id,
                resource_id=plan.parameters.get("device_id"),
            )
            if not approval:
                return WorkflowRunResult("denied", reasons)
            approval_id = approval.approval_id
            if auto_approve:
                status, approve_reasons = self._authz.approve(
                    approval_id=approval_id,
                    approver_employee_id=approver_employee_id,
                    expected_fingerprint=approval.fingerprint,
                )
                if status != "approved":
                    return WorkflowRunResult("denied", approve_reasons)

        valid, reasons = self._authz.validate_execution(
            approval_id=approval_id,
            executor_employee_id=requester_employee_id,
            plan=plan,
        )
        if not valid:
            return WorkflowRunResult("denied", reasons, approval_id=approval_id)

        stub = ServiceCaseContractStub(
            case_id=f"CASE-SYN-M13-{uuid.uuid4().hex[:8].upper()}",
            title=plan.parameters.get("title", "Service request"),
            category=plan.parameters.get("category", "general"),
            device_id=plan.parameters.get("device_id", "UNSPECIFIED"),
            requester_employee_id=requester_employee_id,
            status="submitted",
            queue_id="QUEUE-SYN-DESKTOP",
        )
        m14 = M14ServiceCaseRequest(stub=stub).to_dict()
        m14["device_evidence_ref"] = device_evidence_ref
        m14["m12_session_id"] = session_id

        entity_id, execution_id, exec_reasons = self._db.execute_service_request_workflow(
            approval_id=approval_id,
            title=plan.parameters.get("title", "Service request"),
            category=plan.parameters.get("category", "general"),
            device_id=plan.parameters.get("device_id"),
            requester_employee_id=requester_employee_id,
            business_unit_id=business_unit_id,
            owner_employee_id=owner,
            tool_id=plan.tool_id,
            action_version=plan.action_version,
            parameters=plan.parameters,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            m14_payload=m14,
        )
        if "IDEMPOTENT_REPLAY" in exec_reasons:
            events = self._db.integration_events_for_correlation(correlation_id)
            return WorkflowRunResult(
                "success",
                exec_reasons,
                service_request_id=entity_id,
                execution_id=execution_id,
                correlation_id=correlation_id,
                integration_event=events[-1] if events else None,
                idempotent_replay=True,
            )
        if not entity_id:
            return WorkflowRunResult("error", exec_reasons)

        events = self._db.integration_events_for_correlation(correlation_id)
        return WorkflowRunResult(
            "success",
            [],
            service_request_id=entity_id,
            execution_id=execution_id,
            correlation_id=correlation_id,
            approval_id=approval_id,
            integration_event=events[-1] if events else None,
        )

    def submit_procurement(
        self,
        *,
        plan: ToolInvocationPlan,
        role_id: str,
        requester_employee_id: str,
        approver_employee_id: str,
        approval_status: str,
        business_unit_id: str,
        amount_gbp_est: float,
        session_id: str,
    ) -> WorkflowRunResult:
        if approval_status in ("rejected", "cancelled", "expired"):
            return WorkflowRunResult(approval_status, [f"APPROVAL_{approval_status.upper()}"])

        owner = requester_employee_id
        decision = self._auth.authorize(
            role_logical_name="nova_procurement_requester",
            table_logical_name="nova_purchaserequisition",
            operation="create",
            actor_employee_id=requester_employee_id,
            owner_employee_id=owner,
            business_unit_id=business_unit_id,
            actor_business_unit_id=business_unit_id,
        )
        if not decision.permitted:
            return WorkflowRunResult("denied", decision.reason_codes)

        item_id = plan.parameters.get("item_id", "INV-SYN-LAPTOP-14")
        quantity = int(plan.parameters.get("quantity", 1))
        cost_centre_id = plan.parameters.get("cost_centre_id", "CC-SYN-4401")
        requisition_id = plan.parameters.get("requisition_id", f"REQ-SYN-{uuid.uuid4().hex[:8].upper()}")
        idempotency_key = plan.parameters.get("idempotency_key")
        if idempotency_key:
            existing = self._db.find_workflow_by_idempotency(idempotency_key)
            if existing:
                ok, reasons = self._validate_idempotent_replay(
                    idempotency_key=idempotency_key,
                    requester_employee_id=requester_employee_id,
                    plan=plan,
                    owner_employee_id=owner,
                    business_unit_id=business_unit_id,
                    table_logical_name="nova_purchaserequisition",
                    role_logical_name="nova_procurement_requester",
                )
                if not ok:
                    return WorkflowRunResult("denied", reasons)
                events = self._db.integration_events_for_correlation(existing["correlation_id"])
                return WorkflowRunResult(
                    "success",
                    ["IDEMPOTENT_REPLAY"],
                    requisition_id=existing["entity_id"],
                    execution_id=existing["execution_id"],
                    correlation_id=existing["correlation_id"],
                    integration_event=events[-1] if events else None,
                    idempotent_replay=True,
                )
        correlation_id = self.correlation_id(
            session_id=session_id,
            device_id=None,
            scenario_key="procurement",
        )

        approval, reasons = self._authz.create_approval_request(
            plan=plan,
            requester_employee_id=requester_employee_id,
            approver_employee_id=approver_employee_id,
            resource_id=item_id,
        )
        if not approval:
            return WorkflowRunResult("denied", reasons)

        if approval_status == "approved":
            self._authz.approve(
                approval_id=approval.approval_id,
                approver_employee_id=approver_employee_id,
                expected_fingerprint=approval.fingerprint,
            )
        elif approval_status == "pending":
            return WorkflowRunResult("awaiting_approval", ["APPROVAL_PENDING"])

        valid, v_reasons = self._authz.validate_execution(
            approval_id=approval.approval_id,
            executor_employee_id=requester_employee_id,
            plan=plan,
        )
        if not valid:
            return WorkflowRunResult("denied", v_reasons)

        entity_id, execution_id, exec_reasons = self._db.execute_procurement_workflow(
            approval_id=approval.approval_id,
            item_id=item_id,
            quantity=quantity,
            cost_centre_id=cost_centre_id,
            amount_gbp_est=amount_gbp_est,
            requester_employee_id=requester_employee_id,
            business_unit_id=business_unit_id,
            owner_employee_id=owner,
            tool_id=plan.tool_id,
            action_version=plan.action_version,
            parameters=plan.parameters,
            requisition_id=requisition_id,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
        if not entity_id:
            return WorkflowRunResult("error", exec_reasons)

        events = self._db.integration_events_for_correlation(correlation_id)
        return WorkflowRunResult(
            "success",
            exec_reasons,
            requisition_id=entity_id,
            execution_id=execution_id,
            correlation_id=correlation_id,
            integration_event=events[-1] if events else None,
            idempotent_replay="IDEMPOTENT_REPLAY" in exec_reasons,
        )

    def inventory_validation(self, item_id: str, quantity: int) -> tuple[bool, list[str]]:
        """Read-only financial/inventory gate — canonical M4 not mutated."""
        if quantity < 1:
            return False, ["INVALID_QUANTITY"]
        allowed = {"INV-SYN-LAPTOP-14", "INV-SYN-DOCK-01", "INV-SYN-MONITOR-27"}
        if item_id not in allowed:
            return False, ["ITEM_NOT_IN_APPROVED_CATALOGUE"]
        return True, []