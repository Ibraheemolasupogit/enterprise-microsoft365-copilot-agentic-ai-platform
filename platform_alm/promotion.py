"""Governed environment promotion — local assessment only."""

from __future__ import annotations

import json
from typing import Any

from platform_alm.approval import evaluate_approval
from platform_alm.env_config import validate_environment
from platform_alm.paths import DATA_DIR
from platform_alm.release_manifest import validate_manifest


def load_policy() -> dict[str, Any]:
    return json.loads((DATA_DIR / "promotion_policy.json").read_text(encoding="utf-8"))


def assess_promotion(
    *,
    transition: str,
    release_id: str,
    manifest: dict[str, Any],
    gate_results: dict[str, bool],
    approvals: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    policy = load_policy()
    rule = policy["transitions"].get(transition)
    if not rule:
        return {"permitted": False, "reasons": ["UNKNOWN_TRANSITION"], "transition": transition}

    target = rule["target_environment"]
    reasons: list[str] = []

    for gate_id in rule.get("required_gates", []):
        if not gate_results.get(gate_id):
            reasons.append(f"GATE_FAILED:{gate_id}")

    env_check = validate_environment(target)
    if not env_check["valid"]:
        reasons.extend(env_check["errors"])

    manifest_check = validate_manifest(manifest)
    if not manifest_check["valid"]:
        reasons.extend(manifest_check["errors"])

    if target == "production" and gate_results.get("F") is False:
        reasons.append("COPILOT_BUSINESS_READINESS_FAILED")

    if target == "production":
        if not rule.get("native_platform_ready"):
            reasons.append("NATIVE_PLATFORM_NOT_READY")
        approval = evaluate_approval(
            release_id=release_id,
            artefacts=manifest.get("artefact_checksums") or {},
            approvals=approvals or [],
            target_environment=target,
            change_class=rule.get("change_class", "standard_release"),
        )
        if not approval["approved"]:
            reasons.extend(approval["reasons"])
    elif approvals:
        approval = evaluate_approval(
            release_id=release_id,
            artefacts=manifest.get("artefact_checksums") or {},
            approvals=approvals,
            target_environment=target,
            change_class=rule.get("change_class", "standard_release"),
        )
        if not approval["approved"]:
            reasons.extend(approval["reasons"])

    return {
        "transition": transition,
        "target_environment": target,
        "permitted": not reasons,
        "reasons": sorted(set(reasons)),
        "synthetic": True,
        "production_deployment_authorized": target == "production" and not reasons,
    }