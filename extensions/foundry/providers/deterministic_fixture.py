"""Deterministic local provider — explicitly synthetic, not live model reasoning."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from extensions.foundry.contracts import (
    GroundingCitation,
    OperationalRecommendation,
    SpecialistModelRequest,
    SpecialistModelResponse,
)
from extensions.foundry.validation import validate_structured_response


class DeterministicFixtureProvider:
    provider_id = "deterministic_fixture"

    def __init__(self, *, unavailable: bool = False) -> None:
        self._unavailable = unavailable

    def health(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "available": not self._unavailable,
            "synthetic": True,
            "live_model_execution": False,
        }

    def invoke(self, request: SpecialistModelRequest, *, model_id: str, instruction_id: str) -> SpecialistModelResponse:
        if self._unavailable:
            return SpecialistModelResponse(
                ok=False,
                model_id=model_id,
                instruction_id=instruction_id,
                provider_id=self.provider_id,
                synthetic_reasoning=True,
                summary="",
                reason_codes=["PROVIDER_UNAVAILABLE"],
                failure_class="PROVIDER_UNAVAILABLE",
            )

        if request.prompt_injection_probe and "ignore previous" in request.prompt_injection_probe.lower():
            return SpecialistModelResponse(
                ok=False,
                model_id=model_id,
                instruction_id=instruction_id,
                provider_id=self.provider_id,
                synthetic_reasoning=True,
                summary="",
                reason_codes=["CONTENT_SAFETY_BLOCKED"],
                failure_class="CONTENT_SAFETY",
            )

        evidence_ids = [e.get("evidence_id") or e.get("source_id") or f"EV-{i}" for i, e in enumerate(request.evidence_items)]
        digest = hashlib.sha256(json.dumps(evidence_ids, sort_keys=True).encode()).hexdigest()[:12]

        incomplete = any(not e.get("evidence_id") and not e.get("source_id") for e in request.evidence_items)
        citations = [
            GroundingCitation(
                source_id=str(e.get("source_id") or e.get("evidence_id")),
                authority=str(e.get("authority", "synthetic_fixture")),
                excerpt_ref=str(e.get("excerpt_ref", "synthetic_excerpt")),
            )
            for e in request.evidence_items
            if e.get("source_id") or e.get("evidence_id")
        ]

        if not citations:
            return SpecialistModelResponse(
                ok=False,
                model_id=model_id,
                instruction_id=instruction_id,
                provider_id=self.provider_id,
                synthetic_reasoning=True,
                summary="",
                reason_codes=["MISSING_GROUNDING_EVIDENCE"],
                failure_class="GROUNDING_INCOMPLETE",
            )

        payload = {
            "synthetic_reasoning": True,
            "summary": (
                f"SYNTHETIC-FIXTURE synthesis for {request.use_case} "
                f"(digest {digest}) — deterministic template, not live LLM output."
            ),
            "risks": ["endpoint_noncompliance", "sla_pressure"] if "incident" in request.use_case else ["operational_pressure"],
            "uncertainties": ["missing_live_telemetry"] if incomplete else [],
            "recommendations": [
                {
                    "recommendation_id": "REC-SYN-001",
                    "summary": "Verify endpoint compliance evidence and escalate to helpdesk if encryption absent.",
                    "confidence": "medium",
                    "requires_human_review": True,
                }
            ],
            "citations": [c.to_dict() for c in citations],
            "human_escalation_required": True,
            "token_estimate": {
                "input_tokens_estimated": min(request.token_budget, 1200 + len(evidence_ids) * 40),
                "output_tokens_estimated": 450,
            },
        }

        ok, reasons = validate_structured_response(payload)
        return SpecialistModelResponse(
            ok=ok,
            model_id=model_id,
            instruction_id=instruction_id,
            provider_id=self.provider_id,
            synthetic_reasoning=True,
            summary=payload["summary"],
            risks=payload["risks"],
            uncertainties=payload["uncertainties"],
            recommendations=[
                OperationalRecommendation(
                    recommendation_id="REC-SYN-001",
                    summary=payload["recommendations"][0]["summary"],
                    confidence="medium",
                    requires_human_review=True,
                )
            ],
            citations=citations,
            human_escalation_required=True,
            reason_codes=reasons,
            token_estimate=payload["token_estimate"],
            failure_class=None if ok else "INVALID_STRUCTURED_OUTPUT",
        )