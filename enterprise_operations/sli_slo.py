"""SLI, SLO and error-budget calculations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from enterprise_operations.paths import DATA_DIR


def load_slo_catalogue() -> list[dict[str, Any]]:
    return json.loads((DATA_DIR / "sli_slo_catalogue.json").read_text(encoding="utf-8"))["services"]


def compute_sli(
    *,
    successful: int,
    total_eligible: int,
    latency_ms_samples: list[float] | None = None,
    latency_threshold_ms: float | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    success_rate: float | None = None
    if total_eligible <= 0:
        errors.append("insufficient_observation_coverage")
        success_rate = None
    else:
        success_rate = successful / total_eligible

    latency_attainment: float | None = None
    if latency_ms_samples and latency_threshold_ms is not None and latency_ms_samples:
        within = sum(1 for v in latency_ms_samples if v <= latency_threshold_ms)
        latency_attainment = within / len(latency_ms_samples)

    return {
        "successful_eligible_operations": successful,
        "total_eligible_operations": total_eligible,
        "success_rate_sli": success_rate,
        "latency_threshold_ms": latency_threshold_ms,
        "latency_attainment_sli": latency_attainment,
        "errors": errors,
    }


def compute_error_budget(
    *,
    slo_target: float,
    observation_window_operations: int,
    successful: int,
    synthetic_history: list[dict[str, int]] | None = None,
) -> dict[str, Any]:
    if observation_window_operations <= 0:
        return {
            "slo_target": slo_target,
            "allowed_failures": None,
            "observed_failures": None,
            "error_budget_consumed": None,
            "error_budget_remaining": None,
            "status": "insufficient_observation_coverage",
        }

    allowed_failures = (1.0 - slo_target) * observation_window_operations
    observed_failures = observation_window_operations - successful
    consumed = observed_failures / allowed_failures if allowed_failures > 0 else None
    remaining = (allowed_failures - observed_failures) if allowed_failures is not None else None

    history_report = None
    if synthetic_history:
        history_report = []
        for window in synthetic_history:
            w_total = window.get("total", 0)
            w_ok = window.get("success", 0)
            if w_total <= 0:
                history_report.append({**window, "status": "zero_denominator"})
                continue
            w_allowed = (1.0 - slo_target) * w_total
            w_fail = w_total - w_ok
            history_report.append(
                {
                    **window,
                    "allowed_failures": w_allowed,
                    "observed_failures": w_fail,
                    "error_budget_consumed": w_fail / w_allowed if w_allowed > 0 else None,
                    "label": "synthetic_operating_history",
                }
            )

    status = "within_budget"
    if consumed is not None and consumed > 1.0:
        status = "budget_exhausted"

    return {
        "slo_target": slo_target,
        "observation_window_operations": observation_window_operations,
        "allowed_failures": allowed_failures,
        "observed_failures": observed_failures,
        "error_budget_consumed": consumed,
        "error_budget_remaining": remaining,
        "status": status,
        "synthetic_history": history_report,
        "illustrative_assumption": True,
        "contractual_commitment": False,
        "calculated_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def build_slo_report(
    *,
    local_success: int,
    local_total: int,
    latency_samples: list[float],
    minimum_operations_for_local_sli: int = 5,
) -> dict[str, Any]:
    catalogue = load_slo_catalogue()
    services: list[dict[str, Any]] = []
    local_sli_eligible = local_total >= minimum_operations_for_local_sli
    effective_total = local_total if local_sli_eligible else 0
    effective_success = local_success if local_sli_eligible else 0
    for svc in catalogue:
        sli = compute_sli(
            successful=effective_success,
            total_eligible=effective_total,
            latency_ms_samples=latency_samples if svc.get("includes_latency_sli") and local_sli_eligible else None,
            latency_threshold_ms=svc.get("latency_threshold_ms"),
        )
        budget = compute_error_budget(
            slo_target=float(svc["proposed_slo"]),
            observation_window_operations=effective_total,
            successful=effective_success,
            synthetic_history=svc.get("synthetic_operating_history"),
        )
        services.append(
            {
                **svc,
                "sli_calculation": sli,
                "error_budget": budget,
                "local_session_sli_eligible": local_sli_eligible,
                "synthetic_weekly_history_separate": True,
            }
        )
    return {
        "milestone": "M22",
        "synthetic": True,
        "measurement_boundary": "local_deterministic_execution_only",
        "observed_operations_in_session": {
            "total": local_total,
            "success": local_success,
            "minimum_required_for_availability_sli": minimum_operations_for_local_sli,
            "availability_sli_from_single_success": False,
        },
        "services": services,
        "zero_denominator_tested": compute_sli(successful=0, total_eligible=0)["errors"] == ["insufficient_observation_coverage"],
    }