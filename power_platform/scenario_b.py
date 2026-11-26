"""Scenario B — M12 Operations Concierge with M13 durable workflow (clinical laptop)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization
from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.scenario_b import OperationsConciergeScenarioB
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from power_platform.paths import WORKFLOW_DB
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService


class PowerPlatformScenarioB:
    SCENARIO_KEY = "SCEN-B-laptop-lifecycle"
    DEVICE_EVIDENCE_REF = "intune/output/scenario_b_endpoint_evidence.json"

    def __init__(self, database: WorkflowDatabase | None = None) -> None:
        self._db = database or WorkflowDatabase(WORKFLOW_DB)
        self._workflow = WorkflowExecutionService(self._db)
        self._concierge = OperationsConciergeScenarioB()

    def run(self) -> dict[str, Any]:
        session_id = f"OPS-SESS-{uuid.uuid4().hex[:12]}"
        concierge = self._concierge.run_from_message(
            "My clinical laptop DEV-SYN-00007 failed and I cannot access ward systems",
            persona_key="clinical_employee",
        )

        plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="execute",
            parameters={
                "title": "Clinical laptop failure — ward support",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": "scen-b-m13-service-request",
            },
            action_version="1.0.0",
            requires_approval=True,
        )

        m13_primary = self._workflow.submit_service_request(
            plan=plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            approval_id=None,
            business_unit_id="BU-SYN-CLINICAL",
            session_id=session_id,
            scenario_key=self.SCENARIO_KEY,
            device_evidence_ref=self.DEVICE_EVIDENCE_REF,
            auto_approve=True,
        )

        duplicate = self._workflow.submit_service_request(
            plan=plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            approval_id=None,
            business_unit_id="BU-SYN-CLINICAL",
            session_id=session_id,
            scenario_key=self.SCENARIO_KEY,
            device_evidence_ref=self.DEVICE_EVIDENCE_REF,
            auto_approve=True,
        )

        cross_user_approval, _ = self._workflow._authz.create_approval_request(
            plan=plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert cross_user_approval
        self._workflow._authz.approve(
            approval_id=cross_user_approval.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=cross_user_approval.fingerprint,
        )
        unauthorized_plan = ToolInvocationPlan(
            tool_id=plan.tool_id,
            transaction_kind=plan.transaction_kind,
            parameters={**plan.parameters, "idempotency_key": "scen-b-m13-unauthorized"},
            action_version=plan.action_version,
            requires_approval=plan.requires_approval,
        )
        unauthorized = self._workflow.submit_service_request(
            plan=unauthorized_plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id="STAFF-SYN-00001",
            approver_employee_id="STAFF-SYN-00005",
            approval_id=cross_user_approval.approval_id,
            business_unit_id="BU-SYN-CLINICAL",
            session_id=session_id,
            scenario_key=self.SCENARIO_KEY,
        )

        correlation_id = m13_primary.correlation_id
        audit = []
        if m13_primary.service_request_id:
            audit = self._db.list_audit_for_entity(m13_primary.service_request_id)

        m2 = build_report()
        rollout = CopilotRolloutAuthorization().authorise(
            m2_gate_passed=m2["copilot_readiness"]["readiness_gate_passed"],
            blocker_count=m2["copilot_readiness"]["blockers"]["blocker_count"],
            maturity_score=m2["maturity"]["overall_maturity_score"],
            human_change_approval=False,
            live_licence_assignment_requested=False,
        )

        passed = (
            concierge.get("passed")
            and m13_primary.status == "success"
            and duplicate.idempotent_replay
            and unauthorized.status == "denied"
            and "CROSS_USER_EXECUTION_FORBIDDEN" in unauthorized.reason_codes
        )

        return {
            "scenario_key": self.SCENARIO_KEY,
            "synthetic": True,
            "milestone": "M13",
            "passed": passed,
            "correlation_id": correlation_id,
            "correlation_links": {
                "m7_device_evidence": self.DEVICE_EVIDENCE_REF,
                "m7_device_id": SCENARIO_B_DEVICE,
                "m12_concierge_session": session_id,
                "m13_workflow_execution_id": m13_primary.execution_id,
                "m13_service_request_id": m13_primary.service_request_id,
            },
            "m12_concierge_steps": concierge.get("steps"),
            "m13_workflow_result": m13_primary.to_dict(),
            "m13_duplicate_path": duplicate.to_dict(),
            "m13_unauthorized_path": unauthorized.to_dict(),
            "m13_audit_sample": audit[:3],
            "m14_integration_event": m13_primary.integration_event,
            "dynamics_case_persisted": False,
            "live_power_platform_executed": False,
            "rollout_authorization": rollout.to_dict(),
            "failure_paths_exercised": {
                "duplicate_submission": duplicate.idempotent_replay,
                "unauthorized_executor": unauthorized.status == "denied",
            },
        }