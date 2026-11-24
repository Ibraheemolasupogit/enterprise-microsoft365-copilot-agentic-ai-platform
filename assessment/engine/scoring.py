"""Maturity scoring, gap classification and blocker identification."""

from __future__ import annotations

from typing import Any

from .paths import SEVERITY_ORDER


def _round2(value: float) -> float:
    return round(value + 1e-12, 2)


def calculate_maturity(dimensions_doc: dict[str, Any], controls_doc: dict[str, Any]) -> dict[str, Any]:
    """Calculate reproducible maturity scores from control assessments."""
    dimensions = dimensions_doc["dimensions"]
    controls = controls_doc["controls"]

    by_dim: dict[str, list[dict[str, Any]]] = {d["id"]: [] for d in dimensions}
    unknown_unassessed: list[str] = []
    non_compliant: list[str] = []

    for control in controls:
        dim_id = control["dimension_id"]
        by_dim.setdefault(dim_id, []).append(control)
        if control.get("evidence_state") in {"unknown", "unassessed"} or control.get("score") is None:
            unknown_unassessed.append(control["id"])
        if control.get("compliance_state") == "non_compliant":
            non_compliant.append(control["id"])

    dimension_results = []
    scored_dimension_values: list[float] = []

    for dim in dimensions:
        dim_controls = by_dim.get(dim["id"], [])
        assessed_scores = [
            c["score"]
            for c in dim_controls
            if c.get("score") is not None and c.get("evidence_state") not in {"unknown", "unassessed"}
        ]
        total = len(dim_controls)
        assessed = len(assessed_scores)
        coverage = _round2(assessed / total) if total else 0.0
        if assessed_scores:
            score = _round2(sum(assessed_scores) / assessed)
            scored_dimension_values.append(score)
        else:
            score = None
        dimension_results.append(
            {
                "id": dim["id"],
                "name": dim["name"],
                "score": score,
                "coverage": coverage,
                "assessed_controls": assessed,
                "total_controls": total,
                "unassessed_or_unknown_controls": [
                    c["id"]
                    for c in dim_controls
                    if c.get("score") is None or c.get("evidence_state") in {"unknown", "unassessed"}
                ],
            }
        )

    overall = (
        _round2(sum(scored_dimension_values) / len(scored_dimension_values))
        if scored_dimension_values
        else None
    )

    return {
        "methodology": dimensions_doc.get("methodology", {}),
        "overall_maturity_score": overall,
        "dimensions": dimension_results,
        "unknown_or_unassessed_control_ids": sorted(unknown_unassessed),
        "non_compliant_control_ids": sorted(non_compliant),
        "notes": [
            "null/unassessed/unknown scores are excluded from means and never treated as compliant.",
            "Scores are derived from synthetic fixtures (assumed_synthetic), not live-tenant evidence.",
        ],
    }


def classify_gaps(gaps_doc: dict[str, Any]) -> dict[str, Any]:
    """Sort and summarise gaps by severity."""
    gaps = list(gaps_doc["gaps"])
    gaps_sorted = sorted(
        gaps,
        key=lambda g: (SEVERITY_ORDER.get(g["severity"], 99), g["id"]),
    )
    counts = {level: 0 for level in SEVERITY_ORDER}
    for gap in gaps_sorted:
        counts[gap["severity"]] = counts.get(gap["severity"], 0) + 1
    return {
        "counts_by_severity": counts,
        "gaps_prioritised": gaps_sorted,
    }


def identify_blockers(
    gaps_doc: dict[str, Any],
    controls_doc: dict[str, Any],
    *,
    critical_score_threshold: int = 1,
) -> dict[str, Any]:
    """Identify critical Copilot deployment blockers from gaps and critical controls."""
    gap_blockers = [
        {
            "type": "gap",
            "id": g["id"],
            "title": g["title"],
            "severity": g["severity"],
            "reason": "Marked deployment_blocker in readiness gap register",
        }
        for g in gaps_doc["gaps"]
        if g.get("deployment_blocker") is True
    ]

    control_blockers = []
    for control in controls_doc["controls"]:
        if not control.get("critical_for_copilot"):
            continue
        score = control.get("score")
        evidence_state = control.get("evidence_state")
        blocked = False
        reasons = []
        if evidence_state in {"unknown", "unassessed"} or score is None:
            blocked = True
            reasons.append("critical control lacks assessment evidence")
        elif isinstance(score, int) and score <= critical_score_threshold:
            blocked = True
            reasons.append(f"critical control score {score} <= {critical_score_threshold}")
        if blocked:
            control_blockers.append(
                {
                    "type": "control",
                    "id": control["id"],
                    "title": control["name"],
                    "severity": "critical",
                    "reason": "; ".join(reasons),
                    "score": score,
                    "evidence_state": evidence_state,
                }
            )

    readiness_gate_passed = len(gap_blockers) == 0 and len(control_blockers) == 0
    return {
        "readiness_gate_passed": readiness_gate_passed,
        "gap_blockers": sorted(gap_blockers, key=lambda b: b["id"]),
        "control_blockers": sorted(control_blockers, key=lambda b: b["id"]),
        "blocker_count": len(gap_blockers) + len(control_blockers),
    }


def build_remediation_register(
    classified_gaps: dict[str, Any],
    blockers: dict[str, Any],
) -> list[dict[str, Any]]:
    """Produce a prioritised remediation register from gaps."""
    register = []
    for index, gap in enumerate(classified_gaps["gaps_prioritised"], start=1):
        register.append(
            {
                "priority": index,
                "gap_id": gap["id"],
                "title": gap["title"],
                "severity": gap["severity"],
                "deployment_blocker": bool(gap.get("deployment_blocker")),
                "remediation": gap["remediation"],
                "accountable_owner": gap["accountable_owner"],
                "affected_capabilities": gap.get("affected_capabilities", []),
                "business_impact": gap.get("business_impact"),
            }
        )
    # Stable annotation of blocker intersection
    blocker_ids = {b["id"] for b in blockers["gap_blockers"]}
    for item in register:
        item["blocks_copilot_readiness_gate"] = item["gap_id"] in blocker_ids
    return register
