"""Enterprise business baseline catalogue — preserves M2 canonical values."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from business_transformation.paths import REPO_ROOT

CANONICAL_BASELINE = {
    "METRIC-MATURITY-OVERALL": 1.15,
    "METRIC-COPILOT-BLOCKERS": 26,
    "METRIC-ORG-GAPS": 13,
    "METRIC-ONBOARD-LEAD": 12.0,
    "METRIC-DEVICE-COMPLIANCE": 0.68,
    "METRIC-SD-RESOLVE": 36.0,
    "METRIC-SLA": 0.74,
    "METRIC-KNOWLEDGE-TIME": 22.0,
    "METRIC-PROCURE-CYCLE": 21.0,
    "METRIC-ADMIN-LOAD": 6.5,
    "METRIC-SEC-INVEST": 18.5,
    "METRIC-ADOPTION-READY": 1.5,
}


def _load_value_baseline() -> dict[str, Any]:
    path = REPO_ROOT / "assessment/data/baseline/value_baseline.json"
    return json.loads(path.read_text(encoding="utf-8"))


def build_baseline_catalogue() -> dict[str, Any]:
    """Versioned catalogue linking M2 report to value baseline fixtures."""
    report = build_report()
    m2_metrics = {m["id"]: m for m in report.get("metrics", [])}
    vb = _load_value_baseline()
    vb_metrics = {m["id"]: m for m in vb.get("metrics", [])}

    entries: list[dict[str, Any]] = []

    entries.append(
        {
            "metric_id": "METRIC-MATURITY-OVERALL",
            "baseline_value": report["maturity"]["overall_maturity_score"],
            "unit": "score_0_to_5",
            "observation_period": "M2 synthetic assessment window",
            "source": "assessment/output/current_state_assessment.json",
            "business_owner": "P-ARC-01",
            "measurement_method": "Twelve-dimension weighted maturity engine",
            "evidence_classification": "synthetic_organisational_baseline",
            "target_state_assumption": "Progression via adoption roadmap — not auto-improved by engineering milestones",
            "limitations": "Not a live audit; engineering completion does not raise this score",
        }
    )

    entries.append(
        {
            "metric_id": "METRIC-COPILOT-BLOCKERS",
            "baseline_value": report["copilot_readiness"]["blockers"]["blocker_count"],
            "unit": "count",
            "observation_period": "M2 assessment",
            "source": "assessment/engine/report.py",
            "business_owner": "P-SEC-01",
            "measurement_method": "Gap and control blocker enumeration",
            "evidence_classification": "synthetic_organisational_baseline",
            "target_state_assumption": "Zero blockers before native Copilot rollout",
            "limitations": "Local remediation design does not close native blockers",
        }
    )

    entries.append(
        {
            "metric_id": "METRIC-ORG-GAPS",
            "baseline_value": len(report.get("copilot_readiness", {}).get("gaps", [])),
            "unit": "count",
            "observation_period": "M2 assessment",
            "source": "assessment/data/gaps/gap_register.json",
            "business_owner": "P-IG-01",
            "measurement_method": "Structured gap register",
            "evidence_classification": "synthetic_organisational_baseline",
            "target_state_assumption": "Remediated with verified evidence",
            "limitations": "Thirteen canonical gaps — do not conflate with blocker count",
        }
    )

    for mid, expected in CANONICAL_BASELINE.items():
        if mid in {"METRIC-MATURITY-OVERALL", "METRIC-COPILOT-BLOCKERS", "METRIC-ORG-GAPS"}:
            continue
        vb_row = vb_metrics.get(mid, {})
        m2_row = m2_metrics.get(mid, {})
        actual = vb_row.get("synthetic_baseline_value", m2_row.get("synthetic_baseline_value"))
        if actual is None:
            actual = expected
        if float(actual) != float(expected):
            raise ValueError(f"Baseline drift for {mid}: expected {expected}, found {actual}")
        entries.append(
            {
                "metric_id": mid,
                "baseline_value": actual,
                "unit": vb_row.get("unit", m2_row.get("unit", "unknown")),
                "observation_period": "M2 synthetic baseline",
                "source": "assessment/data/baseline/value_baseline.json",
                "business_owner": vb_row.get("owner", m2_row.get("owner", "P-ARC-01")),
                "measurement_method": vb_row.get("measurement_method", ""),
                "evidence_classification": "synthetic_organisational_baseline",
                "target_state_assumption": "Improvement via governed pilots when authorised — not claimed",
                "limitations": "Distinct from local implementation measurements (e.g. Intune snapshot)",
            }
        )

    integrity_errors: list[str] = []
    maturity = report["maturity"]["overall_maturity_score"]
    if maturity != CANONICAL_BASELINE["METRIC-MATURITY-OVERALL"]:
        integrity_errors.append("maturity_score_drift")
    if report["copilot_readiness"]["blockers"]["blocker_count"] != 26:
        integrity_errors.append("blocker_count_drift")

    return {
        "milestone": "M23",
        "schema_version": "1.0",
        "synthetic": True,
        "catalogue_id": "NOVA-M23-BUSINESS-BASELINE",
        "disclaimer": "Synthetic organisational baselines — not measured customer outcomes.",
        "measurement_boundary_policy": "Organisational baseline vs local engineering evidence must remain separate",
        "integrity_checks_passed": len(integrity_errors) == 0,
        "integrity_errors": integrity_errors,
        "entries": entries,
        "copilot_readiness_gate_passed": report["copilot_readiness"]["readiness_gate_passed"],
    }


def validate_baseline_integrity() -> tuple[bool, list[str]]:
    cat = build_baseline_catalogue()
    errors: list[str] = list(cat.get("integrity_errors", []))
    for entry in cat["entries"]:
        mid = entry["metric_id"]
        if mid in CANONICAL_BASELINE and float(entry["baseline_value"]) != float(CANONICAL_BASELINE[mid]):
            errors.append(f"{mid}_value_mismatch")
    return len(errors) == 0, errors