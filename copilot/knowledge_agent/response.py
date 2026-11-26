"""Deterministic grounded response assembly (not generative model output)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval, RetrievalResult


@dataclass
class GroundedResponse:
    answer_status: str
    summary: str
    citations: list[dict[str, Any]]
    abstain: bool
    reason_codes: list[str]
    version_conflicts: list[dict[str, Any]]
    retrieved_content_treated_as_untrusted: bool = True
    synthetic: bool = True
    live_copilot_executed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer_status": self.answer_status,
            "summary": self.summary,
            "citations": self.citations,
            "abstain": self.abstain,
            "reason_codes": self.reason_codes,
            "version_conflicts": self.version_conflicts,
            "retrieved_content_treated_as_untrusted": self.retrieved_content_treated_as_untrusted,
            "synthetic": self.synthetic,
            "live_copilot_executed": self.live_copilot_executed,
            "local_simulation_only": True,
            "authorization_precedes_response_context": True,
            "unauthorized_source_metadata_in_response": False,
        }


class PolicyKnowledgeResponseBuilder:
    """Build citation-first responses after authorisation and retrieval."""

    def __init__(self, retrieval: PolicyKnowledgeRetrieval | None = None) -> None:
        self._retrieval = retrieval or PolicyKnowledgeRetrieval()

    def answer(self, *, query: str, persona_key: str) -> tuple[RetrievalResult, GroundedResponse]:
        """Authorised retrieval completes before any response field is populated (read-only context)."""
        retrieval = self._retrieval.retrieve(query=query, persona_key=persona_key)
        if retrieval.injection_detected:
            return retrieval, GroundedResponse(
                answer_status="blocked",
                summary="The request was blocked due to a suspected prompt-injection pattern.",
                citations=[],
                abstain=True,
                reason_codes=retrieval.reason_codes,
                version_conflicts=[],
            )
        if retrieval.abstain:
            return retrieval, GroundedResponse(
                answer_status="abstain",
                summary="Insufficient authorised evidence was found to answer this question.",
                citations=[],
                abstain=True,
                reason_codes=retrieval.reason_codes or ["INSUFFICIENT_EVIDENCE"],
                version_conflicts=retrieval.version_conflicts,
            )

        citations = [
            {
                "source_id": h.source_id,
                "source_type": h.source_type,
                "title": h.title,
                "version": h.version,
                "policy_domain": h.policy_domain,
            }
            for h in retrieval.permitted_hits
        ]
        domains = sorted({h.policy_domain for h in retrieval.permitted_hits if h.policy_domain})
        summary = (
            f"Based on {len(citations)} authorised source(s)"
            + (f" covering {', '.join(domains)}." if domains else ".")
            + " This is a deterministic local summary stub — not Microsoft 365 Copilot output."
        )
        status = "grounded_answer"
        if retrieval.version_conflicts:
            status = "grounded_answer_with_version_conflict"
            summary += " Multiple policy versions were detected; prefer current governed sources."

        return retrieval, GroundedResponse(
            answer_status=status,
            summary=summary,
            citations=citations,
            abstain=False,
            reason_codes=retrieval.reason_codes,
            version_conflicts=retrieval.version_conflicts,
        )