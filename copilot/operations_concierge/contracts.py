"""Typed contracts for Operations Concierge orchestration (M12)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

from intune.contracts import ServiceCaseContractStub

TransactionKind = Literal["read", "prepare", "request_approval", "approve", "execute", "cancel"]


class IntentCategory(str, Enum):
    IT_SUPPORT_LOOKUP = "it_support_lookup"
    SERVICE_REQUEST_PREPARE = "service_request_prepare"
    DEVICE_COMPLIANCE = "device_compliance"
    PROCUREMENT_PREPARE = "procurement_prepare"
    PO_STATUS = "po_status"
    ONBOARDING_STATUS = "onboarding_status"
    POLICY_KNOWLEDGE = "policy_knowledge"
    HUMAN_ESCALATION = "human_escalation"
    CLINICAL_LAPTOP_FAILURE = "clinical_laptop_failure"
    UNKNOWN = "unknown"
    CLARIFICATION_REQUIRED = "clarification_required"


@dataclass
class ConversationTurn:
    role: Literal["user", "assistant", "system"]
    content: str
    synthetic: bool = True


@dataclass
class ConversationContext:
    session_id: str
    requester_employee_id: str
    role_id: str
    persona_key: str | None
    turns: list[ConversationTurn] = field(default_factory=list)
    slots: dict[str, Any] = field(default_factory=dict)
    synthetic: bool = True

    def last_user_message(self) -> str:
        for turn in reversed(self.turns):
            if turn.role == "user":
                return turn.content
        return ""


@dataclass
class ClassificationResult:
    intent: IntentCategory
    confidence: float
    entities: dict[str, str]
    ambiguities: list[str]
    injection_detected: bool
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "intent": self.intent.value,
            "confidence": self.confidence,
            "entities": self.entities,
            "ambiguities": self.ambiguities,
            "injection_detected": self.injection_detected,
            "reason_codes": self.reason_codes,
        }


@dataclass
class ToolInvocationPlan:
    tool_id: str
    transaction_kind: TransactionKind
    parameters: dict[str, Any]
    action_version: str
    requires_approval: bool
    approver_role_id: str | None = None
    separation_of_duties: bool = False


@dataclass
class ActionParameterFingerprint:
    """Stable hash binding approval to validated parameters."""

    tool_id: str
    action_version: str
    actor_employee_id: str
    resource_id: str | None
    parameters: dict[str, Any]

    def digest(self) -> str:
        payload = {
            "tool_id": self.tool_id,
            "action_version": self.action_version,
            "actor_employee_id": self.actor_employee_id,
            "resource_id": self.resource_id,
            "parameters": self.parameters,
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class ApprovalRecord:
    approval_id: str
    fingerprint: str
    requester_employee_id: str
    approver_employee_id: str
    tool_id: str
    action_version: str
    resource_id: str | None
    parameters: dict[str, Any]
    status: Literal["pending", "approved", "rejected", "expired", "consumed", "cancelled"]
    created_at_iso: str
    expires_at_iso: str
    nonce: str
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "approval_id": self.approval_id,
            "fingerprint": self.fingerprint,
            "requester_employee_id": self.requester_employee_id,
            "approver_employee_id": self.approver_employee_id,
            "tool_id": self.tool_id,
            "action_version": self.action_version,
            "resource_id": self.resource_id,
            "parameters": self.parameters,
            "status": self.status,
            "created_at_iso": self.created_at_iso,
            "expires_at_iso": self.expires_at_iso,
            "nonce": self.nonce,
            "synthetic": self.synthetic,
        }


@dataclass
class OrchestrationStep:
    step_id: str
    outcome: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolExecutionResult:
    tool_id: str
    status: Literal["success", "denied", "error", "prepared", "awaiting_approval"]
    output: dict[str, Any] = field(default_factory=dict)
    reason_codes: list[str] = field(default_factory=list)
    approval: ApprovalRecord | None = None
    synthetic: bool = True
    dynamics_case_created: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool_id": self.tool_id,
            "status": self.status,
            "output": self.output,
            "reason_codes": self.reason_codes,
            "approval": self.approval.to_dict() if self.approval else None,
            "synthetic": self.synthetic,
            "dynamics_case_created": self.dynamics_case_created,
        }


@dataclass
class OrchestrationResult:
    session_id: str
    intent: str
    steps: list[OrchestrationStep]
    tool_result: ToolExecutionResult | None
    transcript: list[dict[str, str]]
    action_trace: list[dict[str, Any]]
    escalation: bool
    fallback_reason: str | None
    agent_id: str = "AGENT-SYN-OPS"
    synthetic: bool = True
    copilot_studio_executed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "intent": self.intent,
            "agent_id": self.agent_id,
            "steps": [{"step_id": s.step_id, "outcome": s.outcome, "detail": s.detail} for s in self.steps],
            "tool_result": self.tool_result.to_dict() if self.tool_result else None,
            "transcript": self.transcript,
            "action_trace": self.action_trace,
            "escalation": self.escalation,
            "fallback_reason": self.fallback_reason,
            "synthetic": self.synthetic,
            "copilot_studio_executed": self.copilot_studio_executed,
            "live_dynamics_execution": False,
        }


@dataclass
class M14ServiceCaseRequest:
    """Typed outbound contract for M14 — not executed in M12."""

    stub: ServiceCaseContractStub
    integration_target: str = "dynamics_365_customer_service"
    implementation_status: str = "implemented_m14"

    def to_dict(self) -> dict[str, Any]:
        return {
            "service_case": self.stub.to_dict(),
            "integration_target": self.integration_target,
            "implementation_status": self.implementation_status,
            "dynamics_case_persisted": False,
        }