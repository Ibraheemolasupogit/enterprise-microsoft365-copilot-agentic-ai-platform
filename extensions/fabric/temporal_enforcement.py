"""Apply temporal evidence contracts to analytical query results."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from extensions.fabric.analytical_engine import AnalyticalQueryResult, SCENARIO_NOW
from extensions.fabric.evidence_temporal import EvidenceTemporalContract, classify_freshness

DEFAULT_FRESHNESS_SECONDS = 86_400


def apply_temporal_contract(
    result: AnalyticalQueryResult,
    *,
    freshness_seconds: int = DEFAULT_FRESHNESS_SECONDS,
    observation_time: datetime | None = None,
    historical: bool = False,
) -> dict[str, Any]:
    obs = observation_time or SCENARIO_NOW
    if historical:
        snapshot = obs
    elif observation_time is not None:
        snapshot = observation_time
    else:
        snapshot = SCENARIO_NOW
    staleness = classify_freshness(
        evaluation_time=SCENARIO_NOW,
        snapshot_time=snapshot,
        freshness_requirement_seconds=freshness_seconds,
    )
    temporal = EvidenceTemporalContract(
        source_observation_time=obs,
        snapshot_time=snapshot,
        evaluation_time=SCENARIO_NOW,
        freshness_requirement_seconds=freshness_seconds,
        provenance=result.provenance,
        missing_data=list(result.missing_data),
        staleness_state=staleness,
        operational_vs_historical="historical" if historical else "operational",
    )
    payload = result.to_dict()
    payload["temporal"] = temporal.to_dict()
    payload["presented_as_current"] = staleness == "fresh" and not historical
    if staleness == "stale" and not historical:
        payload["ok"] = False
        result.reason_codes = list(result.reason_codes or []) + ["STALE_EVIDENCE_NOT_CURRENT"]
        payload["reason_codes"] = result.reason_codes
    if temporal.missing_data and any(m is not None for m in [x for x in result.metrics]):
        pass
    for metric in payload.get("metrics", []):
        if metric.get("value") is None and "missing" in str(metric.get("notes", "")).lower():
            continue
    return payload