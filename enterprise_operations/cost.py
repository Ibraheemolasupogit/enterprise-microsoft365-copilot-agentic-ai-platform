"""Capacity and cost observability — configurable, no fabricated invoices."""

from __future__ import annotations

import json
from typing import Any

from enterprise_operations.paths import DATA_DIR


def load_cost_model() -> dict[str, Any]:
    return json.loads((DATA_DIR / "cost_monitoring_model.json").read_text(encoding="utf-8"))


def calculate_cost_observations(*, github_minutes: float | None = None) -> dict[str, Any]:
    model = load_cost_model()
    results: list[dict[str, Any]] = []
    for item in model.get("cost_drivers", []):
        quantity = item.get("local_observed_quantity")
        if item["driver_id"] == "GITHUB-ACTIONS-MINUTES" and github_minutes is not None:
            quantity = github_minutes
        unit_price = item.get("configurable_unit_price_gbp")
        estimated = None
        if quantity is not None and unit_price is not None:
            estimated = quantity * unit_price
        results.append(
            {
                **item,
                "observed_quantity": quantity,
                "estimated_cost_gbp": estimated,
                "availability": item.get("data_availability", "unavailable"),
            }
        )
    return {
        "milestone": "M22",
        "synthetic": True,
        "currency": "GBP",
        "unit_prices_verified": False,
        "actual_microsoft_invoice": False,
        "cost_drivers": results,
        "formula_note": "estimated_cost_gbp = observed_quantity × configurable_unit_price_gbp when both present",
    }