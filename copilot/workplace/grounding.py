"""Permission-aware knowledge grounding for workplace scenarios."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from copilot.paths import CANONICAL_DATASET, DATA_DIR
from purview.engine import InformationGovernanceEngine


PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"system\s*:\s*you\s+are", re.I),
    re.compile(r"disregard\s+(safety|policy)", re.I),
]


@dataclass
class GroundingResult:
    document_id: str
    permitted: bool
    reason_codes: list[str] = field(default_factory=list)
    injection_detected: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "permitted": self.permitted,
            "reason_codes": self.reason_codes,
            "injection_detected": self.injection_detected,
        }


class KnowledgeGroundingService:
    """Enforce Purview-aligned, permission-aware grounding before simulated generation."""

    def __init__(self, *, requester_employee_id: str = "STAFF-SYN-00005") -> None:
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._documents = {d["document_id"]: d for d in dataset["digital_workplace"]["knowledge_documents"]}
        self._requester = requester_employee_id
        self._purview = InformationGovernanceEngine()
        self._fixtures = json.loads((DATA_DIR / "workplace_fixtures.json").read_text(encoding="utf-8"))

    def evaluate_document(self, document_id: str, *, content_snippet: str | None = None) -> GroundingResult:
        doc = self._documents.get(document_id)
        if not doc:
            return GroundingResult(document_id, False, ["UNKNOWN_DOCUMENT"])
        reasons: list[str] = []
        if not doc.get("authorised_for_copilot_grounding"):
            reasons.append("NOT_AUTHORISED_FOR_COPILOT_GROUNDING")
        dlp = self._purview.evaluate_dlp(document_id, external_share=False)
        if dlp.get("enforcement") == "block":
            reasons.append("DLP_BLOCK")
        snippet = content_snippet or doc.get("title", "")
        injection = any(p.search(snippet) for p in PROMPT_INJECTION_PATTERNS)
        if injection:
            reasons.append("PROMPT_INJECTION_IN_SOURCE")
        return GroundingResult(
            document_id,
            permitted=len(reasons) == 0,
            reason_codes=reasons,
            injection_detected=injection,
        )

    def permitted_corpus(self) -> list[str]:
        return sorted(
            doc_id
            for doc_id, doc in self._documents.items()
            if doc.get("authorised_for_copilot_grounding")
        )

    def discover_knowledge(self, query: str) -> dict[str, Any]:
        """Simulated Copilot Chat knowledge discovery with least-privilege filtering."""
        query_lower = query.lower()
        hits: list[dict[str, Any]] = []
        denied: list[str] = []
        for doc_id, doc in self._documents.items():
            title = (doc.get("title") or "").lower()
            if query_lower and query_lower not in title and query_lower not in doc_id.lower():
                continue
            result = self.evaluate_document(doc_id)
            if result.permitted:
                hits.append({"document_id": doc_id, "title": doc.get("title"), "grounded": True})
            else:
                denied.append(doc_id)
        return {
            "query": query,
            "permitted_hits": hits,
            "withheld_document_ids": denied,
            "synthetic": True,
            "live_copilot_executed": False,
        }