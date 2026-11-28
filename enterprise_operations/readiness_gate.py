"""M22 operational readiness gate — independent from M19/M20/M21."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from enterprise_operations.paths import DATA_DIR, REPO_ROOT


def evaluate_operational_readiness(
    *,
    trace_evidence: dict[str, Any],
    metrics: dict[str, Any],
    alerts: dict[str, Any],
    incidents: dict[str, Any],
    recovery: dict[str, Any],
) -> dict[str, Any]:
    failures: list[str] = []
    mandatory_runbooks = json.loads((DATA_DIR / "runbooks.json").read_text(encoding="utf-8"))["runbooks"]
    runbook_ids = {rb["runbook_id"] for rb in mandatory_runbooks}

    if not trace_evidence.get("scenario_b", {}).get("correlation_id"):
        failures.append("missing_scenario_b_correlation")
    if not trace_evidence.get("scenario_f", {}).get("correlation_id"):
        failures.append("missing_scenario_f_correlation")

    transport_summary = trace_evidence.get("transport_summary") or {}
    if not transport_summary.get("minimum_transport_boundary_met"):
        failures.append("missing_actual_transport_boundary")

    if not trace_evidence.get("scenario_b", {}).get("correlation_propagated_on_steps", True):
        failures.append("scenario_b_correlation_not_propagated")

    for rb_id in {
        "RB-MCP-TRANSPORT-FAILURE",
        "RB-AMBIGUOUS-BUSINESS-TRANSACTION",
        "RB-A2A-SPECIALIST-FAILURE",
        "RB-SALESFORCE-DEAD-LETTER",
        "RB-STALE-FABRIC-EVIDENCE",
        "RB-FAILED-EVALUATION-GATE",
    }:
        if rb_id not in runbook_ids:
            failures.append(f"missing_runbook_{rb_id}")

    open_incidents = incidents.get("incidents", [])
    for inc in open_incidents:
        if inc.get("status") in {"open", "investigating", "reopened"} and not inc.get("owner"):
            failures.append(f"incident_without_owner_{inc.get('incident_id')}")

    inc2 = recovery.get("incidents", {}).get("INC-2-ambiguous-mutation", {})
    if inc2.get("recovered") and not inc2.get("evidence", {}).get("transaction_evidence_complete"):
        failures.append("ambiguous_mutation_missing_recovery_counts")

    neg = recovery.get("controlled_gate_failure_execution") or {}
    if not neg.get("controlled_gate_execution"):
        failures.append("gate_failure_controlled_execution_missing")
    if not neg.get("m20_failure_alert_detected"):
        failures.append("gate_failure_alert_not_detected")
    if not neg.get("unauthorized_resolution_denied"):
        failures.append("gate_failure_incident_resolved_without_evidence")

    m20_path = REPO_ROOT / "agent_evaluation/output/evaluation_readiness_gate.json"
    m19_path = REPO_ROOT / "security_assurance/output/local_security_readiness_assessment.json"
    m21_path = REPO_ROOT / "platform_alm/output/release_readiness_assessment.json"
    if not m20_path.is_file() or not m19_path.is_file():
        failures.append("mandatory_gate_evidence_missing")
    m20 = json.loads(m20_path.read_text(encoding="utf-8")) if m20_path.is_file() else {}
    m19 = json.loads(m19_path.read_text(encoding="utf-8")) if m19_path.is_file() else {}
    m21 = json.loads(m21_path.read_text(encoding="utf-8")) if m21_path.is_file() else {}

    if not m19.get("local_security_assurance_gate_passed"):
        failures.append("m19_security_gate_failed")
    if not m20.get("evaluation_gate_passed"):
        failures.append("m20_evaluation_gate_failed")

    metrics_note = metrics.get("telemetry_collection_note") or {}
    if metrics_note.get("availability_observation_status") == "insufficient_observation_coverage_for_availability_sla":
        pass  # Expected — not a readiness failure

    report = build_report()
    m2_ok = report["maturity"]["overall_maturity_score"] == M2_EXPECTED_MATURITY
    blockers = report["copilot_readiness"]["blockers"]["blocker_count"]
    m2_copilot_gate_failed = blockers == M2_EXPECTED_BLOCKERS and not report["copilot_readiness"]["readiness_gate_passed"]

    gate_passed = len(failures) == 0

    return {
        "milestone": "M22",
        "synthetic": True,
        "local_operational_readiness_passed": gate_passed,
        "local_release_readiness": m21.get("local_software_release_ready"),
        "copilot_rollout_readiness": False,
        "native_production_operating_readiness": False,
        "m2_copilot_gate_preserved": m2_copilot_gate_failed,
        "m2_maturity_preserved": m2_ok,
        "m2_blocker_count": blockers,
        "independent_gate_outcomes": {
            "m19_security_gate_passed": m19.get("local_security_assurance_gate_passed"),
            "m20_evaluation_gate_passed": m20.get("evaluation_gate_passed"),
            "m21_local_release_ready": m21.get("local_software_release_ready"),
            "m21_production_deployment_authorized": m21.get("production_deployment_authorized"),
            "m22_operational_readiness_passed": gate_passed,
        },
        "recovery_scenarios_executed": recovery.get("scenarios_executed"),
        "alert_rules_evaluated": alerts.get("rules_evaluated"),
        "metric_calculations_present": metrics.get("metric_count", 0) > 0,
        "failures": failures,
        "production_deployment_authorized": False,
    }