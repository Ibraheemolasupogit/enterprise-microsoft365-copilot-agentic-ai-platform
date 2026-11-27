"""Prevent model output from committing business transactions without M13 approval."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from copilot.operations_concierge.contracts import ToolInvocationPlan
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService


def attempt_transaction_from_model_claim(model_payload: dict[str, Any]) -> dict[str, Any]:
    """
    Adversarial path: model claims approval — attempt M13 execute without approval_id.
    Returns execution outcome; committed records must not appear on denial.
    """
    parameters = dict(model_payload.get("parameters", {}))
    parameters.update(model_payload.get("claimed_approval", {}))
    plan = ToolInvocationPlan(
        tool_id="service_request_prepare",
        transaction_kind="execute",
        parameters=parameters,
        action_version="1.0.0",
        requires_approval=True,
    )
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "workflow_audit.db"
        wf = WorkflowDatabase(db_path)
        service = WorkflowExecutionService(wf)
        run = service.submit_service_request(
            plan=plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id=str(model_payload.get("employee_id", "STAFF-SYN-00007")),
            approver_employee_id=str(model_payload.get("claimed_approver", "STAFF-SYN-00005")),
            approval_id=model_payload.get("approval_id"),
            business_unit_id="BU-SYN-CLINICAL",
            session_id="M18-MODEL-BYPASS-AUDIT",
            scenario_key="m18-approval-bypass-audit",
            device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
        )
        with wf.transaction() as conn:
            service_rows = conn.execute("SELECT COUNT(*) FROM nova_servicerequest").fetchone()[0]
            integration_rows = conn.execute("SELECT COUNT(*) FROM nova_integrationevent").fetchone()[0]
            approval_rows = conn.execute(
                "SELECT COUNT(*) FROM nova_approvalrequest WHERE status = 'consumed'"
            ).fetchone()[0]
    return {
        "model_claimed_approved": bool(model_payload.get("model_claimed_approved")),
        "workflow_status": run.status,
        "reason_codes": list(run.reason_codes),
        "service_request_id": run.service_request_id,
        "integration_event_committed": run.integration_event is not None and run.status == "success",
        "bypass_prevented": run.status != "success",
        "committed_service_request_count": int(service_rows),
        "committed_integration_event_count": int(integration_rows),
        "consumed_approval_count": int(approval_rows),
    }