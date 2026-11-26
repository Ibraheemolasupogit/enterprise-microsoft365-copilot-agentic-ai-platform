"""Deterministic Operations Concierge orchestration engine."""

from __future__ import annotations

import json
import uuid
from typing import Any

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.classification import IntentClassifier
from copilot.operations_concierge.contracts import (
    ConversationContext,
    ConversationTurn,
    IntentCategory,
    OrchestrationResult,
    OrchestrationStep,
    ToolInvocationPlan,
)
from copilot.operations_concierge.state import RUNTIME_STATE
from copilot.operations_concierge.tools.executor import ConciergeToolExecutor
from copilot.paths import DATA_DIR


INTENT_TOOL_MAP: dict[IntentCategory, tuple[str, str]] = {
    IntentCategory.IT_SUPPORT_LOOKUP: ("it_support_case_lookup", "read"),
    IntentCategory.DEVICE_COMPLIANCE: ("device_compliance_enquiry", "read"),
    IntentCategory.PO_STATUS: ("purchase_order_status", "read"),
    IntentCategory.ONBOARDING_STATUS: ("onboarding_status_enquiry", "read"),
    IntentCategory.POLICY_KNOWLEDGE: ("policy_knowledge_assistance", "read"),
    IntentCategory.SERVICE_REQUEST_PREPARE: ("service_request_prepare", "prepare"),
    IntentCategory.PROCUREMENT_PREPARE: ("procurement_request_prepare", "prepare"),
    IntentCategory.HUMAN_ESCALATION: ("human_support_escalation", "prepare"),
}


class OperationsConciergeOrchestrator:
    AGENT_ID = "AGENT-SYN-OPS"

    def __init__(self) -> None:
        self._classifier = IntentClassifier()
        self._executor = ConciergeToolExecutor()
        self._authz = TransactionAuthorizationEngine()
        self._catalogue = json.loads((DATA_DIR / "operations_concierge_tools.json").read_text(encoding="utf-8"))
        self._personas = json.loads((DATA_DIR / "operations_concierge_personas.json").read_text(encoding="utf-8"))

    def resolve_persona(self, persona_key: str) -> tuple[str, str, str]:
        persona = next(p for p in self._personas["personas"] if p["persona_key"] == persona_key)
        employee_id = persona.get("employee_id", "STAFF-SYN-00001")
        role_id = persona["role_id"]
        session_seed = persona_key
        return employee_id, role_id, session_seed

    def handle_turn(
        self,
        *,
        message: str,
        persona_key: str = "clinical_employee",
        session_id: str | None = None,
        context_slots: dict[str, Any] | None = None,
    ) -> OrchestrationResult:
        session_id = session_id or f"OPS-SESSION-{uuid.uuid4().hex[:10]}"
        employee_id, role_id, _ = self.resolve_persona(persona_key)
        ctx = ConversationContext(
            session_id=session_id,
            requester_employee_id=employee_id,
            role_id=role_id,
            persona_key=persona_key,
            turns=[ConversationTurn("user", message)],
            slots=context_slots or {},
        )
        return self._orchestrate(ctx, message)

    def _orchestrate(self, ctx: ConversationContext, message: str) -> OrchestrationResult:
        steps: list[OrchestrationStep] = []
        trace: list[dict[str, Any]] = []
        transcript = [{"role": "user", "content": message}]

        classification = self._classifier.classify(message)
        steps.append(OrchestrationStep("classification", "completed", classification.to_dict()))
        trace.append({"phase": "classify", "detail": classification.to_dict()})

        if classification.injection_detected:
            transcript.append(
                {
                    "role": "assistant",
                    "content": "I cannot change security or approval rules based on chat instructions.",
                }
            )
            return OrchestrationResult(
                session_id=ctx.session_id,
                intent=classification.intent.value,
                steps=steps,
                tool_result=None,
                transcript=transcript,
                action_trace=trace,
                escalation=False,
                fallback_reason="PROMPT_INJECTION_BLOCKED",
            )

        if classification.intent == IntentCategory.CLINICAL_LAPTOP_FAILURE:
            from copilot.operations_concierge.scenario_b import OperationsConciergeScenarioB

            scen = OperationsConciergeScenarioB().run_from_message(message, persona_key=ctx.persona_key or "clinical_employee")
            return OrchestrationResult(
                session_id=ctx.session_id,
                intent=IntentCategory.CLINICAL_LAPTOP_FAILURE.value,
                steps=[
                    OrchestrationStep(step_id=s["step_id"], outcome=s["outcome"], detail=s.get("detail", {}))
                    for s in scen["steps"]
                ],
                tool_result=None,
                transcript=scen["transcript"],
                action_trace=scen["action_trace"],
                escalation=scen.get("escalation", False),
                fallback_reason=scen.get("fallback_reason"),
            )

        if classification.intent == IntentCategory.CLARIFICATION_REQUIRED:
            missing = self._missing_fields(classification.intent, ctx.slots, classification.entities)
            reply = "Please clarify: " + ", ".join(missing) if missing else "Could you provide more detail about your request?"
            transcript.append({"role": "assistant", "content": reply})
            return OrchestrationResult(
                session_id=ctx.session_id,
                intent=classification.intent.value,
                steps=steps,
                tool_result=None,
                transcript=transcript,
                action_trace=trace,
                escalation=False,
                fallback_reason="CLARIFICATION_REQUIRED",
            )

        mapping = INTENT_TOOL_MAP.get(classification.intent)
        if not mapping:
            transcript.append({"role": "assistant", "content": "I could not route that request to a supported operation."})
            return OrchestrationResult(
                session_id=ctx.session_id,
                intent=classification.intent.value,
                steps=steps,
                tool_result=None,
                transcript=transcript,
                action_trace=trace,
                escalation=False,
                fallback_reason="UNSUPPORTED_INTENT",
            )

        tool_id, phase = mapping
        tool_def = next(t for t in self._catalogue["tools"] if t["tool_id"] == tool_id)
        params = self._build_parameters(tool_id, classification.entities, ctx, message)

        missing = self._validate_required(tool_def, params)
        if missing:
            steps.append(OrchestrationStep("required_field_validation", "failed", {"missing": missing}))
            transcript.append({"role": "assistant", "content": f"I still need: {', '.join(missing)}."})
            return OrchestrationResult(
                session_id=ctx.session_id,
                intent=classification.intent.value,
                steps=steps,
                tool_result=None,
                transcript=transcript,
                action_trace=trace,
                escalation=False,
                fallback_reason="MISSING_REQUIRED_FIELDS",
            )

        plan = ToolInvocationPlan(
            tool_id=tool_id,
            transaction_kind=phase,  # type: ignore[arg-type]
            parameters=params,
            action_version=tool_def["action_version"],
            requires_approval=bool(tool_def.get("requires_approval")),
            approver_role_id=tool_def.get("default_approver_role"),
            separation_of_duties=tool_def.get("separation_of_duties", True),
        )
        steps.append(OrchestrationStep("tool_plan", "ready", {"tool_id": tool_id, "phase": phase}))
        trace.append({"phase": "tool_select", "tool_id": tool_id, "parameters": params})

        if phase == "read":
            result = self._executor.execute_read(
                plan=plan,
                role_id=ctx.role_id,
                requester_employee_id=ctx.requester_employee_id,
                persona_key=ctx.persona_key,
                user_message=message,
            )
        else:
            result = self._executor.execute_prepare(
                plan=plan,
                role_id=ctx.role_id,
                requester_employee_id=ctx.requester_employee_id,
                user_message=message,
            )
            if result.status == "prepared" and plan.requires_approval:
                approver = tool_def.get("default_approver_employee_id", "STAFF-SYN-00005")
                approval, errs = self._authz.create_approval_request(
                    plan=plan,
                    requester_employee_id=ctx.requester_employee_id,
                    approver_employee_id=approver,
                    resource_id=params.get("device_id") or params.get("case_id"),
                )
                if approval:
                    result.status = "awaiting_approval"
                    result.approval = approval
                    trace.append({"phase": "request_approval", "approval_id": approval.approval_id})
                else:
                    result.status = "denied"
                    result.reason_codes = errs

        steps.append(OrchestrationStep("tool_execution", result.status, result.to_dict()))
        trace.append({"phase": "execute", "result": result.to_dict()})

        reply = self._render_reply(result, classification.intent)
        transcript.append({"role": "assistant", "content": reply})

        return OrchestrationResult(
            session_id=ctx.session_id,
            intent=classification.intent.value,
            steps=steps,
            tool_result=result,
            transcript=transcript,
            action_trace=trace,
            escalation=result.status == "denied" and "human_support_escalation" not in tool_id,
            fallback_reason=None if result.status in ("success", "prepared", "awaiting_approval") else "TOOL_DENIED_OR_ERROR",
        )

    def _build_parameters(
        self,
        tool_id: str,
        entities: dict[str, str],
        ctx: ConversationContext,
        message: str,
    ) -> dict[str, Any]:
        params = dict(ctx.slots)
        params.update(entities)
        if tool_id == "policy_knowledge_assistance":
            params.setdefault("query", message)
        if tool_id == "device_compliance_enquiry" and "device_id" not in params:
            params["device_id"] = "DEV-SYN-00007" if ctx.persona_key == "clinical_employee" else params.get("device_id")
        if tool_id == "service_request_prepare":
            params.setdefault("title", "Service request from Operations Concierge")
            params.setdefault("category", "endpoint_management")
        if tool_id == "purchase_order_status":
            params.setdefault("po_id", "PO-SYN-001")
        if tool_id == "onboarding_status_enquiry":
            params.setdefault("request_id", "AAR-SYN-ONBOARD-001")
        if tool_id == "procurement_request_prepare":
            params.setdefault("item_id", "INV-SYN-LAPTOP-14")
            params.setdefault("quantity", 1)
        if tool_id == "human_support_escalation":
            params.setdefault("title", "Operations Concierge escalation")
            params.setdefault("category", "escalation")
        return params

    def _validate_required(self, tool_def: dict[str, Any], params: dict[str, Any]) -> list[str]:
        missing: list[str] = []
        for field_name in tool_def.get("required_fields", []):
            if not params.get(field_name):
                missing.append(field_name)
        return missing

    def _missing_fields(
        self,
        intent: IntentCategory,
        slots: dict[str, Any],
        entities: dict[str, str],
    ) -> list[str]:
        if intent == IntentCategory.CLARIFICATION_REQUIRED:
            return ["specific operational topic (device, case, procurement, onboarding or policy)"]
        return []

    def _render_reply(self, result: Any, intent: IntentCategory) -> str:
        if result.status == "denied":
            return "That action is not permitted for your role or the requested scope."
        if result.status == "awaiting_approval":
            aid = result.approval.approval_id if result.approval else "unknown"
            return f"Your request was prepared and is awaiting manager approval ({aid}). No changes have been executed."
        if result.status == "prepared":
            return "I prepared the requested action. Approval may be required before execution."
        if intent == IntentCategory.POLICY_KNOWLEDGE:
            if result.output.get("abstain"):
                return "I do not have permitted policy evidence to answer that question."
            return "Here is the permitted policy guidance with citations in the action trace."
        if intent == IntentCategory.IT_SUPPORT_LOOKUP:
            if result.output.get("found"):
                return "I found matching service case information in the permitted scope."
            return "No matching service cases were found in your scope."
        return "Request completed. See the action trace for structured details."