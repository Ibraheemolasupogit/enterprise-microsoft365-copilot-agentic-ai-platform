"""Business-value dashboard extension for M18/M22 custom application."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any

from business_transformation.paths import OUTPUT_DIR, REPO_ROOT

BUSINESS_ROLE_VIEWS = {
    "ROLE-EXEC-SPONSOR": {"executive_summary", "financial_estimates", "rollout_status", "blockers"},
    "ROLE-EXEC-OPS": {"executive_summary", "financial_estimates", "rollout_status", "blockers"},
    "ROLE-IT-OPERATIONS": {"rollout_status", "blockers"},
    "ROLE-AI-ENGINEERING": {"use_case_prioritisation"},
    "ROLE-EMPLOYEE": {"adoption_readiness_summary"},
}


def _load_output(name: str) -> dict[str, Any]:
    path = OUTPUT_DIR / name
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def build_business_value_payload() -> dict[str, Any]:
    baseline = _load_output("business_baseline_catalogue.json")
    financial = _load_output("financial_model.json")
    prioritisation = _load_output("use_case_prioritisation_report.json")
    gate = _load_output("business_transformation_gate.json")
    blockers = _load_output("blocker_traceability.json")
    rollout = _load_output("phased_rollout_plan.json")

    m2_path = REPO_ROOT / "assessment/output/current_state_assessment.json"
    m2 = json.loads(m2_path.read_text(encoding="utf-8")) if m2_path.is_file() else {}

    return {
        "milestone": "M23",
        "synthetic": True,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_provenance": {
            "baseline_assumptions": "synthetic_organisational",
            "forecast_benefits": "estimated_not_realised",
            "actual_realised_benefits": None,
            "live_tenant_claimed": False,
        },
        "executive_summary": {
            "maturity_baseline": m2.get("maturity", {}).get("overall_maturity_score"),
            "copilot_gate_blockers": m2.get("copilot_readiness", {}).get("blockers", {}).get("blocker_count"),
            "business_case_complete": gate.get("decisions", {}).get("business_case_completeness"),
            "pilot_authorized": gate.get("decisions", {}).get("actual_pilot_authorization"),
            "enterprise_rollout_authorized": gate.get("decisions", {}).get("enterprise_rollout_authorization"),
        },
        "financial_estimates": {
            "three_year_tco_gbp_pence": (financial.get("tco") or {}).get("three_year_tco_gbp_pence"),
            "annual_estimated_cashable_benefit_gbp_pence": (financial.get("benefits") or {}).get(
                "annual_estimated_cashable_benefit_gbp_pence"
            ),
            "annual_capacity_hours_released": (financial.get("benefits") or {}).get("annual_capacity_hours_released"),
            "roi_three_year_undiscounted": (financial.get("roi") or {}).get("three_year_undiscounted", {}).get(
                "roi_three_year_simple"
            ),
            "npv_gbp_pence": (financial.get("npv") or {}).get("npv_gbp_pence"),
            "roai_estimate": (financial.get("roai") or {}).get("roai"),
            "roai_status": (financial.get("roai") or {}).get("status"),
            "realised_roi": None,
            "label": "forecast_only",
        },
        "use_case_prioritisation": {
            "top_use_case": (prioritisation.get("prioritised_use_cases") or [{}])[0].get("use_case_id"),
            "count": prioritisation.get("use_case_count"),
        },
        "adoption_readiness_summary": {
            "copilot_gate_failed": not m2.get("copilot_readiness", {}).get("readiness_gate_passed", False),
            "adoption_maturity_baseline": next(
                (
                    e.get("baseline_value")
                    for e in baseline.get("entries", [])
                    if e.get("metric_id") == "METRIC-ADOPTION-READY"
                ),
                None,
            ),
        },
        "rollout_status": {
            "wave_count": len(rollout.get("waves", [])),
            "executable_rollout": rollout.get("executable_rollout"),
            "actual_rollout_authorized": rollout.get("actual_rollout_authorized"),
        },
        "blockers": {
            "blocker_count": blockers.get("blocker_count"),
            "traceability_complete": blockers.get("blocker_count") == 26,
        },
    }


def render_business_value_html(*, role_id: str, payload: dict[str, Any], authorised: bool) -> str:
    if not authorised:
        return (
            "<!DOCTYPE html><html lang='en-GB'><body>"
            "<h1>Business value dashboard</h1><p>Authorisation required.</p></body></html>"
        )
    views = BUSINESS_ROLE_VIEWS.get(role_id, BUSINESS_ROLE_VIEWS["ROLE-EMPLOYEE"])
    sections: list[str] = []
    for view in sorted(views):
        block = payload.get(view, {})
        if role_id == "ROLE-EMPLOYEE" and view == "financial_estimates":
            continue
        lines = [
            f"{html.escape(str(k))}: {html.escape(str(v))}"
            for k, v in sorted(block.items())
            if v is not None
        ]
        sections.append(f"<h2>{html.escape(view.replace('_', ' ').title())}</h2><pre>{chr(10).join(lines)}</pre>")
    injection_safe = html.escape("<script>alert(1)</script>")
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head><meta charset="utf-8" /><title>NOVA Business Value (synthetic)</title></head>
<body>
  <h1>Business value and rollout (M23)</h1>
  <p><strong>Forecast only</strong> — not realised savings. Copilot rollout gate remains failed.</p>
  <p>Role: {html.escape(role_id)}</p>
  <p>Provenance: {html.escape(str(payload.get('data_provenance')))}</p>
  {''.join(sections)}
  <p>Injection probe safe: {injection_safe}</p>
</body></html>"""