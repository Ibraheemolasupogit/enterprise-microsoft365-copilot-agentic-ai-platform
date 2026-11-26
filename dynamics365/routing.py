"""Queue and engineer routing for Field Service work orders."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dynamics365.paths import DATA_DIR


@dataclass
class RoutingDecision:
    queue_id: str
    engineer_employee_id: str
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "queue_id": self.queue_id,
            "engineer_employee_id": self.engineer_employee_id,
            "reason_codes": self.reason_codes,
        }


class FieldServiceRoutingEngine:
    def __init__(self, engineers_path: Path | None = None) -> None:
        path = engineers_path or (DATA_DIR / "engineers.json")
        self._config = json.loads(path.read_text(encoding="utf-8"))
        self._engineers = self._config["engineers"]

    def route(self, *, queue_id: str, business_unit_id: str, part_category: str | None = None) -> RoutingDecision:
        candidates = [
            e
            for e in self._engineers
            if e.get("active")
            and queue_id in e.get("queue_ids", [])
            and (not part_category or part_category in e.get("skill_categories", []))
        ]
        if not candidates:
            candidates = [e for e in self._engineers if e.get("active") and queue_id in e.get("queue_ids", [])]
        if not candidates:
            return RoutingDecision(queue_id, "", ["NO_ENGINEER_AVAILABLE"])
        chosen = sorted(candidates, key=lambda e: e["employee_id"])[0]
        return RoutingDecision(
            queue_id=queue_id,
            engineer_employee_id=chosen["employee_id"],
            reason_codes=["ENGINEER_MATCHED"],
        )