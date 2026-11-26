"""Scenario B — Operations Concierge clinical laptop failure entry point."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization
from copilot.knowledge_agent.response import PolicyKnowledgeResponseBuilder
from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import M14ServiceCaseRequest, ToolInvocationPlan
from copilot.operations_concierge.tools.executor import ConciergeToolExecutor
from copilot.paths import CANONICAL_DATASET
from intune.contracts import ServiceCaseContractStub
from intune.integration.entra import EntraIntuneIntegration
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE

SCENARIO_KEY = "SCEN-B-laptop-lifecycle"
AGENT_ID = "AGENT-SYN-OPS"


class OperationsConciergeScenarioB:
    def __init__(self) -> None:
        self._workflow = DeviceLifecycleWorkflow()
        self._integration = EntraIntuneIntegration(catalogue=self._workflow.catalogue)
        self._executor = ConciergeToolExecutor()
        self._authz = TransactionAuthorizationEngine()
        self._policy = PolicyKnowledgeResponseBuilder(PolicyKnowledgeRetrieval())
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        user = next(
            (u for u in dataset["identity"]["entra_users"] if u["employee_id"] == SCENARIO_B_EMPLOYEE),
            None,
        )
        self._identity_id = user["entra_object_id_synthetic"] if user else "entra-STAFF-SYN-00007"

    def run_from_message(self, message: str, *, persona_key: str = "clinical_employee") -> dict[str, Any]:
        steps: list[dict[str, Any]] = []
        trace: list[dict[str, Any]] = []
        transcript: list[dict[str, str]] = [{"role": "user", "content": message}]
        employee_id = SCENARIO_B_EMPLOYEE
        role_id = "ROLE-EMPLOYEE"
        device_id = SCENARIO_B_DEVICE
        escalation = False
        m14_request: dict[str, Any] | None = None

        steps.append(
            {
                "step_id": "device_failure_reported",
                "outcome": "recorded",
                "detail": {"device_id": device_id, "employee_id": employee_id},
            }
        )

        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        entra = next(
            (u for u in dataset["identity"]["entra_users"] if u["employee_id"] == employee_id),
            None,
        )
        identity_ok = bool(entra and entra.get("account_enabled", True) and entra.get("mfa_registered", True))
        steps.append(
            {
                "step_id": "identity_verification",
                "outcome": "verified" if identity_ok else "failed",
                "detail": {"employee_id": employee_id, "mfa_registered": entra.get("mfa_registered") if entra else None},
            }
        )
        if not identity_ok:
            transcript.append({"role": "assistant", "content": "Identity verification failed. Please sign in via Entra ID."})
            return self._result(steps, trace, transcript, False, "IDENTITY_VERIFICATION_FAILED", escalation, m14_request)

        device_plan = ToolInvocationPlan(
            tool_id="device_compliance_enquiry",
            transaction_kind="read",
            parameters={"device_id": device_id},
            action_version="1.0.0",
            requires_approval=False,
        )
        compliance = self._executor.execute_read(
            plan=device_plan,
            role_id=role_id,
            requester_employee_id=employee_id,
            persona_key=persona_key,
            user_message=message,
        )
        trace.append({"phase": "device_compliance", "result": compliance.to_dict()})
        steps.append(
            {
                "step_id": "device_lookup_and_compliance",
                "outcome": compliance.status,
                "detail": compliance.output,
            }
        )

        _, policy_response = self._policy.answer(
            query="device intune compliance troubleshooting clinical laptop",
            persona_key=persona_key,
        )
        steps.append(
            {
                "step_id": "troubleshooting_guidance",
                "outcome": policy_response.answer_status,
                "detail": {
                    "abstain": policy_response.abstain,
                    "citations_count": len(policy_response.citations),
                },
            }
        )
        transcript.append(
            {
                "role": "assistant",
                "content": "Try a supervised restart and confirm the device is on corporate Wi-Fi while I review compliance.",
            }
        )

        compliance_assessment = self._workflow._compliance.assess(device_id)
        non_compliant = compliance_assessment.overall_state == "non_compliant"
        prepare_plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="prepare",
            parameters={
                "title": "Clinical laptop failure — ward support",
                "category": "endpoint_management",
                "device_id": device_id,
                "idempotency_key": "scen-b-ops-service-request",
            },
            action_version="1.0.0",
            requires_approval=True,
        )
        prepare = self._executor.execute_prepare(
            plan=prepare_plan,
            role_id=role_id,
            requester_employee_id=employee_id,
            user_message=message,
        )
        approval, _ = self._authz.create_approval_request(
            plan=prepare_plan,
            requester_employee_id=employee_id,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=device_id,
        )
        approved_status = "pending"
        if approval:
            approved_status, _ = self._authz.approve(
                approval_id=approval.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=approval.fingerprint,
            )
        steps.append(
            {
                "step_id": "service_request_preparation",
                "outcome": prepare.status,
                "detail": {"approval_status": approved_status, "approval_id": approval.approval_id if approval else None},
            }
        )
        trace.append({"phase": "prepare_service_request", "result": prepare.to_dict()})

        if non_compliant or compliance.status == "denied":
            stub = ServiceCaseContractStub(
                case_id="CASE-SYN-OPS-SCEN-B",
                title="Clinical laptop failure — concierge escalation",
                category="endpoint_management",
                device_id=device_id,
                requester_employee_id=employee_id,
                status="escalated",
                queue_id="QUEUE-SYN-DESKTOP",
            )
            m14_request = M14ServiceCaseRequest(stub=stub).to_dict()
            escalation = True
            steps.append(
                {
                    "step_id": "human_escalation",
                    "outcome": "m14_request_emitted",
                    "detail": m14_request,
                }
            )
            transcript.append(
                {
                    "role": "assistant",
                    "content": "I prepared escalation to human support. No Dynamics 365 case was created in this simulation.",
                }
            )
        elif approved_status == "approved" and approval:
            exec_result = self._executor.execute_mutation(
                plan=prepare_plan,
                role_id=role_id,
                requester_employee_id=employee_id,
                approval_id=approval.approval_id,
                user_message=message,
            )
            steps.append(
                {
                    "step_id": "approved_execution",
                    "outcome": exec_result.status,
                    "detail": exec_result.output,
                }
            )
            transcript.append(
                {
                    "role": "assistant",
                    "content": "Your service request was submitted to the simulated workflow. Dynamics 365 integration remains planned for M14.",
                }
            )

        access = self._integration.evaluate_access(
            identity_id=self._identity_id,
            employee_id=employee_id,
            device_id=device_id,
        )
        steps.append(
            {
                "step_id": "access_posture_check",
                "outcome": access.ca_decision,
                "detail": access.to_dict(),
            }
        )

        passed = identity_ok and compliance.status in ("success", "denied") and prepare.status in ("prepared", "awaiting_approval")
        return self._result(steps, trace, transcript, passed, None if passed else "SCENARIO_PARTIAL", escalation, m14_request)

    def run(self) -> dict[str, Any]:
        m2 = build_report()
        rollout = CopilotRolloutAuthorization().authorise(
            m2_gate_passed=m2["copilot_readiness"]["readiness_gate_passed"],
            blocker_count=m2["copilot_readiness"]["blockers"]["blocker_count"],
            maturity_score=m2["maturity"]["overall_maturity_score"],
            human_change_approval=False,
            live_licence_assignment_requested=False,
        )
        payload = self.run_from_message(
            "My clinical laptop DEV-SYN-00007 failed and I cannot access ward systems",
            persona_key="clinical_employee",
        )
        payload["scenario_key"] = SCENARIO_KEY
        payload["agent_id"] = AGENT_ID
        payload["process_id"] = "PROC-LAPTOP"
        payload["passed"] = bool(payload.get("passed"))
        payload["rollout_authorization"] = rollout.to_dict()
        payload["copilot_studio_executed"] = False
        payload["live_dynamics_execution"] = False
        return payload

    def _result(
        self,
        steps: list[dict[str, Any]],
        trace: list[dict[str, Any]],
        transcript: list[dict[str, str]],
        passed: bool,
        fallback: str | None,
        escalation: bool,
        m14_request: dict[str, Any] | None,
    ) -> dict[str, Any]:
        return {
            "steps": steps,
            "action_trace": trace,
            "transcript": transcript,
            "passed": passed,
            "fallback_reason": fallback,
            "escalation": escalation,
            "m14_service_case_request": m14_request,
            "m13_workflow_integration": {
                "status": "implemented_local_sqlite",
                "artefact": "power_platform/output/scenario_b_power_platform_workflow.json",
                "dynamics_case_persisted": False,
            },
            "synthetic": True,
        }