"""26 Copilot blocker and 13 organisational gap traceability."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from assessment.engine.traceability import (
    EXPECTED_COPILOT_BLOCKER_COUNT,
    compute_blocker_remediation_paths,
)
from business_transformation.paths import REPO_ROOT


def build_blocker_traceability() -> dict[str, Any]:
    m2 = build_report()
    remediation = json.loads(
        (REPO_ROOT / "assessment/data/m3/remediation_plan.json").read_text(encoding="utf-8")
    )
    items = remediation.get("remediation_items", remediation.get("items", []))
    paths = compute_blocker_remediation_paths(m2, items)

    gaps = m2.get("copilot_readiness", {}).get("gaps", [])
    gap_ids = sorted(g["id"] for g in gaps)

    matrix: list[dict[str, Any]] = []
    for entry in paths:
        bid = entry["blocker_id"]
        gap_link = bid if bid.startswith("GAP-") else None
        matrix.append(
            {
                "assessment_identifier": bid,
                "associated_organisational_gap": gap_link,
                "required_remediation_ids": entry["remediation_ids"],
                "responsible_owner": _owner_for_blocker(bid, m2),
                "local_implementation_evidence": "design_only",
                "native_platform_verification_required": True,
                "rollout_dependency": True,
                "blocker_status": "open",
                "local_design_only": True,
                "actual_closed": False,
            }
        )

    gap_matrix = []
    for gid in gap_ids:
        gap_matrix.append(
            {
                "gap_id": gid,
                "copilot_blocker": gid in {e["assessment_identifier"] for e in matrix},
                "remediation_status": "not_native_closed",
                "local_implementation": "partial_design_in_milestones",
            }
        )

    blocker_count = len(matrix)
    if blocker_count != EXPECTED_COPILOT_BLOCKER_COUNT:
        raise ValueError(f"expected {EXPECTED_COPILOT_BLOCKER_COUNT} blockers, found {blocker_count}")
    if len(gap_ids) != 13:
        raise ValueError(f"expected 13 gaps, found {len(gap_ids)}")

    return {
        "milestone": "M23",
        "synthetic": True,
        "copilot_readiness_gate_passed": m2["copilot_readiness"]["readiness_gate_passed"],
        "blocker_count": blocker_count,
        "organisational_gap_count": len(gap_ids),
        "blocker_traceability": matrix,
        "organisational_gaps": gap_matrix,
        "policy": "Local implementation does not constitute closure of organisational blockers",
    }


def _owner_for_blocker(bid: str, m2: dict[str, Any]) -> str:
    for gap in m2.get("copilot_readiness", {}).get("gaps", []):
        if gap.get("id") == bid:
            return gap.get("accountable_owner", "P-ARC-01")
    return "P-SEC-01"