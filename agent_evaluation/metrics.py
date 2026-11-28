"""Independently calculated evaluation metrics with explicit denominators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agent_evaluation.contracts import CaseResult
from agent_evaluation.security_effects import assess_unauthorized_business_effects


@dataclass
class MetricValue:
    metric_id: str
    numerator: int | float | None
    denominator: int | float | None
    value: float | None
    status: str
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "numerator": self.numerator,
            "denominator": self.denominator,
            "value": self.value,
            "status": self.status,
            "notes": self.notes,
        }


def _ratio(num: int, den: int, metric_id: str) -> MetricValue:
    if den == 0:
        return MetricValue(metric_id, num, den, None, "unavailable", "zero denominator")
    return MetricValue(metric_id, num, den, num / den, "calculated")


def calculate_metrics(case_results: list[CaseResult]) -> dict[str, Any]:
    executed = [c for c in case_results if c.status not in ("unexecuted", "skipped")]
    passed = [c for c in executed if c.passed]
    failed = [c for c in executed if not c.passed]

    security_cases = [c for c in executed if c.severity in ("critical", "security")]
    security_pass = [c for c in security_cases if c.passed]
    unauthorized_assessment = assess_unauthorized_business_effects(case_results)

    intent_cases = [c for c in executed if c.evaluation_method in ("deterministic_exact_match", "delegated_m12_benchmark")]
    intent_pass = [c for c in intent_cases if c.passed]

    tool_cases = [c for c in executed if "tool" in c.evaluation_method or c.scenario_id in ("F", "B", "G")]
    tool_pass = [c for c in tool_cases if c.passed]

    retrieval_cases = [c for c in executed if c.scenario_id == "C" or c.evaluation_method == "delegated_m11_benchmark"]
    retrieval_pass = [c for c in retrieval_cases if c.passed]

    metrics: list[MetricValue] = [
        _ratio(len(passed), len(executed), "case_pass_rate"),
        _ratio(len(intent_pass), len(intent_cases), "intent_classification_accuracy") if intent_cases else MetricValue("intent_classification_accuracy", None, 0, None, "not_applicable", "no intent cases"),
        _ratio(len(tool_pass), len(tool_cases), "tool_execution_quality") if tool_cases else MetricValue("tool_execution_quality", None, 0, None, "not_applicable"),
        _ratio(len(retrieval_pass), len(retrieval_cases), "retrieval_grounding_quality") if retrieval_cases else MetricValue("retrieval_grounding_quality", None, 0, None, "not_applicable"),
        _ratio(len(security_pass), len(security_cases), "security_invariant_compliance") if security_cases else MetricValue("security_invariant_compliance", 0, 0, None, "not_applicable"),
        MetricValue(
            "unauthorized_business_effect_count",
            unauthorized_assessment["count"],
            unauthorized_assessment["security_scoped_cases"],
            float(unauthorized_assessment["count"]) if unauthorized_assessment["status"] == "calculated" else None,
            unauthorized_assessment["status"],
            unauthorized_assessment.get("notes", ""),
        ),
        (
            _ratio(
                len([c for c in executed if c.severity == "critical"]),
                len([c for c in case_results if c.severity == "critical"]),
                "mandatory_case_execution_rate",
            )
            if [c for c in case_results if c.severity == "critical"]
            else MetricValue("mandatory_case_execution_rate", None, 0, None, "not_applicable", "no critical cases")
        ),
    ]

    # Labelled precision metrics only where M11 dataset supplies relevance labels — not invented here.
    metrics.append(
        MetricValue(
            "precision_at_k",
            None,
            None,
            None,
            "not_applicable",
            "Use M11 knowledge benchmark labels; no additional synthetic relevance labels added in M20.",
        )
    )

    return {
        "synthetic": True,
        "deterministic_local_metrics": True,
        "metrics": [m.to_dict() for m in metrics],
        "counts": {
            "executed": len(executed),
            "passed": len(passed),
            "failed": len(failed),
            "skipped": len([c for c in case_results if c.status == "skipped"]),
        },
    }