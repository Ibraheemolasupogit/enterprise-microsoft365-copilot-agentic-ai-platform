"""M22 operational observability evidence generation."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from enterprise_operations.agent_quality import build_operational_quality_report
from enterprise_operations.agent_register import enrich_register_from_dataset
from enterprise_operations.alerts import evaluate_alerts
from enterprise_operations.correlation import build_distributed_trace_evidence
from enterprise_operations.cost import calculate_cost_observations
from enterprise_operations.dashboard import build_dashboard_payload
from enterprise_operations.gap_assessment import build_gap_assessment
from enterprise_operations.incidents import build_incident_records
from enterprise_operations.markdown import render_gap_assessment_md, render_operating_model
from enterprise_operations.metrics import calculate_metrics
from enterprise_operations.paths import DATA_DIR, DOCS_DIR, OUTPUT_DIR
from enterprise_operations.readiness_gate import evaluate_operational_readiness
from enterprise_operations.recovery import run_recovery_scenarios
from enterprise_operations.sli_slo import build_slo_report
from enterprise_operations.telemetry_contract import load_contract_schema, opentelemetry_alignment_note
from enterprise_operations.verification_debt_ops import build_operational_mapping


def _write(name: str, payload: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def _write_text(rel: Path, content: str) -> None:
    rel.parent.mkdir(parents=True, exist_ok=True)
    rel.write_text(content, encoding="utf-8")
    print(f"Wrote {rel}")


def main() -> int:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    gap = build_gap_assessment()
    _write("observability_gap_assessment.json", gap)
    _write_text(DOCS_DIR / "observability-gap-assessment.md", render_gap_assessment_md(gap))

    contract = load_contract_schema()
    contract["opentelemetry"] = opentelemetry_alignment_note()
    _write("enterprise_telemetry_contract.json", contract)
    _write_text(DOCS_DIR / "enterprise-telemetry-contract.md", json.dumps(contract, indent=2) + "\n")

    trace = build_distributed_trace_evidence()
    _write("distributed_trace_evidence.json", trace)

    metrics = calculate_metrics(observation_window="m22_module_execution", trace_bundle=trace)
    _write("operational_metrics_report.json", metrics)

    integration = metrics.get("integration_audit_counts", {})
    transport_obs = (metrics.get("telemetry_collection_note") or {}).get("session_transport_observations", 0)
    total = int(transport_obs or integration.get("total", 0))
    success = integration.get("success", 0)
    latencies: list[float] = []
    from integration.observability.metrics import GLOBAL_METRICS

    for vals in GLOBAL_METRICS.latencies_ms.values():
        latencies.extend(vals)

    slo = build_slo_report(local_success=success, local_total=total, latency_samples=latencies)
    _write("sli_slo_error_budget_report.json", slo)

    recovery = run_recovery_scenarios()
    _write("incident_recovery_evidence.json", recovery)

    gate_snapshot = {
        "m20_evaluation_gate_passed": gap.get("independent_gates_snapshot", {}).get("m20_evaluation_gate_passed"),
        "m21_release_ready": gap.get("independent_gates_snapshot", {}).get("m21_local_release_ready"),
    }
    slo_status = None
    for svc in slo.get("services", []):
        if svc.get("error_budget", {}).get("status") == "budget_exhausted":
            slo_status = "budget_exhausted"
    alerts = evaluate_alerts(
        metrics=metrics,
        gate_snapshot=gate_snapshot,
        recovery_evidence={"incidents": recovery["incidents"], "slo_status": slo_status},
    )
    _write("operational_alerts.json", alerts)
    _write("alert_rule_catalogue.json", json.loads((DATA_DIR / "alert_rules.json").read_text(encoding="utf-8")))

    incidents_payload = build_incident_records(alerts)
    mgr = incidents_payload.pop("_manager", None)

    final_incidents = {
        "milestone": "M22",
        "synthetic": True,
        "incidents": mgr.list_incidents() if mgr else incidents_payload.get("incidents", []),
        "incident_count": len(mgr.list_incidents()) if mgr else incidents_payload.get("incident_count", 0),
        "open_incidents_remain_until_recovery_evidence": True,
    }
    _write("operational_incidents.json", final_incidents)
    incidents_payload = final_incidents

    agent_register = enrich_register_from_dataset()
    _write("agent_operating_register.json", agent_register)

    quality = build_operational_quality_report()
    _write("agent_operational_quality_report.json", quality)

    cost = calculate_cost_observations()
    _write("capacity_cost_monitoring.json", cost)

    dashboard = build_dashboard_payload(
        metrics=metrics,
        alerts=alerts,
        incidents=incidents_payload,
        recovery=recovery,
        agent_register=agent_register,
    )
    _write("service_health_dashboard.json", dashboard)

    vd_map = build_operational_mapping()
    _write("verification_debt_operational_mapping.json", vd_map)

    readiness = evaluate_operational_readiness(
        trace_evidence=trace,
        metrics=metrics,
        alerts=alerts,
        incidents=incidents_payload,
        recovery=recovery,
    )
    _write("operational_readiness_assessment.json", readiness)

    _write(
        "operational_operating_posture.json",
        {
            "milestone": "M22",
            "synthetic": True,
            "local_operational_readiness_passed": readiness["local_operational_readiness_passed"],
            "production_deployment_authorized": False,
            "native_monitoring_deployed": False,
            "runbook_count": len(json.loads((DATA_DIR / "runbooks.json").read_text(encoding="utf-8"))["runbooks"]),
            "correlation_scenarios_passed": trace.get("scenario_b", {}).get("passed")
            and trace.get("scenario_f", {}).get("passed"),
        },
    )

    _write_text(DOCS_DIR / "operating-model.md", render_operating_model())
    _write_text(
        DOCS_DIR / "native-microsoft-observability-mapping.md",
        json.dumps(json.loads((DATA_DIR / "native_observability_mapping.json").read_text(encoding="utf-8")), indent=2) + "\n",
    )
    _write_text(
        DOCS_DIR / "capacity-cost-monitoring.md",
        "See `enterprise_operations/data/cost_monitoring_model.json` and generated `capacity_cost_monitoring.json`.\n",
    )
    _write_text(DOCS_DIR / "verification-debt-operational-mapping.md", json.dumps(vd_map, indent=2) + "\n")
    _write_text(DOCS_DIR / "operational-review-cadence.md", render_operating_model())
    _write("raci_matrix.json", json.loads((DATA_DIR / "raci_matrix.json").read_text(encoding="utf-8")))
    _write("continuous_improvement_backlog.json", json.loads((DATA_DIR / "improvement_backlog.json").read_text(encoding="utf-8")))
    _write("residual_limitations.json", {"limitations": vd_map["retained_limitations"], "synthetic": True})

    if not readiness["local_operational_readiness_passed"]:
        print("M22 operational readiness gate FAILED:", readiness["failures"], file=sys.stderr)
        return 1
    print("M22 operational readiness gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())