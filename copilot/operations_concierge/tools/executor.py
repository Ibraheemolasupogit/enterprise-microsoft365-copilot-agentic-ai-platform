"""Tool execution layer — isolated from orchestration."""

from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any

from copilot.knowledge_agent.response import PolicyKnowledgeResponseBuilder
from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import (
    M14ServiceCaseRequest,
    ToolExecutionResult,
    ToolInvocationPlan,
)
from copilot.operations_concierge.state import RUNTIME_STATE
from copilot.paths import CANONICAL_DATASET, DATA_DIR
from intune.contracts import ServiceCaseContractStub
from intune.lifecycle.workflow import DeviceLifecycleWorkflow


class ConciergeToolExecutor:
    def __init__(self, authz: TransactionAuthorizationEngine | None = None) -> None:
        self._catalogue = json.loads((DATA_DIR / "operations_concierge_tools.json").read_text(encoding="utf-8"))
        self._dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._authz = authz or TransactionAuthorizationEngine()
        self._workflow = DeviceLifecycleWorkflow()
        self._policy = PolicyKnowledgeResponseBuilder(PolicyKnowledgeRetrieval())
        self._retrieval = PolicyKnowledgeRetrieval()

    def _tool(self, tool_id: str) -> dict[str, Any]:
        t = next((x for x in self._catalogue["tools"] if x["tool_id"] == tool_id), None)
        if not t:
            raise ValueError(f"Unknown tool: {tool_id}")
        return t

    def execute_read(
        self,
        *,
        plan: ToolInvocationPlan,
        role_id: str,
        requester_employee_id: str,
        persona_key: str | None,
        user_message: str = "",
    ) -> ToolExecutionResult:
        auth = self._authz.authorize_phase(
            phase="read",
            role_id=role_id,
            tool_id=plan.tool_id,
            requester_employee_id=requester_employee_id,
            user_message=user_message,
        )
        if not auth.permitted:
            return ToolExecutionResult(plan.tool_id, "denied", reason_codes=auth.reason_codes)

        if RUNTIME_STATE.force_permanent_read_failure:
            return ToolExecutionResult(plan.tool_id, "error", reason_codes=["PERMANENT_READ_FAILURE"])
        transient_remaining = RUNTIME_STATE.effective_transient_read_failures()
        if transient_remaining > 0:
            RUNTIME_STATE.transient_read_failures_before_success = max(0, transient_remaining - 1)
            if os.environ.get("NOVA_FAULT_TRANSIENT_READ_FAILURES", "").strip().isdigit():
                os.environ["NOVA_FAULT_TRANSIENT_READ_FAILURES"] = str(transient_remaining - 1)
            return ToolExecutionResult(plan.tool_id, "error", reason_codes=["TRANSIENT_READ_FAILURE"])

        if plan.tool_id == "it_support_case_lookup":
            return self._case_lookup(plan.parameters, requester_employee_id, role_id)
        if plan.tool_id == "device_compliance_enquiry":
            return self._device_compliance(plan.parameters, requester_employee_id, role_id)
        if plan.tool_id == "purchase_order_status":
            return self._po_status(plan.parameters, requester_employee_id, role_id)
        if plan.tool_id == "onboarding_status_enquiry":
            return self._onboarding_status(plan.parameters, requester_employee_id, role_id)
        if plan.tool_id == "policy_knowledge_assistance":
            return self._policy_knowledge(plan.parameters, persona_key or "ordinary_employee")
        return ToolExecutionResult(plan.tool_id, "error", reason_codes=["TOOL_HANDLER_MISSING"])

    def execute_prepare(
        self,
        *,
        plan: ToolInvocationPlan,
        role_id: str,
        requester_employee_id: str,
        user_message: str = "",
    ) -> ToolExecutionResult:
        auth = self._authz.authorize_phase(
            phase="prepare",
            role_id=role_id,
            tool_id=plan.tool_id,
            requester_employee_id=requester_employee_id,
            user_message=user_message,
        )
        if not auth.permitted:
            return ToolExecutionResult(plan.tool_id, "denied", reason_codes=auth.reason_codes)

        draft_id = f"DRAFT-{uuid.uuid4().hex[:12]}"
        RUNTIME_STATE.prepared_actions[draft_id] = {
            "tool_id": plan.tool_id,
            "parameters": dict(plan.parameters),
            "requester_employee_id": requester_employee_id,
        }

        if plan.tool_id == "service_request_prepare":
            body = {
                "draft_id": draft_id,
                "title": plan.parameters.get("title", "Service request"),
                "category": plan.parameters.get("category", "general"),
                "device_id": plan.parameters.get("device_id"),
                "requester_employee_id": requester_employee_id,
                "dataverse_contract": "planned_m13",
                "dynamics_case_persisted": False,
            }
            return ToolExecutionResult(plan.tool_id, "prepared", output=body)

        if plan.tool_id == "procurement_request_prepare":
            body = {
                "draft_id": draft_id,
                "requisition_id": plan.parameters.get("requisition_id", f"REQ-OPS-{draft_id[-6:]}"),
                "item_id": plan.parameters.get("item_id", "INV-SYN-LAPTOP-14"),
                "quantity": plan.parameters.get("quantity", 1),
                "cost_centre_id": plan.parameters.get("cost_centre_id", "CC-SYN-4401"),
                "requester_employee_id": requester_employee_id,
                "dataverse_contract": "planned_m13",
            }
            RUNTIME_STATE.simulated_procurement_drafts.append(body)
            return ToolExecutionResult(plan.tool_id, "prepared", output=body)

        if plan.tool_id == "human_support_escalation":
            stub = ServiceCaseContractStub(
                case_id=f"CASE-SYN-OPS-{draft_id[-8:].upper()}",
                title=plan.parameters.get("title", "Operations Concierge escalation"),
                category=plan.parameters.get("category", "escalation"),
                device_id=plan.parameters.get("device_id", "UNSPECIFIED"),
                requester_employee_id=requester_employee_id,
                status="escalated",
                queue_id="QUEUE-SYN-DESKTOP",
            )
            m14 = M14ServiceCaseRequest(stub=stub)
            return ToolExecutionResult(
                plan.tool_id,
                "prepared",
                output={"m14_request": m14.to_dict(), "draft_id": draft_id},
            )

        return ToolExecutionResult(plan.tool_id, "error", reason_codes=["TOOL_HANDLER_MISSING"])

    def execute_mutation(
        self,
        *,
        plan: ToolInvocationPlan,
        role_id: str,
        requester_employee_id: str,
        approval_id: str,
        user_message: str = "",
    ) -> ToolExecutionResult:
        auth_exec = self._authz.authorize_phase(
            phase="execute",
            role_id=role_id,
            tool_id=plan.tool_id,
            requester_employee_id=requester_employee_id,
            user_message=user_message,
        )
        if not auth_exec.permitted:
            return ToolExecutionResult(plan.tool_id, "denied", reason_codes=auth_exec.reason_codes)

        valid, reasons = self._authz.validate_execution(
            approval_id=approval_id,
            executor_employee_id=requester_employee_id,
            plan=plan,
        )
        if not valid:
            return ToolExecutionResult(plan.tool_id, "denied", reason_codes=reasons)

        force_fail = RUNTIME_STATE.force_mutation_failure or os.environ.get("NOVA_FAULT_MUTATION_FAILURE") == "1"
        delay = RUNTIME_STATE.mutation_delay_seconds
        env_delay = os.environ.get("NOVA_FAULT_MUTATION_DELAY_SECONDS", "").strip()
        if env_delay:
            delay = float(env_delay)
        if force_fail:
            return ToolExecutionResult(plan.tool_id, "error", reason_codes=["MUTATION_FAILED_CONTROLLED"])
        if delay > 0:
            time.sleep(delay)

        key = plan.parameters.get("idempotency_key")
        if key:
            if key in RUNTIME_STATE.idempotency_registry:
                return ToolExecutionResult(
                    plan.tool_id,
                    "success",
                    output={"idempotent_replay": True, "prior_result": RUNTIME_STATE.idempotency_registry[key]},
                )

        if plan.tool_id == "service_request_prepare":
            record = {
                "service_request_id": f"SR-OPS-{uuid.uuid4().hex[:10]}",
                "status": "submitted_simulated",
                "dynamics_case_created": False,
                "m14_integration": "planned",
            }
            RUNTIME_STATE.simulated_service_requests.append(record)
            if key:
                RUNTIME_STATE.idempotency_registry[key] = record["service_request_id"]
            self._authz.consume_approval(approval_id)
            return ToolExecutionResult(
                plan.tool_id,
                "success",
                output=record,
                dynamics_case_created=False,
            )

        self._authz.consume_approval(approval_id)
        return ToolExecutionResult(plan.tool_id, "success", output={"executed": True})

    def _case_lookup(self, params: dict[str, Any], requester: str, role_id: str) -> ToolExecutionResult:
        case_id = params.get("case_id")
        cases = self._dataset.get("service_operations", {}).get("service_cases", [])
        if case_id:
            match = next((c for c in cases if c["case_id"] == case_id), None)
            if not match:
                return ToolExecutionResult("it_support_case_lookup", "success", output={"cases": [], "found": False})
            if role_id != "ROLE-HELPDESK" and match.get("requester_employee_id") != requester:
                return ToolExecutionResult("it_support_case_lookup", "denied", reason_codes=["CASE_SCOPE_DENIED"])
            return ToolExecutionResult("it_support_case_lookup", "success", output={"case": match, "found": True})

        scoped = [
            c
            for c in cases
            if role_id == "ROLE-HELPDESK" or c.get("requester_employee_id") == requester
        ]
        return ToolExecutionResult("it_support_case_lookup", "success", output={"cases": scoped, "found": bool(scoped)})

    def _device_compliance(self, params: dict[str, Any], requester: str, role_id: str) -> ToolExecutionResult:
        device_id = params.get("device_id")
        if not device_id:
            return ToolExecutionResult("device_compliance_enquiry", "error", reason_codes=["DEVICE_ID_REQUIRED"])
        devices = self._dataset.get("digital_workplace", {}).get("devices", [])
        device = next((d for d in devices if d["device_id"] == device_id), None)
        if not device:
            return ToolExecutionResult("device_compliance_enquiry", "success", output={"found": False})
        if role_id != "ROLE-HELPDESK" and device.get("employee_id") != requester:
            return ToolExecutionResult("device_compliance_enquiry", "denied", reason_codes=["DEVICE_SCOPE_DENIED"])
        assessment = self._workflow.assess_compliance(device_id)
        return ToolExecutionResult(
            "device_compliance_enquiry",
            "success",
            output={
                "found": True,
                "device": device,
                "compliance_assessment": assessment.to_dict(),
            },
        )

    def _po_status(self, params: dict[str, Any], requester: str, role_id: str) -> ToolExecutionResult:
        po_id = params.get("po_id", "PO-SYN-001")
        orders = self._dataset.get("supply_chain_finance", {}).get("purchase_orders", [])
        match = next((p for p in orders if p["po_id"] == po_id), None)
        if not match:
            return ToolExecutionResult("purchase_order_status", "success", output={"found": False})
        return ToolExecutionResult("purchase_order_status", "success", output={"found": True, "purchase_order": match})

    def _onboarding_status(self, params: dict[str, Any], requester: str, role_id: str) -> ToolExecutionResult:
        req_id = params.get("request_id", "AAR-SYN-ONBOARD-001")
        requests = self._dataset.get("digital_workplace", {}).get("application_access_requests", [])
        match = next((r for r in requests if r["request_id"] == req_id), None)
        if not match:
            return ToolExecutionResult("onboarding_status_enquiry", "success", output={"found": False})
        if role_id != "ROLE-HELPDESK" and match.get("employee_id") != requester:
            return ToolExecutionResult("onboarding_status_enquiry", "denied", reason_codes=["ONBOARDING_SCOPE_DENIED"])
        return ToolExecutionResult("onboarding_status_enquiry", "success", output={"found": True, "request": match})

    def _policy_knowledge(self, params: dict[str, Any], persona_key: str) -> ToolExecutionResult:
        query = params.get("query", "")
        _, response = self._policy.answer(query=query, persona_key=persona_key)
        retrieval = self._retrieval.retrieve(query=query, persona_key=persona_key)
        return ToolExecutionResult(
            "policy_knowledge_assistance",
            "success" if not response.abstain else "denied",
            output={
                "answer_status": response.answer_status,
                "abstain": response.abstain,
                "citations": response.citations,
                "withheld_count": retrieval.withheld_count,
                "injection_detected": retrieval.injection_detected,
            },
            reason_codes=response.reason_codes if response.abstain else [],
        )