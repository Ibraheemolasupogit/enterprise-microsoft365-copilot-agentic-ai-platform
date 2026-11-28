"""Operational incident lifecycle — local coordination contract."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

IncidentClass = Literal[
    "security",
    "service",
    "agent_quality",
    "integration",
    "data_quality",
    "release",
]


def _recovery_evidence_sufficient(evidence: dict[str, Any]) -> bool:
    if evidence.get("mutation_outcome_still_unknown") is True:
        return False
    if evidence.get("transaction_evidence_complete") is True:
        return True
    if evidence.get("recovery_validated") is True and evidence.get("revalidation_completed") is True:
        return True
    if evidence.get("persisted_effects_verified") is True:
        auth = evidence.get("authoritative_persistence_counts") or evidence.get("transaction_counts_observed")
        if isinstance(auth, dict):
            return all(auth.get(k) == 1 for k in ("business_records", "integration_events", "approval_consumptions", "idempotency_records"))
        return True
    probe = evidence.get("recovery_probe") or {}
    if probe.get("recovered") is True and probe.get("transaction_evidence_complete") is True:
        return True
    return False


class IncidentManager:
    def __init__(self) -> None:
        self._incidents: dict[str, dict[str, Any]] = {}

    def create_from_alert(self, alert: dict[str, Any], *, incident_class: IncidentClass) -> dict[str, Any]:
        fingerprint = f"{alert['alert_id']}:{alert.get('fingerprint', alert.get('alert_instance_id'))}"
        existing = self._incidents.get(fingerprint)
        if existing and existing.get("status") not in {"resolved", "closed"}:
            existing["duplicate_alert_count"] = int(existing.get("duplicate_alert_count", 0)) + 1
            return {**existing, "deduplicated": True}

        incident_id = f"INC-{uuid.uuid4().hex[:10].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        record = {
            "incident_id": incident_id,
            "incident_class": incident_class,
            "severity": alert.get("severity", "P3"),
            "status": "open",
            "owner": alert.get("operational_owner"),
            "title": alert.get("alert_id"),
            "correlation_id": alert.get("correlation_id"),
            "source_alert_id": alert.get("alert_id"),
            "alert_instance_id": alert.get("alert_instance_id"),
            "created_at_utc": now,
            "updated_at_utc": now,
            "linked_authoritative_records": [],
            "duplicate_alert_count": 0,
            "resolution_evidence": None,
            "synthetic": True,
        }
        self._incidents[fingerprint] = record
        return {**record, "deduplicated": False}

    def assign_owner(self, incident_id: str, owner: str) -> dict[str, Any] | None:
        for inc in self._incidents.values():
            if inc["incident_id"] == incident_id:
                inc["owner"] = owner
                inc["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
                return inc
        return None

    def escalate(self, incident_id: str, new_severity: str) -> dict[str, Any] | None:
        for inc in self._incidents.values():
            if inc["incident_id"] == incident_id:
                inc["severity"] = new_severity
                inc["status"] = "investigating"
                inc["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
                return inc
        return None

    def resolve(self, incident_id: str, *, evidence: dict[str, Any], require_evidence: bool = True) -> dict[str, Any] | None:
        for inc in self._incidents.values():
            if inc["incident_id"] != incident_id:
                continue
            if require_evidence and not evidence:
                return None
            if require_evidence and not _recovery_evidence_sufficient(evidence):
                return None
            inc["status"] = "resolved"
            inc["resolution_evidence"] = evidence
            inc["resolved_at_utc"] = datetime.now(timezone.utc).isoformat()
            inc["updated_at_utc"] = inc["resolved_at_utc"]
            return inc
        return None

    def reopen(self, incident_id: str, reason: str) -> dict[str, Any] | None:
        for inc in self._incidents.values():
            if inc["incident_id"] == incident_id:
                inc["status"] = "reopened"
                inc["reopen_reason"] = reason
                inc["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
                return inc
        return None

    def list_incidents(self) -> list[dict[str, Any]]:
        return list(self._incidents.values())


def build_incident_records(alerts_payload: dict[str, Any]) -> dict[str, Any]:
    mgr = IncidentManager()
    created: list[dict[str, Any]] = []
    class_map = {
        "ALR-ELEVATED-FAILURE-RATE": "service",
        "ALR-RETRY-EXHAUSTION": "integration",
        "ALR-EVAL-GATE-FAIL": "release",
        "ALR-RELEASE-GATE-FAIL": "release",
        "ALR-ERROR-BUDGET-BREACH": "service",
        "ALR-STALE-ANALYTICS": "data_quality",
        "ALR-MANDATORY-TELEMETRY-MISSING": "service",
    }
    for alert in alerts_payload.get("alerts_fired", []):
        if alert.get("deduplicated"):
            continue
        cls = class_map.get(alert["alert_id"], "service")
        created.append(mgr.create_from_alert(alert, incident_class=cls))  # type: ignore[arg-type]

    return {
        "milestone": "M22",
        "synthetic": True,
        "incidents": mgr.list_incidents(),
        "incident_count": len(mgr.list_incidents()),
        "_manager": mgr,
    }