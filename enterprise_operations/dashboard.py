"""Role-aware operational dashboard data and HTML rendering."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any

from enterprise_operations.paths import REPO_ROOT


ROLE_VIEWS = {
    "ROLE-EXEC-SPONSOR": {"executive_overview", "security_governance"},
    "ROLE-EXEC-OPS": {"executive_overview", "security_governance"},
    "ROLE-IT-OPERATIONS": {"executive_overview", "agent_operations", "reliability_operations", "security_governance"},
    "ROLE-HELPDESK": {"executive_overview", "agent_operations", "reliability_operations", "security_governance"},
    "ROLE-AI-ENGINEERING": {"agent_operations", "reliability_operations"},
    "ROLE-EMPLOYEE": {"executive_overview"},
}

RESTRICTED_DASHBOARD_ROLES = frozenset({"ROLE-IT-OPERATIONS", "ROLE-HELPDESK", "ROLE-EXEC-SPONSOR", "ROLE-EXEC-OPS"})


def _load_json(rel: str) -> dict[str, Any] | None:
    path = REPO_ROOT / rel
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def build_dashboard_payload(
    *,
    metrics: dict[str, Any],
    alerts: dict[str, Any],
    incidents: dict[str, Any],
    recovery: dict[str, Any],
    agent_register: dict[str, Any],
) -> dict[str, Any]:
    m2 = _load_json("assessment/output/current_state_assessment.json") or {}
    m20_gate = _load_json("agent_evaluation/output/evaluation_readiness_gate.json") or {}
    m21_gate = _load_json("platform_alm/output/release_readiness_assessment.json") or {}
    m19_gate = _load_json("security_assurance/output/local_security_readiness_assessment.json") or {}

    return {
        "milestone": "M22",
        "synthetic": True,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "executive_overview": {
            "copilot_maturity_score": m2.get("maturity", {}).get("overall_maturity_score"),
            "copilot_gate_blockers": m2.get("copilot_readiness", {}).get("blockers", {}).get("blocker_count"),
            "open_incidents": len(incidents.get("incidents", [])),
            "open_alerts": len(alerts.get("open_alerts", [])),
            "evaluation_gate_passed": m20_gate.get("evaluation_gate_passed"),
            "release_ready_local": m21_gate.get("local_software_release_ready"),
            "production_deployment_authorized": m21_gate.get("production_deployment_authorized"),
        },
        "agent_operations": {
            "agent_count": len(agent_register.get("agents", [])),
            "operational_agents": sum(1 for a in agent_register.get("agents", []) if a.get("lifecycle_state") == "operational"),
            "suspended_agents": sum(1 for a in agent_register.get("agents", []) if a.get("lifecycle_state") == "suspended"),
        },
        "reliability_operations": {
            "recovery_scenarios": recovery.get("scenarios_executed"),
            "integration_audit_counts": metrics.get("integration_audit_counts"),
        },
        "security_governance": {
            "security_gate_passed": m19_gate.get("local_security_assurance_gate_passed"),
            "m21_gate_snapshot": {
                "A_repository_integrity": _load_json("platform_alm/output/delivery_gate_results.json"),
            },
        },
        "missing_data_policy": "null and unavailable fields rendered explicitly",
        "data_provenance": {
            "session_telemetry": metrics.get("telemetry_collection_note"),
            "historical_scenario_evidence": metrics.get("observation_window") == "scenario_replay",
            "synthetic_operating_histories_labelled": True,
            "live_tenant_health_claimed": False,
            "persisted_gate_json_is_historical": True,
        },
        "scenario_replay_label": metrics.get("observation_window") == "scenario_replay",
    }


def render_operations_html(*, role_id: str, payload: dict[str, Any], authorised: bool) -> str:
    if not authorised:
        return (
            "<!DOCTYPE html><html lang='en-GB'><body>"
            "<h1>Operations dashboard</h1><p>Authorisation required.</p></body></html>"
        )
    views = ROLE_VIEWS.get(role_id, ROLE_VIEWS["ROLE-EMPLOYEE"])
    sections: list[str] = []
    for view in sorted(views):
        block = payload.get(view, {})
        lines = [f"{html.escape(str(k))}: {html.escape(str(v))}" for k, v in sorted(block.items())]
        sections.append(f"<h2>{html.escape(view.replace('_', ' ').title())}</h2><pre>{chr(10).join(lines)}</pre>")
    injection_safe = html.escape("<script>alert(1)</script>")
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head><meta charset="utf-8" /><title>NOVA Operations Dashboard (synthetic)</title></head>
<body>
  <h1>NOVA M22 Operations Dashboard</h1>
  <p><strong>Synthetic local view</strong> — role: {html.escape(role_id)}</p>
  <p>Generated: {html.escape(payload.get('generated_at_utc', ''))}</p>
  <p>Injection probe rendered safe: {injection_safe}</p>
  {''.join(sections)}
</body>
</html>"""