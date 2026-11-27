"""Remediation and Intune admin actions — uses M6 RBAC; does not bypass Entra controls."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from entra.rbac.matrix import RbacMatrix

READ_ACTIONS = frozenset({"device.read.compliance"})
REMEDIATION_ACTIONS = frozenset(
    {
        "device.remediate.compliance",
        "device.retire",
        "device.retire.destructive",
        "device.reassign",
        "device.manage.app",
    }
)
HIGH_IMPACT_LIFECYCLE = frozenset({"device.retire", "device.retire.destructive"})
INTUNE_ACTIONS = READ_ACTIONS | REMEDIATION_ACTIONS

# State-changing Intune operations map to finer-grained RBAC than a single lifecycle grant.
RBAC_ACTION_MAP: dict[str, str] = {
    "device.read.compliance": "device.read.all",
    "device.remediate.compliance": "device.remediate.compliance",
    "device.retire": "device.retire.assigned",
    "device.retire.destructive": "device.retire.destructive",
    "device.reassign": "device.reassign.assigned",
    "device.manage.app": "device.deploy.application",
}


@dataclass
class IntuneAuthzResult:
    decision: str
    reason_codes: list[str]
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"decision": self.decision, "reason_codes": self.reason_codes, "synthetic": self.synthetic}


class IntuneAuthorizationService:
    def __init__(self, rbac: RbacMatrix | None = None) -> None:
        self._rbac = rbac or RbacMatrix()

    def authorize_remediation(
        self,
        *,
        role_id: str,
        action: str,
        device_id: str,
        approved_troubleshooting: bool = False,
    ) -> IntuneAuthzResult:
        if action not in INTUNE_ACTIONS:
            return IntuneAuthzResult("deny", ["UNKNOWN_INTUNE_ACTION"])
        rbac_action = RBAC_ACTION_MAP.get(action, action)
        result = self._rbac.authorize(role_id=role_id, action=rbac_action, resource_id=device_id)
        if result.decision.value == "deny":
            return IntuneAuthzResult("deny", ["LEAST_PRIVILEGE"] + result.reason_codes)
        if action in REMEDIATION_ACTIONS and action == "device.remediate.compliance":
            if not approved_troubleshooting:
                return IntuneAuthzResult("deny", ["REMEDIATION_REQUIRES_APPROVED_TROUBLESHOOTING"])
        if action in HIGH_IMPACT_LIFECYCLE and not approved_troubleshooting:
            return IntuneAuthzResult("deny", ["HIGH_IMPACT_LIFECYCLE_REQUIRES_APPROVAL"])
        return IntuneAuthzResult("allow", ["INTUNE_ACTION_AUTHORIZED"])

    def authorize_read_compliance(self, *, role_id: str, device_id: str) -> IntuneAuthzResult:
        return self.authorize_remediation(
            role_id=role_id,
            action="device.read.compliance",
            device_id=device_id,
        )