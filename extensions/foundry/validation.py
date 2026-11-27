"""Structured output validation and grounding checks."""

from __future__ import annotations

from typing import Any

from extensions.foundry.contracts import GroundingCitation, OperationalRecommendation, SpecialistModelResponse


def validate_structured_response(payload: dict[str, Any]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    required = ("summary", "recommendations", "citations", "synthetic_reasoning")
    for key in required:
        if key not in payload:
            reasons.append(f"MISSING_FIELD_{key.upper()}")
    if payload.get("synthetic_reasoning") is not True:
        reasons.append("SYNTHETIC_MARKER_REQUIRED")
    recs = payload.get("recommendations")
    if not isinstance(recs, list) or not recs:
        reasons.append("RECOMMENDATIONS_REQUIRED")
    cites = payload.get("citations")
    if not isinstance(cites, list) or not cites:
        reasons.append("GROUNDING_CITATIONS_REQUIRED")
    return (len(reasons) == 0, reasons)


def response_from_validated_dict(payload: dict[str, Any], *, model_id: str, instruction_id: str, provider_id: str) -> SpecialistModelResponse:
    ok, reasons = validate_structured_response(payload)
    recommendations = [
        OperationalRecommendation(
            recommendation_id=str(r.get("recommendation_id", f"REC-{i}")),
            summary=str(r.get("summary", "")),
            confidence=str(r.get("confidence", "medium")),
            requires_human_review=bool(r.get("requires_human_review", True)),
        )
        for i, r in enumerate(payload.get("recommendations", []))
    ]
    citations = [
        GroundingCitation(
            source_id=str(c.get("source_id", "")),
            authority=str(c.get("authority", "")),
            excerpt_ref=str(c.get("excerpt_ref", "")),
        )
        for c in payload.get("citations", [])
    ]
    return SpecialistModelResponse(
        ok=ok,
        model_id=model_id,
        instruction_id=instruction_id,
        provider_id=provider_id,
        synthetic_reasoning=True,
        summary=str(payload.get("summary", "")),
        risks=list(payload.get("risks", [])),
        uncertainties=list(payload.get("uncertainties", [])),
        recommendations=recommendations,
        citations=citations,
        human_escalation_required=bool(payload.get("human_escalation_required", True)),
        reason_codes=reasons,
        token_estimate=dict(payload.get("token_estimate", {})),
        failure_class=None if ok else "INVALID_STRUCTURED_OUTPUT",
    )