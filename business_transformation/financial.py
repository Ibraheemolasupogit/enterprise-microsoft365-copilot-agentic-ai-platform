"""TCO, benefits, ROI, ROAI, NPV and sensitivity — GBP minor units (pence)."""

from __future__ import annotations

import json
from typing import Any, Callable

from business_transformation.paths import DATA_DIR

MINUTES_PER_HOUR = 1.0 / 60.0


class FinancialModelError(Exception):
    pass


def pence_to_gbp(pence: int) -> float:
    return round(pence / 100.0, 2)


def monthly_to_annual_pence(monthly_pence: int) -> int:
    return monthly_pence * 12


def validate_weights(weights: dict[str, float], *, tolerance: float = 0.001) -> None:
    total = sum(weights.values())
    if abs(total - 1.0) > tolerance:
        raise FinancialModelError("weights must sum to 1.0")


def allocate_shared_cost(
    total_pence: int,
    *,
    allocation_keys: list[str],
    already_allocated: dict[str, int],
) -> dict[str, int]:
    """Split shared cost once across keys — prevents double counting via tracking."""
    if total_pence < 0:
        raise FinancialModelError("negative shared cost")
    if not allocation_keys:
        raise FinancialModelError("empty allocation keys")
    for key in allocation_keys:
        if already_allocated.get(key, 0) > 0:
            raise FinancialModelError(f"double_count_risk_for_{key}")
    per = total_pence // len(allocation_keys)
    remainder = total_pence - per * len(allocation_keys)
    out: dict[str, int] = {}
    for i, key in enumerate(sorted(allocation_keys)):
        share = per + (1 if i < remainder else 0)
        already_allocated[key] = share
        out[key] = share
    return out


def _annual_amount(row: dict[str, Any]) -> int:
    if row.get("billing_period") == "monthly":
        return monthly_to_annual_pence(int(row.get("amount_gbp_pence_monthly", 0)))
    return int(row.get("amount_gbp_pence_annual", 0))


def calculate_tco(assumptions: dict[str, Any], *, horizon_years: int = 3) -> dict[str, Any]:
    one_time_rows = assumptions.get("one_time_costs", [])
    recurring_rows = assumptions.get("recurring_costs", [])
    one_time = sum(int(x.get("amount_gbp_pence", 0)) for x in one_time_rows)
    recurring_annual = sum(_annual_amount(x) for x in recurring_rows)
    contingency_rate = float(assumptions.get("contingency_rate", 0.1))
    contingency = int(round(one_time * contingency_rate))
    cumulative_recurring = recurring_annual * horizon_years
    three_year = one_time + contingency + cumulative_recurring
    incremental = three_year - int(assumptions.get("existing_annual_baseline_pence", 0)) * horizon_years
    population = int(assumptions.get("enterprise_population", 48))
    by_category: dict[str, int] = {}
    for row in one_time_rows:
        cat = row.get("category", "uncategorised")
        by_category[cat] = by_category.get(cat, 0) + int(row.get("amount_gbp_pence", 0))
    for row in recurring_rows:
        cat = row.get("category", "uncategorised")
        by_category[cat] = by_category.get(cat, 0) + _annual_amount(row) * horizon_years

    return {
        "currency": "GBP",
        "minor_unit": "pence",
        "one_time_gbp_pence": one_time,
        "contingency_gbp_pence": contingency,
        "recurring_annual_gbp_pence": recurring_annual,
        "annual_incremental_operating_cost_gbp_pence": recurring_annual,
        "three_year_tco_gbp_pence": three_year,
        "incremental_three_year_tco_gbp_pence": incremental,
        "horizon_years": horizon_years,
        "enterprise_population": population,
        "three_year_tco_per_employee_gbp_pence": three_year // max(population, 1),
        "annualised_tco_per_employee_gbp_pence": (three_year // max(horizon_years, 1)) // max(population, 1),
        "cost_by_category_three_year_gbp_pence": by_category,
        "evidence_class": "estimated",
    }


def _to_hours(value: float, unit: str, *, hours_per_unit: float = 1.0) -> float:
    if unit == "minutes":
        return value * MINUTES_PER_HOUR
    if unit == "calendar_days":
        return value * hours_per_unit
    return value


def _gross_hours_saved(defn: dict[str, Any]) -> float:
    baseline = float(defn["baseline"])
    target = float(defn["target_assumption"])
    unit = defn.get("effort_unit", "hours")
    hours_per_unit = float(defn.get("hours_per_unit", 8.0))
    direction = defn.get("direction", "lower_is_better")
    delta = (baseline - target) if direction == "lower_is_better" else (target - baseline)
    delta = max(0.0, delta)
    delta_hours = _to_hours(delta, unit, hours_per_unit=hours_per_unit)

    grain = defn.get("benefit_grain", "per_fte_frequency")
    if grain == "per_ticket":
        volume = float(defn.get("activity_volume_per_year", 0))
        return delta_hours * volume
    if grain == "per_event":
        volume = float(defn.get("activity_volume_per_year", defn.get("eligible_population", 0)))
        return delta_hours * volume
    eligible = int(defn.get("eligible_population", 0))
    frequency = float(defn.get("activity_frequency_per_year", 0))
    return delta_hours * eligible * frequency


def calculate_benefit_row(defn: dict[str, Any], *, shared_hours_allocated: dict[str, float]) -> dict[str, Any]:
    adoption = float(defn.get("adoption_rate", 0.0))
    realisation = float(defn.get("realisation_factor", 0.0))
    loaded_hourly_pence = int(defn.get("loaded_labour_cost_gbp_pence_per_hour", 0))
    benefit_id = defn["benefit_id"]

    gross_hours = _gross_hours_saved(defn)

    alloc_key = defn.get("hours_allocation_key")
    if alloc_key:
        prior = shared_hours_allocated.get(alloc_key, 0.0)
        pool = float(defn.get("max_allocatable_hours", 1e12))
        if prior + gross_hours > pool:
            raise FinancialModelError(f"double_counting_hours_{alloc_key}")
        shared_hours_allocated[alloc_key] = prior + gross_hours

    realisable_hours = gross_hours * adoption * realisation
    cashability_factor = float(defn.get("cashability_factor", 0.0))
    if defn.get("cashable") and cashability_factor <= 0:
        cashability_factor = 0.0
    potential_cashable_hours = realisable_hours * cashability_factor
    cashable_pence = int(round(potential_cashable_hours * loaded_hourly_pence))
    capacity_hours = realisable_hours - potential_cashable_hours

    return {
        "benefit_id": benefit_id,
        "baseline": float(defn["baseline"]),
        "target_assumption": float(defn["target_assumption"]),
        "effort_unit": defn.get("effort_unit", "hours"),
        "benefit_grain": defn.get("benefit_grain"),
        "gross_productivity_opportunity_hours": round(gross_hours, 4),
        "realisable_capacity_hours": round(realisable_hours, 4),
        "potential_cashable_hours": round(potential_cashable_hours, 4),
        "annual_estimated_cashable_benefit_gbp_pence": cashable_pence,
        "annual_capacity_hours_released": round(max(0.0, capacity_hours), 4),
        "cashability_factor": cashability_factor,
        "cashability_rationale": defn.get("cashability_rationale"),
        "ai_attributed": bool(defn.get("ai_attributed", False)),
        "business_owner": defn.get("business_owner"),
        "measurement_method": defn.get("measurement_method"),
        "evidence_class": "estimated",
        "actual_realised_value_gbp_pence": None,
    }


def calculate_benefits(definitions: list[dict[str, Any]]) -> dict[str, Any]:
    shared: dict[str, float] = {}
    rows = [calculate_benefit_row(d, shared_hours_allocated=shared) for d in definitions]
    cashable = sum(r["annual_estimated_cashable_benefit_gbp_pence"] for r in rows)
    capacity = sum(r["annual_capacity_hours_released"] for r in rows)
    gross_hours = sum(r["gross_productivity_opportunity_hours"] for r in rows)
    realisable = sum(r["realisable_capacity_hours"] for r in rows)
    ai_rows = [r for r in rows if r["ai_attributed"]]
    ai_cashable = sum(r["annual_estimated_cashable_benefit_gbp_pence"] for r in ai_rows)
    ai_capacity_hours = sum(r["realisable_capacity_hours"] for r in ai_rows)
    return {
        "benefits": rows,
        "annual_gross_productivity_opportunity_hours": round(gross_hours, 4),
        "annual_realisable_capacity_hours": round(realisable, 4),
        "annual_estimated_cashable_benefit_gbp_pence": cashable,
        "annual_capacity_hours_released": round(capacity, 4),
        "annual_gross_cashable_benefit_gbp_pence": cashable,
        "ai_attributed_estimated_cashable_benefit_gbp_pence": ai_cashable,
        "ai_attributed_realisable_capacity_hours": round(ai_capacity_hours, 4),
        "double_counting_prevention": "hours_allocation_key and benefit_grain enforced",
        "realised_roi_input_available": False,
    }


def calculate_roi(
    *,
    annual_benefit_gbp_pence: int,
    annual_cost_gbp_pence: int,
) -> dict[str, Any]:
    if annual_cost_gbp_pence == 0:
        return {
            "roi": None,
            "interpretation": "undefined_zero_investment",
            "annual_net_benefit_gbp_pence": annual_benefit_gbp_pence,
            "realised_roi": None,
        }
    net = annual_benefit_gbp_pence - annual_cost_gbp_pence
    roi = net / annual_cost_gbp_pence
    bcr = annual_benefit_gbp_pence / annual_cost_gbp_pence
    return {
        "roi": round(roi, 6),
        "benefit_cost_ratio": round(bcr, 6),
        "annual_net_benefit_gbp_pence": net,
        "interpretation": "ROI = (annual benefit - annual cost) / annual cost",
        "realised_roi": None,
    }


def calculate_three_year_roi(
    *,
    total_benefit_gbp_pence: int,
    three_year_cost_gbp_pence: int,
) -> dict[str, Any]:
    if three_year_cost_gbp_pence == 0:
        return {"roi_three_year_simple": None, "realised_roi": None}
    net = total_benefit_gbp_pence - three_year_cost_gbp_pence
    roi = net / three_year_cost_gbp_pence
    return {
        "roi_three_year_simple": round(roi, 6),
        "three_year_net_benefit_gbp_pence": net,
        "interpretation": "Undiscounted: (cumulative cashable benefits - three_year_tco) / three_year_tco",
        "realised_roi": None,
    }


def calculate_roai(
    *,
    annual_ai_benefit_gbp_pence: int,
    annual_ai_incremental_cost_gbp_pence: int,
    attributable: bool,
) -> dict[str, Any]:
    """Return on AI investment — separate from enterprise transformation ROI."""
    if not attributable or annual_ai_incremental_cost_gbp_pence <= 0:
        return {
            "roai": None,
            "status": "unavailable_insufficient_ai_attribution",
            "methodology": "ROAI = (AI-attributed estimated benefits - AI incremental costs) / AI incremental costs",
            "realised_roai": None,
            "distinction": "Separate from broader enterprise transformation ROI",
        }
    if annual_ai_benefit_gbp_pence <= 0:
        return {
            "roai": None,
            "status": "unavailable_zero_ai_benefit",
            "methodology": "ROAI = (AI-attributed estimated benefits - AI incremental costs) / AI incremental costs",
            "realised_roai": None,
        }
    net = annual_ai_benefit_gbp_pence - annual_ai_incremental_cost_gbp_pence
    roai = net / annual_ai_incremental_cost_gbp_pence
    return {
        "roai": round(roai, 6),
        "status": "estimated",
        "methodology": "ROAI = (AI-attributed estimated benefits - AI incremental costs) / AI incremental costs",
        "annual_ai_net_benefit_gbp_pence": net,
        "annual_ai_incremental_cost_gbp_pence": annual_ai_incremental_cost_gbp_pence,
        "annual_ai_attributed_benefit_gbp_pence": annual_ai_benefit_gbp_pence,
        "realised_roai": None,
        "distinction": "Uses AI-attributed benefit lines and AI cost components only",
    }


def calculate_npv(
    *,
    cash_flows_pence: list[int],
    discount_rate: float,
) -> dict[str, Any]:
    if discount_rate < 0:
        raise FinancialModelError("invalid discount rate")
    if not cash_flows_pence:
        return {"npv_gbp_pence": 0, "status": "empty_cash_flows"}
    npv = 0.0
    for t, cf in enumerate(cash_flows_pence):
        npv += cf / ((1.0 + discount_rate) ** t)
    return {"npv_gbp_pence": int(round(npv)), "discount_rate": discount_rate, "periods": len(cash_flows_pence)}


def calculate_payback(
    *,
    cumulative_costs_pence: list[int],
    cumulative_benefits_pence: list[int],
) -> dict[str, Any]:
    net = [b - c for b, c in zip(cumulative_benefits_pence, cumulative_costs_pence)]
    return calculate_payback_from_net_flows(net)


def calculate_payback_from_net_flows(net_flows_pence: list[int]) -> dict[str, Any]:
    cumulative = 0
    for period, cf in enumerate(net_flows_pence):
        cumulative += cf
        if cumulative >= 0 and period > 0:
            return {"payback_period_years": period, "status": "reached"}
    return {"payback_period_years": None, "status": "not_reached_within_horizon"}


def break_even_adoption_rate(
    *,
    gross_annual_benefit_at_full_adoption_pence: int,
    annual_cost_pence: int,
    realisation_factor: float,
    cashability_factor: float = 1.0,
) -> dict[str, Any]:
    if gross_annual_benefit_at_full_adoption_pence <= 0:
        return {"break_even_adoption_rate": None, "status": "zero_benefit_opportunity"}
    denominator = gross_annual_benefit_at_full_adoption_pence * max(realisation_factor, 1e-9) * max(cashability_factor, 1e-9)
    required = annual_cost_pence / denominator
    if required > 1.0:
        return {"break_even_adoption_rate": None, "status": "infeasible_above_100_percent_adoption"}
    return {"break_even_adoption_rate": round(required, 6), "status": "computable"}


def build_cash_flow_schedule(
    *,
    tco: dict[str, Any],
    benefits: dict[str, Any],
    discount_rate: float,
    horizon_years: int = 3,
) -> list[dict[str, Any]]:
    """Annual schedule with consistent boundaries for NPV, payback and ROI reconciliation."""
    schedule: list[dict[str, Any]] = []
    year0_outflow = tco["one_time_gbp_pence"] + tco["contingency_gbp_pence"]
    annual_recurring = tco["recurring_annual_gbp_pence"]
    annual_cashable = benefits["annual_estimated_cashable_benefit_gbp_pence"]
    annual_capacity_value_note = "Non-cashable capacity — not in net cash flow"

    schedule.append(
        {
            "year": 0,
            "initial_investment_gbp_pence": year0_outflow,
            "recurring_costs_gbp_pence": 0,
            "gross_productivity_cashable_benefit_gbp_pence": 0,
            "realisable_cashable_benefit_gbp_pence": 0,
            "non_cashable_capacity_hours_released": 0.0,
            "net_cash_flow_gbp_pence": -year0_outflow,
            "discount_factor": 1.0,
            "discounted_net_cash_flow_gbp_pence": -year0_outflow,
        }
    )

    inflation = 0.0
    for year in range(1, horizon_years + 1):
        inflation_factor = (1.0 + inflation) ** (year - 1)
        recurring = int(round(annual_recurring * inflation_factor))
        benefit = int(round(annual_cashable * inflation_factor))
        net = benefit - recurring
        discount_factor = 1.0 / ((1.0 + discount_rate) ** year)
        discounted = int(round(net / ((1.0 + discount_rate) ** year)))
        schedule.append(
            {
                "year": year,
                "initial_investment_gbp_pence": 0,
                "recurring_costs_gbp_pence": recurring,
                "gross_productivity_cashable_benefit_gbp_pence": benefit,
                "realisable_cashable_benefit_gbp_pence": benefit,
                "non_cashable_capacity_hours_released": benefits["annual_capacity_hours_released"],
                "non_cashable_note": annual_capacity_value_note,
                "net_cash_flow_gbp_pence": net,
                "discount_factor": round(discount_factor, 6),
                "discounted_net_cash_flow_gbp_pence": discounted,
            }
        )
    return schedule


def npv_reconciliation(*, schedule: list[dict[str, Any]], discount_rate: float) -> dict[str, Any]:
    flows = [row["net_cash_flow_gbp_pence"] for row in schedule]
    npv_from_flows = calculate_npv(cash_flows_pence=flows, discount_rate=discount_rate)
    npv_from_rows = sum(int(row["discounted_net_cash_flow_gbp_pence"]) for row in schedule)
    return {
        "npv_from_net_flows_gbp_pence": npv_from_flows["npv_gbp_pence"],
        "npv_from_discounted_schedule_rows_gbp_pence": npv_from_rows,
        "schedule_rows_match_npv_calculation": npv_from_flows["npv_gbp_pence"] == npv_from_rows,
        "discount_rate": discount_rate,
    }


def _ai_annual_cost(costs: dict[str, Any]) -> int:
    ai_ids = set(costs.get("ai_cost_component_ids", []))
    return sum(_annual_amount(row) for row in costs.get("recurring_costs", []) if row.get("id") in ai_ids)


def _load_cost_option(costs: dict[str, Any], option_key: str) -> dict[str, Any]:
    if option_key == "flagship_reference_architecture":
        return {
            "contingency_rate": costs.get("contingency_rate", 0.1),
            "enterprise_population": costs.get("enterprise_population", 48),
            "existing_annual_baseline_pence": costs.get("existing_annual_baseline_pence", 0),
            "one_time_costs": costs.get("one_time_costs", []),
            "recurring_costs": costs.get("recurring_costs", []),
        }
    bounded = costs.get("investment_options", {}).get(option_key, {})
    return {
        "contingency_rate": costs.get("contingency_rate", 0.1),
        "enterprise_population": costs.get("enterprise_population", 48),
        "existing_annual_baseline_pence": 0,
        "one_time_costs": bounded.get("one_time_costs", []),
        "recurring_costs": bounded.get("recurring_costs", []),
    }


def _scenario_bundle(
    costs: dict[str, Any],
    benefits_doc: dict[str, Any],
    *,
    adoption_rate: float,
    discount_rate: float,
    horizon_years: int = 3,
    cost_option: str = "flagship_reference_architecture",
) -> dict[str, Any]:
    cost_assumptions = _load_cost_option(costs, cost_option)
    tco = calculate_tco(cost_assumptions, horizon_years=horizon_years)
    adjusted = []
    for d in benefits_doc["benefits"]:
        row_def = dict(d)
        row_def["adoption_rate"] = adoption_rate
        adjusted.append(row_def)
    benefits = calculate_benefits(adjusted)
    schedule = build_cash_flow_schedule(
        tco=tco, benefits=benefits, discount_rate=discount_rate, horizon_years=horizon_years
    )
    flows = [row["net_cash_flow_gbp_pence"] for row in schedule]
    npv = calculate_npv(cash_flows_pence=flows, discount_rate=discount_rate)
    payback = calculate_payback_from_net_flows(flows)
    three_year_benefit = benefits["annual_estimated_cashable_benefit_gbp_pence"] * horizon_years
    roi_3y = calculate_three_year_roi(
        total_benefit_gbp_pence=three_year_benefit,
        three_year_cost_gbp_pence=tco["three_year_tco_gbp_pence"],
    )
    roi_annual = calculate_roi(
        annual_benefit_gbp_pence=benefits["annual_estimated_cashable_benefit_gbp_pence"],
        annual_cost_gbp_pence=tco["recurring_annual_gbp_pence"],
    )
    return {
        "adoption_rate": adoption_rate,
        "tco": tco,
        "benefits": benefits,
        "cash_flow_schedule": schedule,
        "npv": npv,
        "payback": payback,
        "roi_three_year_simple": roi_3y,
        "roi_annual_operating": roi_annual,
        "investment_attractive": npv["npv_gbp_pence"] > 0,
    }


def build_financial_bundle() -> dict[str, Any]:
    costs = json.loads((DATA_DIR / "cost_assumptions.json").read_text(encoding="utf-8"))
    benefits_doc = json.loads((DATA_DIR / "benefit_definitions.json").read_text(encoding="utf-8"))
    criteria = json.loads((DATA_DIR / "investment_criteria.json").read_text(encoding="utf-8"))
    discount = float(criteria.get("discount_rate", 0.05))
    horizon = 3

    flagship = _scenario_bundle(
        costs, benefits_doc, adoption_rate=float(benefits_doc.get("default_adoption_rate", 0.45)), discount_rate=discount, horizon_years=horizon
    )
    tco = flagship["tco"]
    benefits = flagship["benefits"]
    schedule = flagship["cash_flow_schedule"]

    flows = [row["net_cash_flow_gbp_pence"] for row in schedule]
    npv = flagship["npv"]
    payback = flagship["payback"]
    roi_three_year = flagship["roi_three_year_simple"]
    roi_annual_amortised = calculate_roi(
        annual_benefit_gbp_pence=benefits["annual_estimated_cashable_benefit_gbp_pence"],
        annual_cost_gbp_pence=tco["recurring_annual_gbp_pence"]
        + (tco["one_time_gbp_pence"] + tco["contingency_gbp_pence"]) // horizon,
    )

    ai_cost = _ai_annual_cost(costs)
    ai_benefit = benefits["ai_attributed_estimated_cashable_benefit_gbp_pence"]
    ai_capacity_only = benefits["ai_attributed_realisable_capacity_hours"] > 0 and ai_benefit == 0
    roai = calculate_roai(
        annual_ai_benefit_gbp_pence=ai_benefit,
        annual_ai_incremental_cost_gbp_pence=ai_cost,
        attributable=not ai_capacity_only and ai_cost > 0,
    )

    full_adoption_defs = [{**d, "adoption_rate": 1.0} for d in benefits_doc["benefits"]]
    full_adoption_benefits = calculate_benefits(full_adoption_defs)
    avg_realisation = sum(float(d.get("realisation_factor", 0.35)) for d in benefits_doc["benefits"]) / max(
        len(benefits_doc["benefits"]), 1
    )
    break_even = break_even_adoption_rate(
        gross_annual_benefit_at_full_adoption_pence=full_adoption_benefits["annual_estimated_cashable_benefit_gbp_pence"],
        annual_cost_pence=tco["recurring_annual_gbp_pence"],
        realisation_factor=avg_realisation,
        cashability_factor=1.0,
    )

    scenarios = {
        label: _scenario_bundle(costs, benefits_doc, adoption_rate=adoption, discount_rate=discount, horizon_years=horizon)
        for label, adoption in (("conservative", 0.25), ("expected", 0.45), ("optimistic", 0.65))
    }

    bounded = _scenario_bundle(
        costs,
        benefits_doc,
        adoption_rate=0.25,
        discount_rate=discount,
        horizon_years=horizon,
        cost_option="bounded_pilot_preparation",
    )

    npv_check = npv_reconciliation(schedule=schedule, discount_rate=discount)

    reconciliation = {
        "roi_annual_amortised_formula": "(annual cashable benefit - recurring - one_time/3) / (recurring + one_time/3)",
        "roi_annual_amortised_value": roi_annual_amortised.get("roi"),
        "roi_three_year_undiscounted_formula": "(3 * annual cashable benefit - three_year_tco) / three_year_tco",
        "roi_three_year_undiscounted_value": roi_three_year.get("roi_three_year_simple"),
        "difference_vs_simple_three_year_explanation": (
            "The headline annual amortised ROI spreads year-0 investment across three years while "
            "the simple three-year ROI uses cumulative undiscounted benefits. NPV applies the 6% discount rate to the schedule."
        ),
        "npv_reconciliation": npv_check,
        "inflation_in_model": False,
        "adoption_ramp_in_base_case": False,
    }

    return {
        "milestone": "M23",
        "synthetic": True,
        "cost_boundary": "flagship_reference_architecture",
        "tco": tco,
        "benefits": benefits,
        "cash_flow_schedule": schedule,
        "cash_flow_schedule_gbp": [
            {**row, "net_cash_flow_gbp": pence_to_gbp(row["net_cash_flow_gbp_pence"])} for row in schedule
        ],
        "roi": {
            "annual_operating": flagship["roi_annual_operating"],
            "annual_amortised_incremental": roi_annual_amortised,
            "three_year_undiscounted": roi_three_year,
            "reconciliation": reconciliation,
        },
        "roai": roai,
        "npv": npv,
        "payback": payback,
        "break_even_adoption": break_even,
        "proportionality": {
            "enterprise_population": tco["enterprise_population"],
            "three_year_tco_per_employee_gbp": pence_to_gbp(tco["three_year_tco_per_employee_gbp_pence"]),
            "annualised_tco_per_employee_gbp": pence_to_gbp(tco["annualised_tco_per_employee_gbp_pence"]),
            "largest_cost_categories_gbp_pence": sorted(
                tco.get("cost_by_category_three_year_gbp_pence", {}).items(),
                key=lambda x: -x[1],
            )[:5],
            "disproportionate_for_48_fte": tco["three_year_tco_per_employee_gbp_pence"] > 2_000_000,
        },
        "investment_options": {
            "flagship_reference_architecture": {
                "commercial_recommendation": False,
                "three_year_tco_gbp_pence": tco["three_year_tco_gbp_pence"],
            },
            "bounded_pilot_preparation": {
                "commercial_recommendation": True,
                "three_year_tco_gbp_pence": bounded["tco"]["three_year_tco_gbp_pence"],
                "npv_gbp_pence": bounded["npv"]["npv_gbp_pence"],
                "investment_attractive": bounded["investment_attractive"],
                "copilot_pilot_seats": costs.get("investment_options", {})
                .get("bounded_pilot_preparation", {})
                .get("copilot_pilot_seats", 12),
            },
        },
        "scenarios": scenarios,
        "investment_attractive": npv["npv_gbp_pence"] > 0,
        "actual_realised_roi": None,
        "actual_realised_roai": None,
    }


def sensitivity_one_way(
    *,
    base_scenario: dict[str, Any],
    parameter: str,
    deltas: list[float],
    recalculate: Callable[[dict[str, Any]], Any],
) -> dict[str, Any]:
    rows = []
    for delta in deltas:
        tweaked = dict(base_scenario)
        tweaked[parameter] = float(base_scenario.get(parameter, 0)) * (1.0 + delta)
        result = recalculate(tweaked)
        rows.append({"parameter": parameter, "delta_relative": delta, "result": result})
    return {"parameter": parameter, "rows": rows}