"""M10 workplace scenario contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SourceReference:
    source_id: str
    source_type: str
    entity_ref: str | None = None
    cited: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "entity_ref": self.entity_ref,
            "cited": self.cited,
        }


@dataclass
class WorkplaceDraftOutput:
    capability: str
    use_case_id: str
    status: str
    draft_content: dict[str, Any]
    source_references: list[SourceReference] = field(default_factory=list)
    missing_evidence: list[str] = field(default_factory=list)
    human_review_required: bool = True
    publication_permitted: bool = False
    live_copilot_executed: bool = False
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "capability": self.capability,
            "use_case_id": self.use_case_id,
            "status": self.status,
            "draft_content": self.draft_content,
            "source_references": [s.to_dict() for s in self.source_references],
            "missing_evidence": self.missing_evidence,
            "human_review_required": self.human_review_required,
            "publication_permitted": self.publication_permitted,
            "live_copilot_executed": self.live_copilot_executed,
            "synthetic": self.synthetic,
        }


@dataclass
class PublicationDecision:
    action: str
    permitted: bool
    reason_codes: list[str] = field(default_factory=list)
    human_approval_recorded: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "permitted": self.permitted,
            "reason_codes": self.reason_codes,
            "human_approval_recorded": self.human_approval_recorded,
        }