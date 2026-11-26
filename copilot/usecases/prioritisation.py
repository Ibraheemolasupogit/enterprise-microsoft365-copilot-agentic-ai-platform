"""Business use-case prioritisation with AB-100-aligned criteria."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from copilot.paths import DATA_DIR

SENSITIVITY_PENALTY = {"low": 0.0, "medium": 0.15, "high": 0.35}


class UseCasePrioritisationEngine:
    def __init__(self, data_dir: Path | None = None) -> None:
        data_dir = data_dir or DATA_DIR
        self._doc = json.loads((data_dir / "use_cases.json").read_text(encoding="utf-8"))
        self._m2 = build_report()
        self._weights = self._doc["criteria_weights"]

    def _score_use_case(self, uc: dict[str, Any]) -> dict[str, Any]:
        gate = self._m2["copilot_readiness"]["readiness_gate_passed"]
        process_bonus = 0.1 if uc["process_id"] in {"PROC-POLICY", "PROC-EXEC"} else 0.05
        business_value = 0.7 + process_bonus
        feasibility = 0.2 if gate else 0.35
        effort = 0.55 if uc["data_sensitivity"] == "high" else 0.7
        governance_risk = 0.3 if uc["data_sensitivity"] == "high" else 0.6
        adoption = 0.25 if not gate else 0.5
        cost = 0.4
        deps = 0.35 if uc["id"] == "UC-KNOWLEDGE-DISCOVERY" else 0.55

        sensitivity = uc["data_sensitivity"]
        penalty = SENSITIVITY_PENALTY.get(sensitivity, 0.2)

        components = {
            "business_value": business_value,
            "feasibility": feasibility,
            "implementation_effort": effort,
            "data_sensitivity": 1.0 - penalty,
            "governance_risk": governance_risk,
            "adoption_readiness": adoption,
            "estimated_cost": cost,
            "dependency_complexity": deps,
        }
        weighted = sum(components[k] * self._weights[k] for k in self._weights)
        return {
            **uc,
            "scores": components,
            "weighted_priority": round(weighted, 4),
            "benefit_type": "estimated",
            "measured_outcome": None,
        }

    def prioritise(self, inputs: dict[str, Any] | None = None) -> dict[str, Any]:
        if inputs is not None:
            self._validate_custom_inputs(inputs)
        ranked = sorted(
            [self._score_use_case(uc) for uc in self._doc["use_cases"]],
            key=lambda x: (-x["weighted_priority"], x["id"]),
        )
        for i, row in enumerate(ranked, start=1):
            row["rank"] = i

        return {
            "synthetic": True,
            "disclaimer": "Scores are planning estimates — not realised ROAI or productivity claims.",
            "ab100_themes": [
                "Horizon-based ROAI",
                "AI maturity assessment (M2 baseline)",
                "TCO elements (licence + adoption)",
                "Prebuilt versus custom selection (ADR-006)",
                "Stakeholder accountability (persona owners)",
                "Business-value measurement deferred to pilot",
            ],
            "criteria_weights": self._weights,
            "prioritised_use_cases": ranked,
            "double_counting_policy": "Benefits tied to single flagship process per wave.",
        }

    def _validate_custom_inputs(self, inputs: dict[str, Any]) -> None:
        weights = inputs.get("criteria_weights")
        if weights is None:
            return
        total = sum(weights.values())
        if abs(total - 1.0) > 0.001:
            raise ValueError("criteria_weights must sum to 1.0")
        for key in weights:
            if key not in self._weights:
                raise ValueError(f"unknown criterion: {key}")
            if weights[key] < 0 or weights[key] > 1:
                raise ValueError(f"invalid weight for {key}")