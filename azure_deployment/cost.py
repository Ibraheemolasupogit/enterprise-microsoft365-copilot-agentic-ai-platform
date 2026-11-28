"""Indicative Azure FinOps scenarios for temporary portfolio deployment."""

from __future__ import annotations

from typing import Any

from azure_deployment.data_loader import load_json
from azure_deployment.paths import DATA_DIR


def build_cost_assessment(*, preflight: dict[str, Any] | None = None) -> dict[str, Any]:
    assumptions = load_json(DATA_DIR / "cost_assumptions.json")
    budget = float(assumptions["budget_target_gbp"])
    contributors = assumptions["contributors"]

    def scenario_total(hours: float) -> dict[str, Any]:
        low = 0.0
        high = 0.0
        lines: list[dict[str, Any]] = []
        for c in contributors:
            lh = float(c["one_hour_estimate_gbp_low"])
            hh = float(c["one_hour_estimate_gbp_high"])
            if hours >= 720 and "thirty_day_estimate_gbp_low" in c:
                lh = float(c["thirty_day_estimate_gbp_low"])
                hh = float(c["thirty_day_estimate_gbp_high"])
            elif hours > 1:
                scale = hours / 1.0
                lh *= scale
                hh *= scale
            low += lh
            high += hh
            lines.append(
                {
                    "contributor_id": c["id"],
                    "estimate_gbp_low": round(lh, 4),
                    "estimate_gbp_high": round(hh, 4),
                    "charge_type": "estimated",
                }
            )
        return {
            "duration_hours": hours,
            "total_estimate_gbp_low": round(low, 2),
            "total_estimate_gbp_high": round(high, 2),
            "within_budget_target_gbp": high <= budget,
            "contributors": lines,
        }

    scenarios = {
        "one_hour": scenario_total(1),
        "four_hours": scenario_total(4),
        "twenty_four_hours_accidental": scenario_total(24),
        "thirty_days_accidental": scenario_total(720),
    }

    subscription_constraints: dict[str, Any] = {
        "live_preflight_available": False,
    }
    if preflight and preflight.get("authentication_verified"):
        cm = preflight.get("cost_management") or {}
        subscription_constraints = {
            "live_preflight_available": True,
            "subscription_name": (preflight.get("account") or {}).get("subscription_name"),
            "subscription_state": (preflight.get("account") or {}).get("subscription_state"),
            "existing_budgets_queried": cm.get("budget_query_performed"),
            "budget_summaries": cm.get("budgets_sanitised_summary"),
            "existing_subscription_expenditure_scope": "subscription_wide_alerts",
            "nova_incremental_deployment_estimate_gbp": budget,
            "budget_alerts_are_hard_caps": False,
            "note": (
                "Existing subscription budgets alert on whole-subscription spend (currency from "
                "currentSpend.unit when returned). They are separate from the incremental NOVA "
                "portfolio deployment estimate and do not authorise M27 spend."
            ),
        }

    official_pricing_refs = [
        {
            "source": "Microsoft Learn — Azure Container Apps billing",
            "url": "https://learn.microsoft.com/en-us/azure/container-apps/billing",
            "retrieved_utc": "2026-11-28",
            "claims": [
                "Consumption plan billed per vCPU-second and GiB-second",
                "Monthly free grants per subscription (vCPU-seconds, GiB-seconds, HTTP requests)",
            ],
        },
        {
            "source": "Azure pricing — Container Apps (UK)",
            "url": "https://azure.microsoft.com/en-gb/pricing/details/container-apps/",
            "retrieved_utc": "2026-11-28",
            "claims": ["Pay-as-you-go per-second after free grant; scale-to-zero supported"],
        },
        {
            "source": "Azure Retail Prices API",
            "url": "https://prices.azure.com/api/retail/prices",
            "retrieved_utc": "2026-11-28",
            "claims": ["Region-specific meters for Azure Container Apps (USD list prices)"],
        },
    ]

    return {
        "milestone": "M25",
        "synthetic": True,
        "currency": "GBP",
        "budget_target_gbp": budget,
        "budget_alert_is_not_hard_cap": True,
        "subscription_constraints": subscription_constraints,
        "official_pricing_references": official_pricing_refs,
        "pricing_classification": {
            "free_allowances": (
                "Container Apps monthly grant (per Microsoft Learn); "
                "Log Analytics first 5 GB/month (account-dependent)"
            ),
            "estimated_charges": "Repository scenario totals — convert USD list prices at billing time",
            "measured_charges": None,
            "unknowns": [
                "Actual subscription discount or CSP pricing",
                "Image storage GB in ACR",
                "Cross-region egress",
                "Exact free-grant consumption on this subscription",
            ],
        },
        "preferred_region": "uksouth",
        "scenarios": scenarios,
        "fits_budget_guidance": {
            "one_hour_likely_within_target": scenarios["one_hour"]["within_budget_target_gbp"],
            "thirty_day_likely_exceeds_target": not scenarios["thirty_days_accidental"]["within_budget_target_gbp"],
            "smaller_footprint_if_needed": assumptions.get("footprint_if_over_budget", {}),
            "deterministic_agents_on_azure_within_target": True,
            "model_backed_inference_authorised_m25": False,
            "model_backed_low_volume_within_target": "indeterminate_until_authorised",
        },
        "budget_creation_authorised_m25": False,
    }