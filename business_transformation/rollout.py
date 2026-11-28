"""Phased rollout planning with dependency ordering and cycle detection."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.traceability import _detect_dependency_cycles
from business_transformation.paths import DATA_DIR, REPO_ROOT


def build_rollout_plan() -> dict[str, Any]:
    m3_waves = json.loads((REPO_ROOT / "assessment/data/m3/adoption_waves.json").read_text(encoding="utf-8"))
    m23 = json.loads((DATA_DIR / "rollout_plan.json").read_text(encoding="utf-8"))
    waves = m23.get("waves", m3_waves.get("waves", []))

    graph_items = [{"id": w["id"], "dependencies": w.get("depends_on", w.get("required_wave_ids", []))} for w in waves]
    cycle_errors = _detect_dependency_cycles(graph_items)

    ordered: list[str] = []
    seen: set[str] = set()

    def visit(wid: str) -> None:
        if wid in seen:
            return
        wave = next((w for w in waves if w["id"] == wid), None)
        if not wave:
            return
        for dep in wave.get("depends_on", wave.get("required_wave_ids", [])):
            visit(dep)
        if wid not in seen:
            ordered.append(wid)
            seen.add(wid)

    for w in waves:
        visit(w["id"])

    missing_prereqs: list[str] = []
    for w in waves:
        for dep in w.get("depends_on", w.get("required_wave_ids", [])):
            if dep not in {x["id"] for x in waves}:
                missing_prereqs.append(f"{w['id']} missing prerequisite {dep}")

    return {
        "milestone": "M23",
        "synthetic": True,
        "actual_rollout_authorized": False,
        "copilot_gate_required_for_pilot_waves": True,
        "waves": waves,
        "dependency_order": ordered,
        "circular_dependencies": cycle_errors,
        "missing_prerequisites": missing_prereqs,
        "executable_rollout": len(cycle_errors) == 0 and len(missing_prereqs) == 0,
    }