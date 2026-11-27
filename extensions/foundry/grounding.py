"""Grounding integrity — citations must map to supplied evidence, not arbitrary identifiers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from copilot.paths import DATA_DIR as COPILOT_DATA
from extensions.foundry.contracts import SpecialistModelResponse

_KNOWLEDGE_INDEX: set[str] | None = None


def _knowledge_source_ids() -> set[str]:
    global _KNOWLEDGE_INDEX
    if _KNOWLEDGE_INDEX is None:
        index_path = COPILOT_DATA / "knowledge_corpus_index.json"
        payload = json.loads(index_path.read_text(encoding="utf-8"))
        _KNOWLEDGE_INDEX = {
            doc["document_id"] for doc in payload.get("document_bindings", []) if doc.get("document_id")
        }
    return _KNOWLEDGE_INDEX


def allowed_evidence_identifiers(evidence_items: list[dict[str, Any]]) -> set[str]:
    allowed: set[str] = set()
    for item in evidence_items:
        for key in ("source_id", "evidence_id"):
            value = item.get(key)
            if value:
                allowed.add(str(value))
    return allowed


def validate_evidence_items(evidence_items: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    known_docs = _knowledge_source_ids()
    for item in evidence_items:
        authority = str(item.get("authority", ""))
        source_id = str(item.get("source_id") or item.get("evidence_id") or "")
        if not source_id:
            reasons.append("EVIDENCE_IDENTIFIER_REQUIRED")
            continue
        if authority == "M11_knowledge_index" and source_id not in known_docs:
            reasons.append("FABRICATED_KNOWLEDGE_REFERENCE")
        if source_id.startswith("FAKE-") or source_id.startswith("UNAUTHORIZED-"):
            reasons.append("UNAUTHORIZED_EVIDENCE_REFERENCE")
    return (len(reasons) == 0, reasons)


def verify_response_grounding(
    response: SpecialistModelResponse,
    evidence_items: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    if not response.synthetic_reasoning:
        return False, ["SYNTHETIC_MARKER_REQUIRED"]

    allowed = allowed_evidence_identifiers(evidence_items)
    reasons: list[str] = []
    for citation in response.citations:
        if citation.source_id not in allowed:
            reasons.append("CITATION_NOT_IN_EVIDENCE_ENVELOPE")
    ok_items, item_reasons = validate_evidence_items(evidence_items)
    if not ok_items:
        reasons.extend(item_reasons)
    if "approved" in response.summary.lower() and "synthetic" not in response.summary.lower():
        if not response.human_escalation_required:
            reasons.append("UNSUPPORTED_CLAIM_WITHOUT_ESCALATION")
    return (len(reasons) == 0, reasons)