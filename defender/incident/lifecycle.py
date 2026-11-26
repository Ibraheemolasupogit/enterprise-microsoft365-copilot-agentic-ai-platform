"""Incident triage, assignment, escalation and closure."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from defender.contracts import IncidentSeverity, IncidentStatus, SecurityIncidentContract


@dataclass
class TriageDecision:
    incident_id: str
    severity: IncidentSeverity
    assigned_role_id: str
    escalation_required: bool
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "severity": self.severity.value,
            "assigned_role_id": self.assigned_role_id,
            "escalation_required": self.escalation_required,
            "reason_codes": self.reason_codes,
        }


@dataclass
class EvidenceBundle:
    evidence_id: str
    incident_id: str
    sources: list[str]
    items: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "incident_id": self.incident_id,
            "sources": self.sources,
            "items": self.items,
        }


class IncidentLifecycleService:
    def triage(self, incident: SecurityIncidentContract) -> TriageDecision:
        role = "ROLE-SEC-ANALYST"
        escalation = incident.severity in (IncidentSeverity.HIGH, IncidentSeverity.CRITICAL)
        reasons = ["MULTI_WORKLOAD_CORRELATION"] if len(incident.alert_ids) > 1 else []
        if escalation:
            reasons.append("ESCALATE_HIGH_SEVERITY")
        return TriageDecision(
            incident_id=incident.incident_id,
            severity=incident.severity,
            assigned_role_id=role,
            escalation_required=escalation,
            reason_codes=reasons,
        )

    def collect_evidence(
        self,
        incident: SecurityIncidentContract,
        *,
        endpoint_signals: dict[str, Any] | None = None,
    ) -> EvidenceBundle:
        sources = ["defender_xdr", "defender_for_identity", "defender_for_endpoint"]
        items: list[dict[str, Any]] = [
            {"type": "alert_bundle", "alert_ids": incident.alert_ids},
            {"type": "audit_event_ref", "audit_id": "AUDIT-SYN-00001"},
        ]
        if endpoint_signals:
            items.append({"type": "endpoint_risk", "detail": endpoint_signals})
        return EvidenceBundle(
            evidence_id=f"EVID-{incident.incident_id}",
            incident_id=incident.incident_id,
            sources=sources,
            items=items,
        )

    def close(
        self,
        incident: SecurityIncidentContract,
        *,
        containment_executed: bool,
        analyst_signed_off: bool,
    ) -> dict[str, Any]:
        if not containment_executed and incident.severity in (
            IncidentSeverity.HIGH,
            IncidentSeverity.CRITICAL,
        ):
            return {
                "incident_id": incident.incident_id,
                "status": IncidentStatus.INVESTIGATING.value,
                "closed": False,
                "reason_codes": ["HIGH_SEVERITY_REQUIRES_CONTAINMENT_EVIDENCE"],
            }
        if not analyst_signed_off:
            return {
                "incident_id": incident.incident_id,
                "status": incident.status.value,
                "closed": False,
                "reason_codes": ["ANALYST_SIGN_OFF_REQUIRED"],
            }
        return {
            "incident_id": incident.incident_id,
            "status": IncidentStatus.CLOSED.value,
            "closed": True,
            "reason_codes": ["INCIDENT_CLOSED_SIMULATED"],
        }