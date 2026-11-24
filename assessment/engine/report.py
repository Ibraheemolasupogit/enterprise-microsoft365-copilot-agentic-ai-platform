"""Deterministic current-state assessment report generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .paths import OUTPUT_ROOT
from .scoring import (
    build_remediation_register,
    calculate_maturity,
    classify_gaps,
    identify_blockers,
)
from .validate import validate_assessment_bundle


def build_report(bundle: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build a canonical, clock-free assessment report from validated inputs."""
    if bundle is None:
        bundle = validate_assessment_bundle()

    maturity = calculate_maturity(bundle["dimensions"], bundle["controls"])
    classified = classify_gaps(bundle["gaps"])
    blockers = identify_blockers(bundle["gaps"], bundle["controls"])
    remediation = build_remediation_register(classified, blockers)

    estate_inventory = {
        name: {
            "assessment_id": doc["assessment_id"],
            "evidence_class": doc.get("evidence_class", "assumed_synthetic"),
        }
        for name, doc in sorted(bundle["estate"].items())
    }

    metrics = sorted(bundle["baseline"]["metrics"], key=lambda m: m["id"])
    processes = sorted(bundle["processes"]["processes"], key=lambda p: p["id"])

    report = {
        "report_id": "NOVA-M2-CURRENT-STATE-REPORT",
        "milestone": "M2",
        "organisation": "NOVA Healthcare Services",
        "synthetic": True,
        "evidence_class": "assumed_synthetic",
        "disclaimer": (
            "Synthetic current-state assessment. Figures are fixtures for programme design, "
            "not measured customer outcomes or live-tenant audit results."
        ),
        "estate_inventory": estate_inventory,
        "maturity": maturity,
        "copilot_readiness": {
            "readiness_gate_passed": blockers["readiness_gate_passed"],
            "severity_counts": classified["counts_by_severity"],
            "gaps": classified["gaps_prioritised"],
            "blockers": blockers,
        },
        "processes": processes,
        "value_baseline": {
            "disclaimer": bundle["baseline"].get("disclaimer"),
            "roai_method": bundle["baseline"].get("roai_method"),
            "horizons": bundle["baseline"].get("horizons"),
            "metrics": metrics,
            "use_case_priorities": bundle["baseline"].get("use_case_priorities"),
        },
        "remediation_register": remediation,
    }
    return report


def canonical_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def write_report(path: Path | None = None, bundle: dict[str, Any] | None = None) -> Path:
    destination = path or (OUTPUT_ROOT / "current_state_assessment.json")
    destination.parent.mkdir(parents=True, exist_ok=True)
    report = build_report(bundle)
    destination.write_text(canonical_json(report), encoding="utf-8")
    return destination
