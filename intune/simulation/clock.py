"""Deterministic scenario evaluation time for synthetic Intune simulations.

Operational telemetry (case closure timestamps, CI evidence) continues to use
``datetime.now(timezone.utc)``. Scenario freshness checks default to a fixed
programme anchor so milestone regressions do not drift with the wall clock.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

# Anchored after Scenario B remediation narrative (M7/M14) and before M18 SCENARIO_NOW.
DEFAULT_SCENARIO_EVALUATION_UTC = "2026-11-27T12:00:00Z"

_ENV_SCENARIO_EVALUATION_UTC = "NOVA_SCENARIO_EVALUATION_UTC"


def scenario_evaluation_datetime() -> datetime:
    raw = os.environ.get(_ENV_SCENARIO_EVALUATION_UTC, DEFAULT_SCENARIO_EVALUATION_UTC)
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return datetime.fromisoformat(DEFAULT_SCENARIO_EVALUATION_UTC.replace("Z", "+00:00")).astimezone(
            timezone.utc
        )


def scenario_evaluation_utc_iso() -> str:
    return scenario_evaluation_datetime().strftime("%Y-%m-%dT%H:%M:%SZ")


def operational_utc_now_iso() -> str:
    """Wall-clock UTC for durable audit rows and deployment evidence."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def remediation_evidence_timestamp() -> str:
    """Synthetic compliance evidence time immediately before scenario evaluation."""
    moment = scenario_evaluation_datetime() - timedelta(hours=2)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")