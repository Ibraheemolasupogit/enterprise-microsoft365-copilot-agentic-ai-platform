"""Illustrative ROAI and TCO — realised returns remain null until pilot exists."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from copilot.paths import DATA_DIR

DEFAULT_ASSUMPTIONS = {
    "pilot_seats": 12,
    "months": 6,
    "copilot_licence_cost_per_seat_month_gbp": None,
    "adoption_champion_hours_per_month": 40,
    "champion_hourly_rate_gbp": None,
    "training_cost_one_off_gbp": None,
    "estimated_hours_saved_per_user_month": None,
    "blended_hourly_rate_gbp": None,
}


class RoaiEstimationEngine:
    def __init__(self, data_dir: Path | None = None) -> None:
        data_dir = data_dir or DATA_DIR
        self._evaluation = json.loads((data_dir / "evaluation_contract.json").read_text(encoding="utf-8"))

    def validate_assumptions(self, assumptions: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        merged = {**DEFAULT_ASSUMPTIONS, **assumptions}
        if merged["pilot_seats"] <= 0:
            errors.append("pilot_seats must be positive")
        if merged["months"] <= 0:
            errors.append("months must be positive")
        for field in (
            "copilot_licence_cost_per_seat_month_gbp",
            "champion_hourly_rate_gbp",
            "training_cost_one_off_gbp",
            "estimated_hours_saved_per_user_month",
            "blended_hourly_rate_gbp",
        ):
            val = merged.get(field)
            if val is not None and val < 0:
                errors.append(f"{field} cannot be negative")
        if merged.get("estimated_hours_saved_per_user_month") is not None and merged.get("blended_hourly_rate_gbp") is None:
            errors.append("blended_hourly_rate_gbp required when hours saved provided")
        return errors

    def estimate(self, assumptions: dict[str, Any] | None = None) -> dict[str, Any]:
        assumptions = assumptions or {}
        errors = self.validate_assumptions(assumptions)
        merged = {**DEFAULT_ASSUMPTIONS, **assumptions}

        licence_unit = merged["copilot_licence_cost_per_seat_month_gbp"]
        champion_rate = merged["champion_hourly_rate_gbp"]
        training = merged["training_cost_one_off_gbp"] or 0
        hours_saved = merged["estimated_hours_saved_per_user_month"]
        blended = merged["blended_hourly_rate_gbp"]

        tco_components: dict[str, Any] = {
            "licence_cost_total_gbp": None,
            "adoption_champion_cost_gbp": None,
            "training_cost_gbp": training if training else None,
            "total_tco_gbp": None,
        }

        if licence_unit is not None:
            lic_total = licence_unit * merged["pilot_seats"] * merged["months"]
            tco_components["licence_cost_total_gbp"] = round(lic_total, 2)
        if champion_rate is not None:
            champ = champion_rate * merged["adoption_champion_hours_per_month"] * merged["months"]
            tco_components["adoption_champion_cost_gbp"] = round(champ, 2)

        parts = [v for v in tco_components.values() if v is not None]
        if parts:
            tco_components["total_tco_gbp"] = round(sum(parts), 2)

        estimated_benefit_gbp: float | None = None
        if hours_saved is not None and blended is not None:
            estimated_benefit_gbp = round(
                hours_saved * blended * merged["pilot_seats"] * merged["months"],
                2,
            )

        estimated_roai: float | None = None
        if estimated_benefit_gbp is not None and tco_components["total_tco_gbp"]:
            if tco_components["total_tco_gbp"] > 0:
                estimated_roai = round(
                    (estimated_benefit_gbp - tco_components["total_tco_gbp"]) / tco_components["total_tco_gbp"],
                    4,
                )

        sensitivity: dict[str, Any] = {}
        if hours_saved is not None and blended is not None and tco_components["total_tco_gbp"]:
            low = hours_saved * 0.5
            high = hours_saved * 1.5
            base_tco = tco_components["total_tco_gbp"]
            sensitivity = {
                "hours_saved_low": low,
                "hours_saved_high": high,
                "estimated_roai_low": round((low * blended * merged["pilot_seats"] * merged["months"] - base_tco) / base_tco, 4)
                if base_tco
                else None,
                "estimated_roai_high": round((high * blended * merged["pilot_seats"] * merged["months"] - base_tco) / base_tco, 4)
                if base_tco
                else None,
            }

        return {
            "synthetic": True,
            "evidence_class": "design-only",
            "disclaimer": "Illustrative only — realised ROAI is null until genuine pilot outcomes exist.",
            "assumption_validation_errors": errors,
            "assumptions": merged,
            "tco": tco_components,
            "estimated_benefit_gbp": estimated_benefit_gbp,
            "estimated_roai": estimated_roai,
            "realised_roai": None,
            "realised_benefit_gbp": None,
            "productivity_savings_claimed": False,
            "sensitivity_analysis": sensitivity,
            "evaluation_contract": {
                "metrics": self._evaluation["metrics"],
                "baseline_tasks": self._evaluation["baseline_tasks"],
            },
        }