"""Typed request and response contracts for Foundry-style specialist extension."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class GroundingCitation:
    source_id: str
    authority: str
    excerpt_ref: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "authority": self.authority,
            "excerpt_ref": self.excerpt_ref,
        }


@dataclass
class SpecialistModelRequest:
    use_case: str
    data_classification: str
    region: str
    initiating_employee_id: str
    evidence_items: list[dict[str, Any]]
    requested_model_id: str | None = None
    requested_instruction_id: str | None = None
    token_budget: int = 4096
    correlation_id: str = ""
    prompt_injection_probe: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "use_case": self.use_case,
            "data_classification": self.data_classification,
            "region": self.region,
            "initiating_employee_id": self.initiating_employee_id,
            "evidence_count": len(self.evidence_items),
            "requested_model_id": self.requested_model_id,
            "requested_instruction_id": self.requested_instruction_id,
            "token_budget": self.token_budget,
            "correlation_id": self.correlation_id,
        }


@dataclass
class OperationalRecommendation:
    recommendation_id: str
    summary: str
    confidence: str
    requires_human_review: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation_id": self.recommendation_id,
            "summary": self.summary,
            "confidence": self.confidence,
            "requires_human_review": self.requires_human_review,
        }


@dataclass
class SpecialistModelResponse:
    ok: bool
    model_id: str
    instruction_id: str
    provider_id: str
    synthetic_reasoning: bool
    summary: str
    risks: list[str] = field(default_factory=list)
    uncertainties: list[str] = field(default_factory=list)
    recommendations: list[OperationalRecommendation] = field(default_factory=list)
    citations: list[GroundingCitation] = field(default_factory=list)
    human_escalation_required: bool = False
    reason_codes: list[str] = field(default_factory=list)
    token_estimate: dict[str, int] = field(default_factory=dict)
    failure_class: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "model_id": self.model_id,
            "instruction_id": self.instruction_id,
            "provider_id": self.provider_id,
            "synthetic_reasoning": self.synthetic_reasoning,
            "summary": self.summary,
            "risks": self.risks,
            "uncertainties": self.uncertainties,
            "recommendations": [r.to_dict() for r in self.recommendations],
            "citations": [c.to_dict() for c in self.citations],
            "human_escalation_required": self.human_escalation_required,
            "reason_codes": self.reason_codes,
            "token_estimate": self.token_estimate,
            "failure_class": self.failure_class,
        }