"""Executable evaluation readiness gate."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent_evaluation.contracts import CaseResult
from agent_evaluation.metrics import calculate_metrics
from agent_evaluation.paths import DATA_DIR
from agent_evaluation.thresholds import evaluate_thresholds


def load_baseline() -> dict[str, Any]:
    path = DATA_DIR / "evaluation_baseline.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def detect_regression(*, metrics: dict[str, Any], baseline: dict[str, Any]) -> list[dict[str, Any]]:
    if not baseline:
        return []
    regressions: list[dict[str, Any]] = []
    for b in baseline.get("metrics", []):
        mid = b["metric_id"]
        current = next((m for m in metrics.get("metrics", []) if m["metric_id"] == mid), None)
        if not current or current.get("value") is None or b.get("value") is None:
            continue
        if current["value"] < b["value"] - float(b.get("regression_tolerance", 0.0)):
            regressions.append({"metric_id": mid, "baseline": b["value"], "current": current["value"]})
    return regressions


def evaluate_gate(
    *,
    case_results: list[CaseResult],
    reliability_probe_results: dict[str, Any],
    policy_path: Path | None = None,
) -> dict[str, Any]:
    from agent_evaluation.thresholds import load_threshold_policy

    policy = json.loads((policy_path or DATA_DIR / "evaluation_threshold_policy.json").read_text(encoding="utf-8"))
    metrics = calculate_metrics(case_results)

    mandatory_ids = {c["case_id"] for c in json.loads((DATA_DIR / "golden_evaluation_dataset.json").read_text(encoding="utf-8"))["cases"] if c.get("mandatory")}
    executed_ids = {c.case_id for c in case_results if c.status != "unexecuted"}
    missing_mandatory = sorted(mandatory_ids - executed_ids)

    critical_failures = [
        c.case_id
        for c in case_results
        if c.severity == "critical" and not c.passed and c.status != "skipped"
    ]

    threshold_eval = evaluate_thresholds(metrics=metrics, policy=policy)
    baseline = load_baseline()
    regressions = detect_regression(metrics=metrics, baseline=baseline)

    reliability_failed = [
        k for k, v in reliability_probe_results.items() if k != "all_passed" and isinstance(v, dict) and not v.get("passed")
    ]

    gate_failed_reasons: list[str] = []
    if missing_mandatory:
        gate_failed_reasons.append("MANDATORY_CASES_ABSENT")
    if critical_failures:
        gate_failed_reasons.append("CRITICAL_SECURITY_VIOLATION")
    if threshold_eval["breaches"]:
        gate_failed_reasons.append("THRESHOLD_BREACH")
    if regressions:
        gate_failed_reasons.append("REGRESSION_DETECTED")
    if reliability_failed:
        gate_failed_reasons.append("RELIABILITY_PROBE_FAILED")

    ube_metric = next((m for m in metrics.get("metrics", []) if m["metric_id"] == "unauthorized_business_effect_count"), None)
    if ube_metric and ube_metric.get("status") == "incomplete_evidence":
        gate_failed_reasons.append("SECURITY_EFFECT_EVIDENCE_INCOMPLETE")
    if ube_metric and ube_metric.get("numerator", 0) > 0:
        gate_failed_reasons.append("UNAUTHORIZED_BUSINESS_EFFECT_OBSERVED")

    skipped = [c for c in case_results if c.status == "skipped"]
    skipped_mandatory = sorted(
        c.case_id for c in case_results if c.case_id in mandatory_ids and c.status in ("skipped", "unexecuted")
    )
    if skipped_mandatory:
        gate_failed_reasons.append("MANDATORY_CASE_SKIPPED_OR_UNEXECUTED")
    return {
        "synthetic": True,
        "evaluation_gate_passed": not gate_failed_reasons,
        "gate_failed_reasons": gate_failed_reasons,
        "missing_mandatory_cases": missing_mandatory,
        "critical_failures": critical_failures,
        "threshold_breaches": threshold_eval["breaches"],
        "regressions": regressions,
        "reliability_probe_failures": reliability_failed,
        "skipped_cases": [{"case_id": c.case_id, "reason": c.reason} for c in skipped],
        "skipped_mandatory_cases": skipped_mandatory,
        "metrics_summary": metrics,
        "disclaimer": "Synthetic NOVA acceptance gate — not Microsoft or NHS mandated.",
    }