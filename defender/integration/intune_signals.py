"""Reuse M7 endpoint compliance and Defender ATP signals."""

from __future__ import annotations

from typing import Any

from intune.compliance.engine import CompliancePolicyEngine


class EndpointSignalBridge:
    def __init__(self) -> None:
        self._compliance = CompliancePolicyEngine()

    def risk_payload(self, device_id: str) -> dict[str, Any]:
        assessment = self._compliance.assess(device_id)
        return {
            "device_id": device_id,
            "compliance_state": assessment.overall_state,
            "reason_codes": assessment.reason_codes,
            "defender_workload": "defender_for_endpoint",
            "synthetic": True,
        }