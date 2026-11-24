"""M3 architecture traceability validation and report generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .paths import GAP_FILE, OUTPUT_ROOT, REPO_ROOT
from .report import build_report as build_m2_report
from .validate import load_json

M3_DIR = REPO_ROOT / "assessment" / "data" / "m3"
REMEDIATION_FILE = M3_DIR / "remediation_plan.json"
ADOPTION_FILE = M3_DIR / "adoption_waves.json"
COMPONENTS_FILE = M3_DIR / "architecture_components.json"

VALID_MILESTONE = {f"M{i}" for i in range(1, 25)}
VALID_STATUSES = {
    "implemented",
    "tested",
    "simulated",
    "reference architecture",
    "design-only",
    "planned",
    "blocked",
}
PERSONA_PATTERN = "P-"
EXPECTED_COPILOT_BLOCKER_COUNT = 26


class TraceabilityError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def _load_m3_default(path: Path) -> dict[str, Any]:
    return load_json(path)


def _collect_remediation_ids(items: list[dict[str, Any]]) -> set[str]:
    return {item["id"] for item in items if "id" in item}


def _copilot_blocker_ids(m2_report: dict[str, Any]) -> set[str]:
    blockers = m2_report["copilot_readiness"]["blockers"]
    return {b["id"] for b in blockers["gap_blockers"]} | {
        b["id"] for b in blockers["control_blockers"]
    }


def compute_blocker_remediation_paths(
    m2_report: dict[str, Any],
    remediation_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Map each M2 Copilot blocker to one or more remediation item IDs."""
    blocker_ids = sorted(_copilot_blocker_ids(m2_report))
    paths: list[dict[str, Any]] = []

    for bid in blocker_ids:
        remediation_ids: list[str] = []
        for item in remediation_items:
            rid = item["id"]
            explicit = item.get("addresses_m2_blocker_ids") or []
            if bid in explicit:
                remediation_ids.append(rid)
            elif bid.startswith("GAP-") and bid in (item.get("source_ids") or []):
                remediation_ids.append(rid)
            elif bid in (item.get("related_control_ids") or []):
                remediation_ids.append(rid)
        paths.append(
            {
                "blocker_id": bid,
                "remediation_ids": sorted(set(remediation_ids)),
            }
        )
    return paths


def _validate_blocker_remediation_paths(
    m2_report: dict[str, Any],
    remediation_items: list[dict[str, Any]],
    errors: list[str],
) -> list[dict[str, Any]]:
    blockers = _copilot_blocker_ids(m2_report)
    if len(blockers) != EXPECTED_COPILOT_BLOCKER_COUNT:
        errors.append(
            f"expected {EXPECTED_COPILOT_BLOCKER_COUNT} Copilot blockers from M2 engine, found {len(blockers)}"
        )

    paths = compute_blocker_remediation_paths(m2_report, remediation_items)
    for entry in paths:
        if not entry["remediation_ids"]:
            errors.append(f"no remediation path for Copilot blocker {entry['blocker_id']}")

    for item in remediation_items:
        iid = item.get("id", "?")
        for bid in item.get("addresses_m2_blocker_ids") or []:
            if bid not in blockers:
                errors.append(f"{iid}: addresses_m2_blocker_ids includes non-blocker {bid}")

    return paths


def _detect_dependency_cycles(items: list[dict[str, Any]]) -> list[str]:
    graph: dict[str, list[str]] = {}
    for item in items:
        rid = item.get("id")
        if not isinstance(rid, str):
            continue
        deps = item.get("dependencies") or []
        graph[rid] = [d for d in deps if isinstance(d, str)]
    errors: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> None:
        if node in visiting:
            errors.append(f"dependency cycle detected involving {node}")
            return
        if node in visited:
            return
        visiting.add(node)
        for neighbour in graph.get(node, []):
            if neighbour not in graph:
                errors.append(f"{node}: dependency references unknown remediation id {neighbour}")
            else:
                dfs(neighbour)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        dfs(node)
    return errors


def validate_m3_bundle(
    remediation_doc: dict[str, Any] | None = None,
    adoption_doc: dict[str, Any] | None = None,
    components_doc: dict[str, Any] | None = None,
    m2_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate M3 mappings against M2 assessment outputs."""
    errors: list[str] = []

    if remediation_doc is None:
        remediation_doc = _load_m3_default(REMEDIATION_FILE)
    if adoption_doc is None:
        adoption_doc = _load_m3_default(ADOPTION_FILE)
    if components_doc is None:
        components_doc = _load_m3_default(COMPONENTS_FILE)
    if m2_report is None:
        m2_report = build_m2_report()

    gaps_doc = load_json(GAP_FILE)
    gap_ids = {g["id"] for g in gaps_doc["gaps"]}
    control_blockers = m2_report["copilot_readiness"]["blockers"]["control_blockers"]
    blocker_control_ids = {b["id"] for b in control_blockers}
    gap_blockers = m2_report["copilot_readiness"]["blockers"]["gap_blockers"]
    blocker_gap_ids = {b["id"] for b in gap_blockers}

    items = remediation_doc.get("items")
    if not isinstance(items, list) or not items:
        errors.append("remediation_plan: items must be non-empty")

    rem_ids = _collect_remediation_ids(items or [])
    covered_gaps: set[str] = set()
    covered_controls: set[str] = set()

    for item in items or []:
        iid = item.get("id", "?")
        if not item.get("accountable_owner", "").startswith(PERSONA_PATTERN):
            errors.append(f"{iid}: missing or invalid accountable_owner (expected persona id)")
        milestone = item.get("implementation_milestone")
        if milestone not in VALID_MILESTONE:
            errors.append(f"{iid}: invalid implementation_milestone {milestone}")
        acceptance = item.get("acceptance_criteria")
        evidence = item.get("required_evidence")
        if not acceptance or not isinstance(acceptance, list):
            errors.append(f"{iid}: missing acceptance_criteria")
        if not evidence or not isinstance(evidence, list):
            errors.append(f"{iid}: missing required_evidence")
        if item.get("remediated") is True:
            errors.append(f"{iid}: must not mark remediated=true in M3 design-only bundle")
        for sid in item.get("source_ids") or []:
            if sid.startswith("GAP-"):
                covered_gaps.add(sid)
        for cid in item.get("related_control_ids") or []:
            covered_controls.add(cid)
        for dep in item.get("dependencies") or []:
            if dep not in rem_ids:
                errors.append(f"{iid}: dependency {dep} not found in remediation plan")

    for gid in gap_ids:
        if gid not in covered_gaps:
            errors.append(f"unmapped M2 gap: {gid}")
    for gid in blocker_gap_ids:
        if gid not in covered_gaps:
            errors.append(f"unmapped deployment blocker gap: {gid}")

    for cid in blocker_control_ids:
        if cid not in covered_controls:
            errors.append(f"unmapped M2 control blocker: {cid}")

    blocker_paths = _validate_blocker_remediation_paths(m2_report, items or [], errors)

    errors.extend(_detect_dependency_cycles(items or []))

    # Adoption waves
    waves = adoption_doc.get("waves") or []
    wave_ids = {w["id"] for w in waves if "id" in w}
    scenario_map = adoption_doc.get("flagship_scenario_map") or []
    process_ids_from_m2 = {p["id"] for p in load_json(REPO_ROOT / "assessment" / "data" / "processes" / "business_processes.json")["processes"]}

    for wave in waves:
        wid = wave.get("id", "?")
        if wave.get("enables_copilot_features"):
            entry = wave.get("entry_criteria") or []
            has_gate = "m2_copilot_readiness_gate_passed" in entry
            requires_gate_rem = "REM-GATE-COPILOT" in (wave.get("required_remediation_ids") or [])
            if not (has_gate or requires_gate_rem):
                errors.append(f"premature Copilot rollout: {wid} enables copilot without gate criteria")
        for rid in wave.get("required_remediation_ids") or []:
            if rid not in rem_ids:
                errors.append(f"{wid}: unknown required_remediation_id {rid}")
        for mid in wave.get("required_milestones") or []:
            if mid not in VALID_MILESTONE:
                errors.append(f"{wid}: invalid required_milestone {mid}")
        for proc in wave.get("flagship_scenarios") or []:
            if proc not in process_ids_from_m2:
                errors.append(f"{wid}: unknown flagship_scenario {proc}")

    for mapping in scenario_map:
        proc = mapping.get("process_id")
        wave = mapping.get("wave_id")
        if proc not in process_ids_from_m2:
            errors.append(f"flagship map: unknown process {proc}")
        if wave not in wave_ids:
            errors.append(f"flagship map: unknown wave {wave}")

    if len(scenario_map) != 7:
        errors.append(f"expected 7 flagship scenarios, found {len(scenario_map)}")

    components = components_doc.get("components") or []
    for comp in components:
        cid = comp.get("id", "?")
        status = comp.get("implementation_status")
        if status not in VALID_STATUSES:
            errors.append(f"{cid}: missing or invalid implementation_status")
        milestone = comp.get("milestone")
        if milestone and milestone not in VALID_MILESTONE:
            errors.append(f"{cid}: invalid milestone {milestone}")

    if errors:
        raise TraceabilityError(errors)

    return {
        "remediation": remediation_doc,
        "adoption": adoption_doc,
        "components": components_doc,
        "m2_report": m2_report,
        "blocker_remediation_paths": blocker_paths,
    }


def build_traceability_report(bundle: dict[str, Any] | None = None) -> dict[str, Any]:
    if bundle is None:
        bundle = validate_m3_bundle()

    m2 = bundle["m2_report"]
    maturity = m2["maturity"]
    readiness = m2["copilot_readiness"]

    unassessed = maturity.get("unknown_or_unassessed_control_ids", [])

    return {
        "report_id": "NOVA-M3-TRACEABILITY-REPORT",
        "milestone": "M3",
        "synthetic": True,
        "m2_baseline": {
            "overall_maturity_score": maturity.get("overall_maturity_score"),
            "readiness_gate_passed": readiness.get("readiness_gate_passed"),
            "severity_counts": readiness.get("severity_counts"),
            "blocker_count": readiness["blockers"]["blocker_count"],
            "unknown_or_unassessed_control_ids": unassessed,
        },
        "traceability": {
            "remediation_items": len(bundle["remediation"]["items"]),
            "m2_gaps_covered": len({g["id"] for g in load_json(GAP_FILE)["gaps"]}),
            "architecture_components": len(bundle["components"]["components"]),
            "adoption_waves": len(bundle["adoption"]["waves"]),
            "flagship_scenarios": len(bundle["adoption"]["flagship_scenario_map"]),
        },
        "remaining_blockers": {
            "copilot_gate_passed": readiness.get("readiness_gate_passed"),
            "note": "M3 design does not remediate M2 blockers; gate remains failed until implementation milestones produce evidence.",
        },
        "remediation_all_planned": all(
            item.get("remediated") is False for item in bundle["remediation"]["items"]
        ),
        "blocker_remediation_coverage": {
            "expected_blocker_count": EXPECTED_COPILOT_BLOCKER_COUNT,
            "mapped_blocker_count": sum(
                1 for p in bundle.get("blocker_remediation_paths", []) if p.get("remediation_ids")
            ),
            "paths": bundle.get("blocker_remediation_paths", []),
        },
    }


def write_traceability_report(path: Path | None = None) -> Path:
    destination = path or (OUTPUT_ROOT / "m3_traceability_report.json")
    bundle = validate_m3_bundle()
    report = build_traceability_report(bundle)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return destination


def main() -> int:
    import sys

    try:
        path = write_traceability_report()
        report = json.loads(path.read_text(encoding="utf-8"))
    except TraceabilityError as exc:
        print("M3 traceability validation failed:", file=sys.stderr)
        for err in exc.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    baseline = report["m2_baseline"]
    print(f"Wrote {path}")
    print(f"M2 overall maturity (from report): {baseline['overall_maturity_score']}")
    print(f"Copilot gate passed: {baseline['readiness_gate_passed']}")
    print(f"Blockers remaining: {baseline['blocker_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())