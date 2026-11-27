"""Isolated device lifecycle simulation state (does not mutate M4)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from intune.paths import resolve_simulation_state_path

VALID_TRANSITIONS: dict[str, set[str]] = {
    "unenrolled": {"enrolled"},
    "enrolled": {"assigned", "retiring"},
    "assigned": {"configured", "retiring"},
    "configured": {"compliance_evaluated", "remediation_in_progress", "retiring"},
    "compliance_evaluated": {"remediation_in_progress", "reassignment_pending", "retiring"},
    "remediation_in_progress": {"compliance_evaluated", "retiring"},
    "reassignment_pending": {"assigned", "retired"},
    "retiring": {"retired"},
    "retired": set(),
}


class DeviceSimulationState:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or resolve_simulation_state_path()
        self._state: dict[str, Any] = {
            "devices": {},
            "audit_events": [],
            "idempotency_keys": [],
        }

    def load(self) -> dict[str, Any]:
        if self.path.exists():
            raw = self.path.read_text(encoding="utf-8").strip()
            if raw:
                try:
                    self._state = json.loads(raw)
                except json.JSONDecodeError:
                    # Runtime gitignored state — recover from partial writes without manual reset.
                    self._state = {
                        "devices": {},
                        "audit_events": [],
                        "idempotency_keys": [],
                    }
        return self._state

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self._state, indent=2, sort_keys=True) + "\n"
        tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.tmp")
        tmp.write_text(payload, encoding="utf-8")
        tmp.replace(self.path)

    def device_phase(self, device_id: str) -> str | None:
        self.load()
        rec = self._state["devices"].get(device_id)
        return rec.get("lifecycle_phase") if rec else None

    def transition(self, device_id: str, target_phase: str) -> tuple[bool, list[str]]:
        self.load()
        current = self._state["devices"].get(device_id, {}).get("lifecycle_phase", "unenrolled")
        allowed = VALID_TRANSITIONS.get(current, set())
        if target_phase not in allowed and current != target_phase:
            return False, [f"INVALID_TRANSITION:{current}->{target_phase}"]
        self._state["devices"].setdefault(device_id, {})["lifecycle_phase"] = target_phase
        self.save()
        return True, []

    def patch_device(self, device_id: str, patch: dict[str, Any]) -> None:
        self.load()
        self._state["devices"].setdefault(device_id, {}).update(patch)
        self.save()

    def get_device_overlay(self, device_id: str) -> dict[str, Any]:
        self.load()
        return dict(self._state["devices"].get(device_id, {}))

    def record_audit(self, event: dict[str, Any]) -> None:
        self.load()
        self._state["audit_events"].append(event)
        self.save()

    def claim_idempotency(self, key: str) -> bool:
        """Return False if key already used (replay)."""
        self.load()
        if key in self._state["idempotency_keys"]:
            return False
        self._state["idempotency_keys"].append(key)
        self.save()
        return True