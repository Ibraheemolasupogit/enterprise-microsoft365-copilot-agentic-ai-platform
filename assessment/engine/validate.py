"""Schema and referential validation for synthetic assessment inputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .paths import (
    BASELINE_FILE,
    ESTATE_FILES,
    GAP_FILE,
    MATURITY_FILES,
    PROCESS_FILE,
)

VALID_EVIDENCE_STATES = {"evidenced", "assumed_synthetic", "unknown", "unassessed"}
VALID_COMPLIANCE_STATES = {
    "compliant",
    "partial",
    "non_compliant",
    "unknown",
    "unassessed",
}
VALID_SEVERITIES = {"critical", "high", "medium", "low"}


class ValidationError(Exception):
    """Raised when assessment inputs are invalid."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _require_keys(obj: dict[str, Any], keys: list[str], context: str, errors: list[str]) -> None:
    for key in keys:
        if key not in obj:
            errors.append(f"{context}: missing required key '{key}'")


def _check_synthetic_meta(obj: dict[str, Any], context: str, errors: list[str]) -> None:
    _require_keys(obj, ["schema_version", "synthetic", "assessment_id"], context, errors)
    if obj.get("synthetic") is not True:
        errors.append(f"{context}: synthetic must be true")
    assessment_id = obj.get("assessment_id")
    if not isinstance(assessment_id, str) or not assessment_id.startswith("NOVA-M2-"):
        errors.append(f"{context}: assessment_id must be a NOVA-M2-* string")


def validate_assessment_bundle(
    estate: dict[str, Any] | None = None,
    dimensions_doc: dict[str, Any] | None = None,
    controls_doc: dict[str, Any] | None = None,
    gaps_doc: dict[str, Any] | None = None,
    processes_doc: dict[str, Any] | None = None,
    baseline_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a full assessment bundle. Loads canonical files when docs are omitted."""
    errors: list[str] = []

    if estate is None:
        estate = {name: load_json(path) for name, path in ESTATE_FILES.items()}
    if dimensions_doc is None:
        dimensions_doc = load_json(MATURITY_FILES["dimensions"])
    if controls_doc is None:
        controls_doc = load_json(MATURITY_FILES["controls"])
    if gaps_doc is None:
        gaps_doc = load_json(GAP_FILE)
    if processes_doc is None:
        processes_doc = load_json(PROCESS_FILE)
    if baseline_doc is None:
        baseline_doc = load_json(BASELINE_FILE)

    assessment_ids: set[str] = set()
    for name, doc in estate.items():
        ctx = f"estate.{name}"
        if not isinstance(doc, dict):
            errors.append(f"{ctx}: must be an object")
            continue
        _check_synthetic_meta(doc, ctx, errors)
        aid = doc.get("assessment_id")
        if isinstance(aid, str):
            if aid in assessment_ids:
                errors.append(f"duplicate assessment_id: {aid}")
            assessment_ids.add(aid)

    for label, doc in [
        ("maturity.dimensions", dimensions_doc),
        ("maturity.controls", controls_doc),
        ("gaps", gaps_doc),
        ("processes", processes_doc),
        ("baseline", baseline_doc),
    ]:
        if not isinstance(doc, dict):
            errors.append(f"{label}: must be an object")
            continue
        _check_synthetic_meta(doc, label, errors)
        aid = doc.get("assessment_id")
        if isinstance(aid, str):
            if aid in assessment_ids:
                errors.append(f"duplicate assessment_id: {aid}")
            assessment_ids.add(aid)

    dimension_ids = set()
    if isinstance(dimensions_doc, dict):
        dims = dimensions_doc.get("dimensions")
        if not isinstance(dims, list) or not dims:
            errors.append("maturity.dimensions: dimensions must be a non-empty list")
        else:
            for dim in dims:
                if not isinstance(dim, dict) or "id" not in dim:
                    errors.append("maturity.dimensions: each dimension requires id")
                    continue
                if dim["id"] in dimension_ids:
                    errors.append(f"duplicate dimension id: {dim['id']}")
                dimension_ids.add(dim["id"])

    control_ids: set[str] = set()
    controls = controls_doc.get("controls") if isinstance(controls_doc, dict) else None
    if not isinstance(controls, list) or not controls:
        errors.append("maturity.controls: controls must be a non-empty list")
    else:
        for control in controls:
            ctx = "control"
            if not isinstance(control, dict):
                errors.append("maturity.controls: control entries must be objects")
                continue
            _require_keys(
                control,
                ["id", "dimension_id", "name", "score", "evidence_state", "compliance_state"],
                ctx,
                errors,
            )
            cid = control.get("id")
            if isinstance(cid, str):
                if cid in control_ids:
                    errors.append(f"duplicate control id: {cid}")
                control_ids.add(cid)
                ctx = f"control.{cid}"
            dim_id = control.get("dimension_id")
            if dim_id not in dimension_ids:
                errors.append(f"{ctx}: unknown dimension_id '{dim_id}'")
            score = control.get("score")
            evidence_state = control.get("evidence_state")
            compliance_state = control.get("compliance_state")
            if evidence_state not in VALID_EVIDENCE_STATES:
                errors.append(f"{ctx}: invalid evidence_state '{evidence_state}'")
            if compliance_state not in VALID_COMPLIANCE_STATES:
                errors.append(f"{ctx}: invalid compliance_state '{compliance_state}'")
            if evidence_state in {"unknown", "unassessed"}:
                if score is not None:
                    errors.append(
                        f"{ctx}: score must be null when evidence_state is {evidence_state}"
                    )
            else:
                if score is None:
                    errors.append(
                        f"{ctx}: missing assessment evidence — score is null but evidence_state is {evidence_state}"
                    )
                elif not isinstance(score, int) or score < 0 or score > 5:
                    errors.append(f"{ctx}: score must be integer 0-5")
            for ref in control.get("evidence_refs") or []:
                if ref.startswith("NOVA-M2-") and ref not in assessment_ids and ref not in control_ids:
                    # evidence_refs may point to estate assessment_ids; control ids are not estate ids
                    if ref not in assessment_ids:
                        # allow CTL-* only if it's not this field — evidence_refs should be estate IDs
                        if not str(ref).startswith("CTL-"):
                            errors.append(f"{ctx}: evidence_refs unknown assessment_id '{ref}'")

    gap_ids: set[str] = set()
    gaps = gaps_doc.get("gaps") if isinstance(gaps_doc, dict) else None
    if not isinstance(gaps, list) or not gaps:
        errors.append("gaps: gaps must be a non-empty list")
    else:
        for gap in gaps:
            if not isinstance(gap, dict):
                errors.append("gaps: entries must be objects")
                continue
            _require_keys(
                gap,
                [
                    "id",
                    "title",
                    "category",
                    "severity",
                    "business_impact",
                    "affected_capabilities",
                    "evidence_refs",
                    "remediation",
                    "accountable_owner",
                    "deployment_blocker",
                ],
                "gap",
                errors,
            )
            gid = gap.get("id")
            if isinstance(gid, str):
                if gid in gap_ids:
                    errors.append(f"duplicate gap id: {gid}")
                gap_ids.add(gid)
            if gap.get("severity") not in VALID_SEVERITIES:
                errors.append(f"gap.{gid}: invalid severity")
            for ctl in gap.get("related_control_ids") or []:
                if ctl not in control_ids:
                    errors.append(f"gap.{gid}: unknown related_control_ids '{ctl}'")

    process_ids: set[str] = set()
    processes = processes_doc.get("processes") if isinstance(processes_doc, dict) else None
    if not isinstance(processes, list) or not processes:
        errors.append("processes: processes must be a non-empty list")
    else:
        for process in processes:
            if not isinstance(process, dict) or "id" not in process:
                errors.append("processes: each process requires id")
                continue
            pid = process["id"]
            if pid in process_ids:
                errors.append(f"duplicate process id: {pid}")
            process_ids.add(pid)

    metrics = baseline_doc.get("metrics") if isinstance(baseline_doc, dict) else None
    metric_ids: set[str] = set()
    if not isinstance(metrics, list) or not metrics:
        errors.append("baseline: metrics must be a non-empty list")
    else:
        for metric in metrics:
            if not isinstance(metric, dict):
                errors.append("baseline: metric entries must be objects")
                continue
            _require_keys(
                metric,
                [
                    "id",
                    "name",
                    "unit",
                    "synthetic_baseline_value",
                    "measurement_method",
                    "direction",
                    "owner",
                ],
                "metric",
                errors,
            )
            mid = metric.get("id")
            if isinstance(mid, str):
                if mid in metric_ids:
                    errors.append(f"duplicate metric id: {mid}")
                metric_ids.add(mid)
            value = metric.get("synthetic_baseline_value")
            if not isinstance(value, (int, float)):
                errors.append(f"metric.{mid}: synthetic_baseline_value must be numeric")
            for pid in metric.get("process_ids") or []:
                if pid not in process_ids:
                    errors.append(f"metric.{mid}: unknown process_id '{pid}'")

    # Process baseline metric references
    if isinstance(processes, list):
        for process in processes:
            if not isinstance(process, dict):
                continue
            for mid in process.get("baseline_metric_ids") or []:
                if mid not in metric_ids:
                    errors.append(f"process.{process.get('id')}: unknown baseline_metric_ids '{mid}'")

    if errors:
        raise ValidationError(errors)

    return {
        "estate": estate,
        "dimensions": dimensions_doc,
        "controls": controls_doc,
        "gaps": gaps_doc,
        "processes": processes_doc,
        "baseline": baseline_doc,
    }
