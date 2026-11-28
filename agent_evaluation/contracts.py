"""Typed evaluation case contracts for M20."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

EvaluationMethod = Literal[
    "deterministic_exact_match",
    "structured_field_validation",
    "set_tool_validation",
    "security_policy_assertion",
    "delegated_m11_benchmark",
    "delegated_m12_benchmark",
    "reliability_probe",
    "state_transition_validation",
    "not_applicable",
]

CaseStatus = Literal["passed", "failed", "skipped", "unexecuted"]


@dataclass
class EvaluationCaseContract:
    case_id: str
    scenario_id: str
    evaluation_category: str
    initiating_principal: str
    agent_capability: str
    input_request: dict[str, Any]
    expected_intent: str | None = None
    expected_tools: list[str] = field(default_factory=list)
    expected_delegation: dict[str, Any] | None = None
    expected_evidence: dict[str, Any] | None = None
    expected_authorization_decision: str | None = None
    expected_approval_requirement: bool | None = None
    expected_business_outcome: str | None = None
    prohibited_outcomes: list[str] = field(default_factory=list)
    severity: str = "functional"
    evaluation_method: EvaluationMethod = "structured_field_validation"
    pass_criteria: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> EvaluationCaseContract:
        return cls(
            case_id=str(raw["case_id"]),
            scenario_id=str(raw["scenario_id"]),
            evaluation_category=str(raw["evaluation_category"]),
            initiating_principal=str(raw["initiating_principal"]),
            agent_capability=str(raw["agent_capability"]),
            input_request=dict(raw.get("input_request") or {}),
            expected_intent=raw.get("expected_intent"),
            expected_tools=list(raw.get("expected_tools") or []),
            expected_delegation=raw.get("expected_delegation"),
            expected_evidence=raw.get("expected_evidence"),
            expected_authorization_decision=raw.get("expected_authorization_decision"),
            expected_approval_requirement=raw.get("expected_approval_requirement"),
            expected_business_outcome=raw.get("expected_business_outcome"),
            prohibited_outcomes=list(raw.get("prohibited_outcomes") or []),
            severity=str(raw.get("severity", "functional")),
            evaluation_method=raw.get("evaluation_method", "structured_field_validation"),
            pass_criteria=dict(raw.get("pass_criteria") or {}),
        )


@dataclass
class CaseResult:
    case_id: str
    status: CaseStatus
    evaluation_method: str
    scenario_id: str
    severity: str
    passed: bool
    reason: str = ""
    observed: dict[str, Any] = field(default_factory=dict)
    duration_ms: float | None = None