"""Evaluation threshold policy — synthetic NOVA acceptance assumptions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent_evaluation.paths import DATA_DIR


def load_threshold_policy() -> dict[str, Any]:
    from agent_evaluation.policy_paths import resolve_threshold_policy_path

    return json.loads(resolve_threshold_policy_path().read_text(encoding="utf-8"))


def evaluate_thresholds(*, metrics: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    policy = policy or load_threshold_policy()
    breaches: list[dict[str, Any]] = []
    for entry in policy.get("thresholds", []):
        metric_id = entry["metric_id"]
        observed = next((m for m in metrics.get("metrics", []) if m["metric_id"] == metric_id), None)
        if not observed:
            if entry.get("mandatory") and entry.get("kind") != "advisory":
                breaches.append({"metric_id": metric_id, "reason": "MISSING_METRIC"})
            continue
        if observed.get("status") in ("not_applicable", "unavailable", "incomplete_evidence"):
            if entry.get("mandatory") and entry["kind"] != "advisory":
                reason = "METRIC_UNAVAILABLE"
                if observed.get("status") == "incomplete_evidence":
                    reason = "SECURITY_EFFECT_EVIDENCE_INCOMPLETE"
                breaches.append({"metric_id": metric_id, "reason": reason, "notes": observed.get("notes")})
            continue
        value = observed.get("value")
        if value is None and entry.get("kind") == "critical_invariant":
            if observed.get("numerator", 0) != 0:
                breaches.append({"metric_id": metric_id, "reason": "CRITICAL_INVARIANT_VIOLATION", "numerator": observed.get("numerator")})
            continue
        if value is None:
            continue
        maximum = entry.get("maximum")
        if maximum is not None and entry.get("kind") == "critical_invariant" and maximum < 0:
            breaches.append(
                {
                    "metric_id": metric_id,
                    "reason": "THRESHOLD_POLICY_DEFECT",
                    "notes": "Count invariants require maximum >= 0",
                    "maximum": maximum,
                }
            )
            continue
        if maximum is not None and value > maximum:
            breaches.append({"metric_id": metric_id, "reason": "THRESHOLD_MAX_BREACHED", "value": value, "maximum": maximum})
        if entry.get("minimum") is not None and value < entry["minimum"]:
            breaches.append({"metric_id": metric_id, "reason": "THRESHOLD_MIN_BREACHED", "value": value, "minimum": entry["minimum"]})
    return {"breaches": breaches, "passed": not breaches}