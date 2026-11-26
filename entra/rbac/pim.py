"""PIM eligibility vs activation simulation (local only)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from entra.paths import DATA_DIR


@dataclass
class PimActivationResult:
    allowed: bool
    reason_codes: list[str]
    activation_id: str | None = None
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "reason_codes": self.reason_codes,
            "activation_id": self.activation_id,
            "synthetic": self.synthetic,
        }


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class PimSimulator:
    def __init__(self, fixtures_path: Path | None = None) -> None:
        fixtures_path = fixtures_path or DATA_DIR / "identity_fixtures.json"
        raw = json.loads(fixtures_path.read_text(encoding="utf-8"))
        self._assignments = raw.get("pim_assignments", [])
        self._reviews = raw.get("access_reviews", [])

    def can_activate(
        self,
        *,
        identity_id: str,
        role: str,
        approval_granted: bool = True,
        now_utc: str | None = None,
        activation_id: str | None = None,
    ) -> PimActivationResult:
        now = _parse_dt(now_utc) or datetime.now(timezone.utc)
        candidates = [
            a
            for a in self._assignments
            if a.get("identity_id") == identity_id and a.get("role") == role
        ]
        if not candidates:
            return PimActivationResult(False, ["NOT_PIM_ELIGIBLE"], synthetic=True)
        if not approval_granted:
            return PimActivationResult(False, ["APPROVAL_REQUIRED"], synthetic=True)
        if activation_id:
            active = next((c for c in candidates if c.get("activation_id") == activation_id), None)
            if active and active.get("active"):
                expires = _parse_dt(active.get("activation_expires_at"))
                if expires and now > expires:
                    return PimActivationResult(False, ["PIM_ACTIVATION_EXPIRED"], activation_id)
                return PimActivationResult(True, ["PIM_ACTIVE_SESSION"], activation_id)
        eligible = any(c.get("eligible") for c in candidates)
        if not eligible:
            return PimActivationResult(False, ["NOT_PIM_ELIGIBLE"], synthetic=True)
        return PimActivationResult(True, ["PIM_ACTIVATION_ALLOWED_SIMULATED"], synthetic=True)

    def access_reviews(self) -> list[dict[str, Any]]:
        return list(self._reviews)