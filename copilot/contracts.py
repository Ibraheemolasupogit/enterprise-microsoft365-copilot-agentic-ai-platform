"""M9 contracts — pilot, evaluation and readiness result types."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParticipantAssessment:
    employee_id: str
    category_id: str
    proposed: bool
    eligible: bool
    authorised: bool
    reasons: list[str] = field(default_factory=list)
    checks: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "employee_id": self.employee_id,
            "category_id": self.category_id,
            "proposed": self.proposed,
            "eligible": self.eligible,
            "authorised": self.authorised,
            "reasons": self.reasons,
            "checks": self.checks,
        }


@dataclass
class RolloutDecision:
    decision: str
    live_rollout_permitted: bool
    reason_codes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "live_rollout_permitted": self.live_rollout_permitted,
            "reason_codes": self.reason_codes,
        }