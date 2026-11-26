"""Defender alert and incident contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class IncidentSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    NEW = "new"
    TRIAGED = "triaged"
    INVESTIGATING = "investigating"
    CONTAINMENT_PENDING = "containment_pending"
    CONTAINED = "contained"
    RESOLVED = "resolved"
    CLOSED = "closed"


@dataclass
class SecurityAlertContract:
    alert_id: str
    title: str
    source_product: str
    severity_raw: str
    category: str
    created_at: str
    entity_refs: list[str]
    incident_id: str | None
    synthetic: bool = True

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SecurityAlertContract:
        return cls(
            alert_id=raw["alert_id"],
            title=raw["title"],
            source_product=raw["source_product"],
            severity_raw=raw["severity_raw"],
            category=raw["category"],
            created_at=raw["created_at"],
            entity_refs=list(raw.get("entity_refs", [])),
            incident_id=raw.get("incident_id"),
            synthetic=raw.get("synthetic", True),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "title": self.title,
            "source_product": self.source_product,
            "severity_raw": self.severity_raw,
            "category": self.category,
            "created_at": self.created_at,
            "entity_refs": self.entity_refs,
            "incident_id": self.incident_id,
            "synthetic": self.synthetic,
        }


@dataclass
class SecurityIncidentContract:
    incident_id: str
    title: str
    severity: IncidentSeverity
    status: IncidentStatus
    alert_ids: list[str]
    assigned_analyst_role: str | None
    evidence_ids: list[str] = field(default_factory=list)
    canonical_case_id: str | None = None
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "title": self.title,
            "severity": self.severity.value,
            "status": self.status.value,
            "alert_ids": self.alert_ids,
            "assigned_analyst_role": self.assigned_analyst_role,
            "evidence_ids": self.evidence_ids,
            "canonical_case_id": self.canonical_case_id,
            "synthetic": self.synthetic,
        }