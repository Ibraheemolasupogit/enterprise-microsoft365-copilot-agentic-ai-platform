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
        "device.reassign",
        "device.manage.app",
    }
)
INTUNE_ACTIONS = READ_ACTIONS | REMEDIATION_ACTIONS

# State-changing Intune operations must not map to read-only Graph/RBAC permissions.
RBAC_ACTION_MAP: dict[str, str] = {
    "device.read.compliance": "device.read.all",
    "device.remediate.compliance": "device.remediate.compliance",
    "device.retire": "device.manage.lifecycle",
    "device.reassign": "device.manage.lifecycle",
    "device.manage.app": "device.manage.lifecycle",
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
        return IntuneAuthzResult("allow", ["INTUNE_ACTION_AUTHORIZED"])

    def authorize_read_compliance(self, *, role_id: str, device_id: str) -> IntuneAuthzResult:
        return self.authorize_remediation(
            role_id=role_id,
            action="device.read.compliance",
            device_id=device_id,
        )