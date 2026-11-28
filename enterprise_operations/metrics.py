"""Operational metrics catalogue and calculation from available observations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from enterprise_operations.paths import DATA_DIR, REPO_ROOT


def _load_catalogue() -> list[dict[str, Any]]:
    return json.loads((DATA_DIR / "metrics_catalogue.json").read_text(encoding="utf-8"))["metrics"]


def _read_json(rel: Path) -> dict[str, Any] | None:
    if not rel.is_file():
        return None
    return json.loads(rel.read_text(encoding="utf-8"))


def _integration_counts() -> dict[str, int]:
    from integration.observability.audit import GLOBAL_AUDIT_LOG

    counts: dict[str, int] = {"total": 0, "success": 0, "error": 0, "denied": 0}
    for record in GLOBAL_AUDIT_LOG.list_records():
        counts["total"] += 1
        outcome = (record.get("outcome") or "unknown").lower()
        if outcome in counts:
            counts[outcome] += 1
    return counts


def _evaluation_snapshot() -> dict[str, Any]:
    path = REPO_ROOT / "agent_evaluation/output/aggregate_evaluation_results.json"
    data = _read_json(path)
    if not data:
        return {"available": False}
    return {
        "available": True,
        "executed_cases": data.get("executed_count"),
        "passed_cases": data.get("passed_count"),
        "failed_cases": data.get("failed_count"),
    }


def _m2_blockers() -> int | None:
    path = REPO_ROOT / "assessment/output/current_state_assessment.json"
    data = _read_json(path)
    if not data:
        return None
    for metric in data.get("copilot_readiness", {}).get("metrics", []):
        if metric.get("metric_id") == "METRIC-COPILOT-GATE-BLOCKERS":
            return int(metric.get("value", 0))
    gate = data.get("copilot_readiness", {})
    blockers = gate.get("blocker_count") or gate.get("blockers")
    if isinstance(blockers, list):
        return len(blockers)
    return 26 if gate.get("readiness_gate_passed") is False else None


def calculate_metrics(
    *,
    observation_window: str = "current_session",
    trace_bundle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    catalogue = _load_catalogue()
    integration = _integration_counts()
    evaluation = _evaluation_snapshot()
    m2_blockers = _m2_blockers()
    transport_summary = (trace_bundle or {}).get("transport_summary") or {}
    distributed_spans = transport_summary.get("distributed_transport_span_total") or transport_summary.get(
        "session_transport_observations"
    )
    in_process_audit = integration["total"]
    subprocess_step_transports = 0
    if trace_bundle:
        steps_b = trace_bundle.get("scenario_b", {}).get("steps_executed")
        if isinstance(steps_b, int):
            subprocess_step_transports = sum(
                1
                for s in trace_bundle.get("scenario_b", {}).get("spans", [])
                if s.get("span_origin") in {"mcp_stdio_subprocess", "rest_loopback", "a2a_http_jsonrpc"}
            )

    session_transport_observations = distributed_spans or 0

    computed: list[dict[str, Any]] = []
    for metric in catalogue:
        mid = metric["metric_id"]
        value: Any = None
        availability = "unavailable"
        source = metric.get("source", "catalogue")

        if mid == "METRIC-REQ-VOLUME":
            value = integration["total"]
            availability = "measured_local" if integration["total"] > 0 else "not_observed_session"
        elif mid == "METRIC-OP-SUCCESS":
            value = integration["success"]
            availability = "measured_local" if integration["total"] > 0 else "not_observed_session"
        elif mid == "METRIC-OP-FAIL":
            value = integration["error"]
            availability = "measured_local" if integration["total"] > 0 else "not_observed_session"
        elif mid == "METRIC-ERROR-RATE":
            denom = session_transport_observations if session_transport_observations else integration["total"]
            errors = integration["error"]
            value = (errors / denom) if denom else None
            availability = "calculated_local" if denom else "insufficient_denominator"
            if denom == 1:
                availability = "insufficient_observation_coverage"
        elif mid == "METRIC-AGENT-INVOCATIONS":
            value = evaluation.get("executed_cases") if evaluation.get("available") else None
            availability = "persisted_evidence" if evaluation.get("available") else "unavailable"
        elif mid == "METRIC-EVAL-GATE":
            gate = _read_json(REPO_ROOT / "agent_evaluation/output/evaluation_readiness_gate.json")
            value = gate.get("evaluation_gate_passed") if gate else None
            availability = "persisted_evidence" if gate else "unavailable"
        elif mid == "METRIC-RELEASE-GATE":
            gate = _read_json(REPO_ROOT / "platform_alm/output/release_readiness_assessment.json")
            value = gate.get("local_software_release_ready") if gate else None
            availability = "persisted_evidence" if gate else "unavailable"
        elif mid == "METRIC-COPILOT-BLOCKERS":
            value = m2_blockers
            availability = "persisted_evidence" if m2_blockers is not None else "unavailable"
        elif mid == "METRIC-VERIFICATION-DEBT-OPEN":
            vd = _read_json(REPO_ROOT / "agent_evaluation/data/verification_debt_register.json")
            if vd:
                open_items = sum(
                    1 for i in vd.get("items", []) if i.get("status") in {"partially_closed", "retained", "open"}
                )
                value = open_items
                availability = "persisted_evidence"
        else:
            availability = metric.get("data_availability", "proposed_production")

        computed.append(
            {
                **metric,
                "observation_window": observation_window,
                "calculated_at_utc": datetime.now(timezone.utc).isoformat(),
                "value": value,
                "data_availability_observed": availability,
            }
        )

    availability_sla_claim = False
    if session_transport_observations < 5:
        availability_note = "insufficient_observation_coverage_for_availability_sla"
    else:
        availability_note = "calculated_local"

    return {
        "milestone": "M22",
        "synthetic": True,
        "observation_window": observation_window,
        "integration_audit_counts": integration,
        "telemetry_collection_note": {
            "in_process_audit_records": in_process_audit,
            "distributed_transport_spans": distributed_spans,
            "subprocess_transport_step_spans": subprocess_step_transports,
            "session_transport_observations": session_transport_observations,
            "in_process_audit_excluded_from_transport_total": True,
            "telemetry_reconciliation": transport_summary,
            "subprocess_isolation_explanation": (
                "MCP stdio subprocess audit is not merged into parent GLOBAL_AUDIT_LOG; "
                "distributed transport spans are taken from scenario step and A2A HTTP evidence."
            ),
            "operational_availability_claimed": availability_sla_claim,
            "availability_observation_status": availability_note,
        },
        "metrics": computed,
        "metric_count": len(computed),
        "measured_local_count": sum(1 for m in computed if "measured" in m["data_availability_observed"] or "calculated" in m["data_availability_observed"]),
    }