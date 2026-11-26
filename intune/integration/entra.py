"""Bridge Intune compliance signals into M6 Conditional Access (read-only M4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from entra.conditional_access.engine import CADecision, ConditionalAccessEngine, SignInContext
from intune.inventory.catalogue import DeviceInventoryCatalogue


@dataclass
class IntegratedAccessDecision:
    ca_decision: str
    device_compliance_used: str
    reason_codes: list[str]
    fail_closed: bool
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "ca_decision": self.ca_decision,
            "device_compliance_used": self.device_compliance_used,
            "reason_codes": self.reason_codes,
            "fail_closed": self.fail_closed,
            "synthetic": self.synthetic,
            "disclaimer": ConditionalAccessEngine.__module__,
        }


class EntraIntuneIntegration:
    def __init__(
        self,
        catalogue: DeviceInventoryCatalogue | None = None,
        ca_engine: ConditionalAccessEngine | None = None,
    ) -> None:
        self._catalogue = catalogue or DeviceInventoryCatalogue()
        self._ca = ca_engine or ConditionalAccessEngine()

    def evaluate_access(
        self,
        *,
        identity_id: str,
        employee_id: str,
        device_id: str | None = None,
        mfa_satisfied: bool = True,
        application_sensitivity: str = "high",
    ) -> IntegratedAccessDecision:
        compliance = self._catalogue.effective_compliance_for_ca(employee_id, device_id)
        ctx = SignInContext(
            identity_id=identity_id,
            employee_id=employee_id,
            device_id=device_id,
            device_compliance=compliance,
            mfa_satisfied=mfa_satisfied,
            application="microsoft_365",
            application_sensitivity=application_sensitivity,
            account_enabled=True,
        )
        result = self._ca.evaluate(ctx)
        reasons = list(result.reason_codes)
        if compliance == "unknown" and result.fail_closed:
            reasons.append("INTUNE_COMPLIANCE_UNKNOWN_FAIL_CLOSED")
        return IntegratedAccessDecision(
            ca_decision=result.decision.value,
            device_compliance_used=compliance,
            reason_codes=reasons,
            fail_closed=result.fail_closed,
        )

    def access_after_remediation(
        self,
        *,
        identity_id: str,
        employee_id: str,
        device_id: str,
    ) -> IntegratedAccessDecision:
        """Re-assess after simulated remediation refreshed overlay state."""
        return self.evaluate_access(
            identity_id=identity_id,
            employee_id=employee_id,
            device_id=device_id,
            mfa_satisfied=True,
        )

    @staticmethod
    def is_blocked(decision: IntegratedAccessDecision) -> bool:
        return decision.ca_decision in (CADecision.DENY.value, CADecision.ADDITIONAL_CONTROLS_REQUIRED.value)