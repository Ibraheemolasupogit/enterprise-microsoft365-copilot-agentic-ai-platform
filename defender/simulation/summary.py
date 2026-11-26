"""AI-assisted incident summary simulation — not Microsoft Security Copilot execution."""

from __future__ import annotations

from typing import Any

from defender.incident.lifecycle import EvidenceBundle


class SimulatedIncidentSummary:
    """Deterministic narrative for analyst review; explicitly not Security Copilot."""

    def generate(self, evidence: EvidenceBundle) -> dict[str, Any]:
        alert_count = 0
        for item in evidence.items:
            if item.get("type") == "alert_bundle":
                alert_count = len(item.get("alert_ids", []))
        narrative = (
            f"Synthetic correlated incident {evidence.incident_id}: "
            f"{alert_count} alerts across mail, identity and endpoint workloads. "
            "Recommend contain device and reset credentials pending approval."
        )
        return {
            "incident_id": evidence.incident_id,
            "summary_text": narrative,
            "grounding_evidence_id": evidence.evidence_id,
            "security_copilot_executed": False,
            "simulation_only": True,
            "requires_human_review": True,
        }