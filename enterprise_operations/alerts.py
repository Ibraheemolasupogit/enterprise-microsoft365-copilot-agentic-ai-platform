"""Executable local alert evaluation with deduplication."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from enterprise_operations.paths import DATA_DIR


class AlertStateStore:
    def __init__(self) -> None:
        self._open: dict[str, dict[str, Any]] = {}

    def evaluate(self, candidate: dict[str, Any]) -> dict[str, Any]:
        key = f"{candidate['alert_id']}:{candidate.get('affected_service')}:{candidate.get('correlation_id') or 'global'}"
        fingerprint = candidate.get("fingerprint") or key
        existing = self._open.get(fingerprint)
        if existing and existing.get("current_state") == "open":
            existing["observation_count"] = int(existing.get("observation_count", 1)) + 1
            existing["last_detection_utc"] = candidate["detection_timestamp_utc"]
            return {**existing, "deduplicated": True}
        candidate["alert_instance_id"] = f"ALR-{uuid.uuid4().hex[:10].upper()}"
        candidate["current_state"] = "open"
        candidate["observation_count"] = 1
        candidate["fingerprint"] = fingerprint
        self._open[fingerprint] = candidate
        return {**candidate, "deduplicated": False}

    def resolve(self, fingerprint: str, resolution: str) -> dict[str, Any] | None:
        alert = self._open.get(fingerprint)
        if not alert:
            return None
        alert["current_state"] = "resolved"
        alert["resolution"] = resolution
        alert["resolved_at_utc"] = datetime.now(timezone.utc).isoformat()
        return alert

    def list_open(self) -> list[dict[str, Any]]:
        return [a for a in self._open.values() if a.get("current_state") == "open"]


def load_alert_rules() -> list[dict[str, Any]]:
    return json.loads((DATA_DIR / "alert_rules.json").read_text(encoding="utf-8"))["rules"]


def evaluate_alerts(
    *,
    metrics: dict[str, Any],
    gate_snapshot: dict[str, Any],
    recovery_evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rules = load_alert_rules()
    store = AlertStateStore()
    fired: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc).isoformat()

    integration = metrics.get("integration_audit_counts", {})
    total = integration.get("total", 0)
    error = integration.get("error", 0)
    error_rate = (error / total) if total else None

    for rule in rules:
        rule_id = rule["alert_id"]
        should_fire = False
        evidence: dict[str, Any] = {}

        if rule_id == "ALR-ELEVATED-FAILURE-RATE" and error_rate is not None and total >= 5:
            should_fire = error_rate >= float(rule.get("threshold", 0.3))
            evidence = {"error_rate": error_rate, "total": total}
        elif rule_id == "ALR-RETRY-EXHAUSTION" and recovery_evidence:
            inc1 = recovery_evidence.get("incidents", {}).get("INC-1-mcp-retry-exhaustion", {})
            should_fire = not inc1.get("recovered") and inc1.get("detected")
            evidence = inc1
        elif rule_id == "ALR-EVAL-GATE-FAIL" and gate_snapshot.get("m20_evaluation_gate_passed") is False:
            should_fire = True
            evidence = {"m20_evaluation_gate_passed": False}
        elif rule_id == "ALR-RELEASE-GATE-FAIL" and gate_snapshot.get("m21_release_ready") is False:
            should_fire = True
            evidence = {"m21_release_ready": False}
        elif rule_id == "ALR-ERROR-BUDGET-BREACH" and recovery_evidence:
            slo = recovery_evidence.get("slo_status")
            should_fire = slo == "budget_exhausted"
            evidence = {"slo_status": slo}
        elif rule_id == "ALR-STALE-ANALYTICS" and recovery_evidence:
            inc5 = recovery_evidence.get("incidents", {}).get("INC-5-stale-analytics", {})
            should_fire = inc5.get("detected") and not inc5.get("recovered")
            evidence = inc5
        elif rule_id == "ALR-MANDATORY-TELEMETRY-MISSING" and total == 0:
            should_fire = rule.get("fire_when_no_session_telemetry", False)
            evidence = {"integration_audit_total": total}

        if not should_fire:
            continue

        candidate = {
            "alert_id": rule_id,
            "affected_service": rule.get("service"),
            "severity": rule.get("severity", "P3"),
            "detection_rule": rule.get("detection_rule"),
            "observation_evidence": evidence,
            "correlation_id": evidence.get("correlation_id"),
            "detection_timestamp_utc": now,
            "operational_owner": rule.get("owner"),
            "recommended_runbook": rule.get("runbook_id"),
            "escalation_required": rule.get("severity") in {"P1", "P2"},
        }
        fired.append(store.evaluate(candidate))

    return {
        "milestone": "M22",
        "synthetic": True,
        "rules_evaluated": len(rules),
        "alerts_fired": fired,
        "open_alerts": store.list_open(),
        "deduplicated_count": sum(1 for a in fired if a.get("deduplicated")),
    }