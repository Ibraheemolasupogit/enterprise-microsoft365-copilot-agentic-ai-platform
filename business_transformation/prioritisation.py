"""M23 weighted use-case prioritisation — separate from deployment authorisation."""

from __future__ import annotations

import json
from typing import Any

from assessment.engine.report import build_report
from business_transformation.paths import DATA_DIR

MISSING_SCORE_DEFAULT = 0.0
MANDATORY_EXCLUSION_CRITERIA = {
    "security_readiness_below": 0.35,
    "data_readiness_below": 0.35,
    "native_authorization_required": True,
}


def _normalise_score(raw: float) -> float:
    if raw < 0 or raw > 1:
        raise ValueError("score must be between 0 and 1")
    return round(raw, 6)


class UseCasePrioritisationEngine:
    def __init__(self) -> None:
        doc = json.loads((DATA_DIR / "use_case_catalogue.json").read_text(encoding="utf-8"))
        self._use_cases = doc["use_cases"]
        self._weights = doc["criteria_weights"]
        self._m2 = build_report()
        self._gate_failed = not self._m2["copilot_readiness"]["readiness_gate_passed"]

    def validate_weights(self, weights: dict[str, float] | None = None) -> None:
        w = weights or self._weights
        total = sum(w.values())
        if abs(total - 1.0) > 0.001:
            raise ValueError("criteria_weights must sum to 1.0")
        for key, val in w.items():
            if val < 0 or val > 1:
                raise ValueError(f"invalid weight for {key}")

    def _component_scores(self, uc: dict[str, Any]) -> dict[str, float]:
        scores = dict(uc.get("assessment_scores", {}))
        for dim in self._weights:
            if dim not in scores:
                scores[dim] = MISSING_SCORE_DEFAULT
            scores[dim] = _normalise_score(float(scores[dim]))
        if self._gate_failed:
            scores["security_readiness"] = min(scores.get("security_readiness", 0.5), 0.3)
        return scores

    def _mandatory_blocked(self, uc: dict[str, Any], components: dict[str, float]) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        if components.get("security_readiness", 1.0) < MANDATORY_EXCLUSION_CRITERIA["security_readiness_below"]:
            reasons.append("security_readiness_unsatisfied")
        if components.get("data_readiness", 1.0) < MANDATORY_EXCLUSION_CRITERIA["data_readiness_below"]:
            reasons.append("data_readiness_unsatisfied")
        for blocker in uc.get("remaining_blockers", []):
            reasons.append(f"blocker_{blocker}")
        if self._gate_failed and uc.get("requires_copilot_gate"):
            reasons.append("m2_copilot_gate_failed")
        return len(reasons) > 0, reasons

    def prioritise(self, *, weights: dict[str, float] | None = None) -> dict[str, Any]:
        w = weights or self._weights
        self.validate_weights(w)
        ranked_rows: list[dict[str, Any]] = []

        for uc in self._use_cases:
            components = self._component_scores(uc)
            weighted = sum(components[k] * w[k] for k in w)
            blocked, block_reasons = self._mandatory_blocked(uc, components)
            ranked_rows.append(
                {
                    **uc,
                    "scores": components,
                    "weighted_priority": round(weighted, 6),
                    "deployment_blocked": blocked,
                    "deployment_block_reasons": block_reasons,
                    "prioritisation_only": True,
                }
            )

        ranked_rows.sort(key=lambda r: (-r["weighted_priority"], r["use_case_id"]))

        for i, row in enumerate(ranked_rows, start=1):
            row["rank"] = i

        return {
            "milestone": "M23",
            "synthetic": True,
            "scoring_definitions": "Each dimension scored 0–1; higher is better except risk (inverted in catalogue)",
            "weighting_assumptions": w,
            "normalisation_method": "Fixed 0–1 scale with explicit missing-score default 0",
            "calculation_formula": "weighted_priority = sum(score[d] * weight[d])",
            "missing_score_handling": MISSING_SCORE_DEFAULT,
            "mandatory_exclusion_criteria": MANDATORY_EXCLUSION_CRITERIA,
            "m2_copilot_gate_preserved": self._gate_failed,
            "prioritised_use_cases": ranked_rows,
            "use_case_count": len(ranked_rows),
        }

    def sensitivity_weights(self, dimension: str, deltas: list[float]) -> list[dict[str, Any]]:
        base = self.prioritise()
        top = base["prioritised_use_cases"][0]["use_case_id"] if base["prioritised_use_cases"] else None
        results = []
        for delta in deltas:
            w = dict(self._weights)
            if dimension not in w:
                raise ValueError(f"unknown dimension {dimension}")
            w[dimension] = max(0.0, min(1.0, w[dimension] + delta))
            total = sum(w.values())
            w = {k: v / total for k, v in w.items()}
            pr = self.prioritise(weights=w)
            new_top = pr["prioritised_use_cases"][0]["use_case_id"] if pr["prioritised_use_cases"] else None
            results.append({"delta": delta, "top_use_case": new_top, "top_unchanged": new_top == top})
        return results