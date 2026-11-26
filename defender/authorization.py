"""SOC authorisation — read, investigate and containment tiers (M6 RBAC)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from entra.rbac.matrix import RbacMatrix

READ_ACTIONS = frozenset(
    {
        "security.alert.read",
        "security.incident.read",
        "auditlog.read",
    }
)
INVESTIGATE_ACTIONS = frozenset(
    {
        "security.incident.investigate",
        "security.evidence.collect",
    }
)
CONTAINMENT_ACTIONS = frozenset(
    {
        "security.incident.contain",
        "security.device.isolate",
        "security.account.disable",
    }
)
SOC_ACTIONS = READ_ACTIONS | INVESTIGATE_ACTIONS | CONTAINMENT_ACTIONS

RBAC_ACTION_MAP: dict[str, str] = {
    "security.alert.read": "security.alert.read",
    "security.incident.read": "security.incident.read",
    "auditlog.read": "auditlog.read",
    "security.incident.investigate": "security.incident.investigate",
    "security.evidence.collect": "security.evidence.collect",
    "security.incident.contain": "security.incident.contain",
    "security.device.isolate": "security.device.isolate",
    "security.account.disable": "security.account.disable",
}


@dataclass
class DefenderAuthzResult:
    decision: str
    reason_codes: list[str]
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"decision": self.decision, "reason_codes": self.reason_codes, "synthetic": self.synthetic}


class DefenderAuthorizationService:
    def __init__(self, rbac: RbacMatrix | None = None) -> None:
        self._rbac = rbac or RbacMatrix()

    def authorize(
        self,
        *,
        role_id: str,
        action: str,
        incident_id: str,
        human_approval: bool = False,
        approval_revalidated: bool = False,
    ) -> DefenderAuthzResult:
        if action not in SOC_ACTIONS:
            return DefenderAuthzResult("deny", ["UNKNOWN_SOC_ACTION"])
        if action in READ_ACTIONS and role_id == "ROLE-ENDPOINT-READER":
            return DefenderAuthzResult("deny", ["READ_VIA_WRONG_WORKLOAD_ROLE"])
        rbac_action = RBAC_ACTION_MAP.get(action, action)
        result = self._rbac.authorize(role_id=role_id, action=rbac_action, resource_id=incident_id)
        if result.decision.value == "deny":
            return DefenderAuthzResult("deny", ["LEAST_PRIVILEGE"] + result.reason_codes)
        if action in CONTAINMENT_ACTIONS:
            if not human_approval:
                return DefenderAuthzResult("deny", ["CONTAINMENT_REQUIRES_HUMAN_APPROVAL"])
            if not approval_revalidated:
                return DefenderAuthzResult("deny", ["CONTAINMENT_REQUIRES_REVALIDATION"])
            return DefenderAuthzResult("allow", ["CONTAINMENT_AUTHORIZED_SIMULATED"])
        if action in INVESTIGATE_ACTIONS:
            return DefenderAuthzResult("allow", ["INVESTIGATION_AUTHORIZED"])
        return DefenderAuthzResult("allow", ["SOC_READ_AUTHORIZED"])