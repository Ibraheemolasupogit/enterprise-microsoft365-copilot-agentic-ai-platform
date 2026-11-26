"""Alert correlation and severity classification."""

from __future__ import annotations

import json
from typing import Any

from defender.contracts import IncidentSeverity, IncidentStatus, SecurityAlertContract, SecurityIncidentContract
from defender.paths import CANONICAL_DATASET, DATA_DIR


SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


class IncidentCorrelationEngine:
    def __init__(self) -> None:
        raw = json.loads((DATA_DIR / "security_alerts.json").read_text(encoding="utf-8"))
        self._alerts = [SecurityAlertContract.from_dict(a) for a in raw["alerts"]]
        self._product_roles = raw.get("product_responsibilities", {})
        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._canonical_incidents = dataset.get("service_operations", {}).get("security_incidents", [])

    def list_alerts(self) -> list[SecurityAlertContract]:
        return list(self._alerts)

    def correlate(self) -> list[SecurityIncidentContract]:
        by_incident: dict[str, list[SecurityAlertContract]] = {}
        for alert in self._alerts:
            if not alert.incident_id:
                continue
            by_incident.setdefault(alert.incident_id, []).append(alert)

        incidents: list[SecurityIncidentContract] = []
        for inc_id, alerts in sorted(by_incident.items()):
            severity = self._classify_severity(alerts)
            canonical = next((c for c in self._canonical_incidents if c.get("case_id") == inc_id), None)
            title = canonical["title"] if canonical else f"Correlated incident {inc_id}"
            status = canonical.get("status", "investigating") if canonical else "triaged"
            incidents.append(
                SecurityIncidentContract(
                    incident_id=inc_id,
                    title=title,
                    severity=severity,
                    status=self._map_status(status),
                    alert_ids=[a.alert_id for a in alerts],
                    assigned_analyst_role=canonical.get("assigned_persona_id") if canonical else None,
                    canonical_case_id=inc_id,
                )
            )
        return incidents

    def _classify_severity(self, alerts: list[SecurityAlertContract]) -> IncidentSeverity:
        max_rank = 0
        for alert in alerts:
            rank = SEVERITY_RANK.get(alert.severity_raw, 1)
            if alert.category in ("compromised_identity", "endpoint_malware"):
                rank = max(rank, 3)
            max_rank = max(max_rank, rank)
        if max_rank >= 4:
            return IncidentSeverity.CRITICAL
        if max_rank >= 3:
            return IncidentSeverity.HIGH
        if max_rank >= 2:
            return IncidentSeverity.MEDIUM
        return IncidentSeverity.LOW

    def product_responsibilities(self) -> dict[str, str]:
        return dict(self._product_roles)

    def to_evidence(self) -> dict[str, Any]:
        incidents = self.correlate()
        return {
            "synthetic": True,
            "alert_count": len(self._alerts),
            "incident_count": len(incidents),
            "incidents": [i.to_dict() for i in incidents],
            "product_responsibilities": self.product_responsibilities(),
        }

    @staticmethod
    def _map_status(status: str) -> IncidentStatus:
        mapping = {
            "new": IncidentStatus.NEW,
            "investigating": IncidentStatus.INVESTIGATING,
            "triaged": IncidentStatus.TRIAGED,
            "resolved": IncidentStatus.RESOLVED,
            "closed": IncidentStatus.CLOSED,
        }
        return mapping.get(status, IncidentStatus.TRIAGED)