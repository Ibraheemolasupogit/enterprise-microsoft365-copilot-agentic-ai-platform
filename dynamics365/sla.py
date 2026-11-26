"""SLA evaluation for Customer Service cases — reference rules only."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from dynamics365.paths import DATA_DIR


@dataclass
class SlaEvaluation:
    priority: str
    response_due_at_utc: str
    resolve_due_at_utc: str
    rule_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "priority": self.priority,
            "response_due_at_utc": self.response_due_at_utc,
            "resolve_due_at_utc": self.resolve_due_at_utc,
            "rule_id": self.rule_id,
        }


class SlaEngine:
    def __init__(self, rules_path: Path | None = None) -> None:
        path = rules_path or (DATA_DIR / "sla_rules.json")
        self._config = json.loads(path.read_text(encoding="utf-8"))
        self._rules = {r["rule_id"]: r for r in self._config["sla_rules"]}

    def evaluate(self, *, category: str, queue_id: str, created_at_utc: str | None = None) -> SlaEvaluation:
        now = datetime.now(timezone.utc)
        if created_at_utc:
            now = datetime.fromisoformat(created_at_utc.replace("Z", "+00:00"))
        rule = self._resolve_rule(category, queue_id)
        response_hours = int(rule["first_response_hours"])
        resolve_hours = int(rule["resolve_hours"])
        priority = rule["priority"]
        response_due = now + timedelta(hours=response_hours)
        resolve_due = now + timedelta(hours=resolve_hours)
        return SlaEvaluation(
            priority=priority,
            response_due_at_utc=response_due.isoformat(),
            resolve_due_at_utc=resolve_due.isoformat(),
            rule_id=rule["rule_id"],
        )

    def _resolve_rule(self, category: str, queue_id: str) -> dict[str, Any]:
        for rule in self._config["sla_rules"]:
            if rule.get("category") == category and rule.get("queue_id") == queue_id:
                return rule
        for rule in self._config["sla_rules"]:
            if rule.get("category") == category:
                return rule
        return self._rules[self._config["default_rule_id"]]