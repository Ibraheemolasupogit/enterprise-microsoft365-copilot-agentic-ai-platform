"""Isolated Entra lifecycle simulation state (does not mutate M4)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from entra.paths import SIMULATION_STATE


class EntraSimulationState:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or SIMULATION_STATE
        self._state: dict[str, Any] = {"lifecycle_events": [], "privilege_activations": []}

    def load(self) -> dict[str, Any]:
        if self.path.exists():
            self._state = json.loads(self.path.read_text(encoding="utf-8"))
        return self._state

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._state, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def record_event(self, record: dict[str, Any]) -> None:
        self.load()
        self._state["lifecycle_events"].append(record)
        self.save()

    def has_event(self, idempotency_key: str) -> bool:
        self.load()
        return any(e.get("idempotency_key") == idempotency_key for e in self._state["lifecycle_events"])