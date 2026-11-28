"""Render human-readable M23 adoption artefacts."""

from __future__ import annotations

import json
from typing import Any

from agent_evaluation.markdown import render_markdown


def render_executive_business_case(doc: dict[str, Any], financial: dict[str, Any], gate: dict[str, Any]) -> str:
    decisions = gate.get("decisions", {})
    lines = [
        "# Executive business case — NOVA Healthcare (synthetic)",
        "",
        "## Executive summary",
        doc.get("executive_summary", ""),
        "",
        "## Customer background",
        doc.get("customer_background", ""),
        "",
        "## Current organisational challenges",
        *(f"- {c}" for c in doc.get("challenges", [])),
        "",
        "## Transformation objectives",
        *(f"- {o}" for o in doc.get("objectives", [])),
        "",
        "## Recommended solution",
        doc.get("recommended_solution", ""),
        "",
        "## Proposed investment (estimated)",
        f"- Three-year TCO (pence): {financial.get('tco', {}).get('three_year_tco_gbp_pence')}",
        f"- Annual estimated cashable benefit (pence): {financial.get('benefits', {}).get('annual_estimated_cashable_benefit_gbp_pence')}",
        f"- ROI (three-year undiscounted): {financial.get('roi', {}).get('three_year_undiscounted', {}).get('roi_three_year_simple')}",
        f"- NPV (pence): {financial.get('npv', {}).get('npv_gbp_pence')}",
        f"- Realised ROI: unavailable",
        "",
        "## Decision requested",
        doc.get("decision_requested", ""),
        "",
        "## Conditions for proceeding",
        *(f"- {c}" for c in doc.get("conditions", [])),
        "",
        "## Gate status",
        f"- Business case complete: {decisions.get('business_case_completeness')}",
        f"- Pilot authorized: {decisions.get('actual_pilot_authorization')}",
        f"- Enterprise rollout authorized: {decisions.get('enterprise_rollout_authorization')}",
        "",
        "_All financial figures are estimates unless otherwise evidenced._",
        "",
    ]
    return render_markdown(lines)


def render_solution_narrative(doc: dict[str, Any]) -> str:
    lines = [
        "# Solution engineering narrative (customer-facing)",
        "",
        doc.get("introduction", ""),
        "",
        "## Representative customer questions",
    ]
    for qa in doc.get("questions", []):
        lines.append(f"### {qa.get('question')}")
        lines.append(qa.get("answer", ""))
        lines.append("")
    return render_markdown(lines)


def load_json_data(path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))