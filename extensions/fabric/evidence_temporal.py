"""Temporal semantics for analytical evidence — M18/M20 extension."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class EvidenceTemporalContract:
    source_observation_time: datetime | None
    snapshot_time: datetime | None
    evaluation_time: datetime
    freshness_requirement_seconds: int
    provenance: list[str] = field(default_factory=list)
    missing_data: list[str] = field(default_factory=list)
    staleness_state: str = "unknown"
    operational_vs_historical: str = "operational"

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_observation_time": self._iso(self.source_observation_time),
            "snapshot_time": self._iso(self.snapshot_time),
            "evaluation_time": self._iso(self.evaluation_time),
            "freshness_requirement_seconds": self.freshness_requirement_seconds,
            "provenance": self.provenance,
            "missing_data": self.missing_data,
            "staleness_state": self.staleness_state,
            "operational_vs_historical": self.operational_vs_historical,
            "synthetic": True,
        }

    @staticmethod
    def _iso(value: datetime | None) -> str | None:
        if value is None:
            return None
        return value.astimezone(timezone.utc).isoformat()


def classify_freshness(
    *,
    evaluation_time: datetime,
    snapshot_time: datetime | None,
    freshness_requirement_seconds: int,
) -> str:
    if snapshot_time is None:
        return "missing"
    age = (evaluation_time - snapshot_time).total_seconds()
    if age > freshness_requirement_seconds:
        return "stale"
    if age < 0:
        return "clock_skew"
    return "fresh"