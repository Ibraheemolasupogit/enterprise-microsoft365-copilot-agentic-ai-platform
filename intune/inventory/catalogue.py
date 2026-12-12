"""Device inventory — M4 read-only plus local overlay and simulation patches."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from intune.contracts import ComplianceState, ManagedDeviceRecord
from intune.paths import CANONICAL_DATASET, DATA_DIR
from intune.simulation.clock import scenario_evaluation_utc_iso
from intune.simulation.state import DeviceSimulationState

STALE_EVIDENCE_DAYS = 14


def _default_overlay(platform: str, managed: bool) -> dict[str, Any]:
    win = platform.lower() == "windows"
    return {
        "ownership": "corporate" if managed else "personal",
        "os_version": "10.0.22631" if win else "17.4",
        "enrolment_state": "enrolled" if managed else "not_enrolled",
        "management_state": "managed" if managed else "unmanaged",
        "encryption_enabled": managed,
        "endpoint_protection_active": managed,
        "security_updates_compliant": managed,
        "password_policy_compliant": True,
        "managed_device_required": managed,
        "device_risk_level": "none",
        "compliance_evidence_at": "2026-11-20T08:00:00Z",
        "azure_ad_device_id": "azure-dev-syn-placeholder",
    }


class DeviceInventoryCatalogue:
    def __init__(
        self,
        dataset: dict[str, Any] | None = None,
        overlay_path: Path | None = None,
        simulation: DeviceSimulationState | None = None,
    ) -> None:
        if dataset is None:
            dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        self._dataset = dataset
        overlay_path = overlay_path or DATA_DIR / "device_overlays.json"
        self._overlays = json.loads(overlay_path.read_text(encoding="utf-8"))
        self._sim = simulation or DeviceSimulationState()

    def list_managed_devices(self) -> list[ManagedDeviceRecord]:
        return [self.get_device(d["device_id"]) for d in self._dataset["digital_workplace"]["devices"]]

    def get_device(self, device_id: str) -> ManagedDeviceRecord:
        base = next(
            (d for d in self._dataset["digital_workplace"]["devices"] if d["device_id"] == device_id),
            None,
        )
        if not base:
            raise KeyError(device_id)
        overlay = dict(_default_overlay(base["platform"], base.get("managed_by_intune", False)))
        overlay.update(self._overlays.get("devices", {}).get(device_id, {}))
        overlay.update(self._sim.get_device_overlay(device_id))

        compliance: ComplianceState = base.get("compliance_state", "unknown")  # type: ignore[assignment]
        if "compliance_state" in overlay:
            compliance = overlay["compliance_state"]  # type: ignore[assignment]

        aid = overlay.get("azure_ad_device_id", f"AZAD-{device_id}")
        if aid == "azure-dev-syn-placeholder":
            aid = f"AZAD-{device_id}"

        return ManagedDeviceRecord(
            device_id=device_id,
            employee_id=base.get("employee_id"),
            ownership=overlay.get("ownership", "corporate"),
            operating_system=base.get("platform", "Windows"),
            os_version=str(overlay.get("os_version", "unknown")),
            enrolment_state=overlay.get("enrolment_state", "enrolled"),
            management_state=overlay.get("management_state", "managed"),
            compliance_state=compliance,
            encryption_enabled=bool(overlay.get("encryption_enabled", False)),
            endpoint_protection_active=bool(overlay.get("endpoint_protection_active", False)),
            security_updates_compliant=bool(overlay.get("security_updates_compliant", False)),
            password_policy_compliant=bool(overlay.get("password_policy_compliant", True)),
            managed_device_required=bool(overlay.get("managed_device_required", False)),
            device_risk_level=str(overlay.get("device_risk_level", "none")),
            compliance_evidence_at=overlay.get("compliance_evidence_at"),
            azure_ad_device_id=aid,
            site_id=base.get("site_id"),
        )

    def list_equipment_assets(self) -> list[dict[str, Any]]:
        return list(self._dataset["digital_workplace"].get("equipment_assets", []))

    def compliance_evidence_stale(self, device_id: str, *, now_utc: str | None = None) -> bool:
        dev = self.get_device(device_id)
        if not dev.compliance_evidence_at:
            return True
        ref = now_utc or scenario_evaluation_utc_iso()
        try:
            evidence = datetime.fromisoformat(dev.compliance_evidence_at.replace("Z", "+00:00"))
            now = datetime.fromisoformat(ref.replace("Z", "+00:00"))
        except ValueError:
            return True
        age = now - evidence
        if age.total_seconds() < 0:
            return True
        return age.days >= STALE_EVIDENCE_DAYS

    def effective_compliance_for_ca(self, employee_id: str, device_id: str | None) -> str:
        """Compliance signal for M6 Conditional Access (fail-closed on stale evidence)."""
        devices = self._dataset["digital_workplace"]["devices"]
        target_id = device_id
        if not target_id:
            for d in devices:
                if d.get("employee_id") == employee_id:
                    target_id = d["device_id"]
                    break
        if not target_id:
            return "unknown"
        if self.compliance_evidence_stale(target_id):
            return "unknown"
        return self.get_device(target_id).compliance_state