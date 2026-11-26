"""RBAC authorisation — least privilege, separate admin duties."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from entra.paths import DATA_DIR

PRIVILEGED_ONBOARDING_FORBIDDEN = {"Global Administrator", "Privileged Role Administrator"}


class AuthzDecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"


@dataclass
class AuthzResult:
    decision: AuthzDecision
    reason_codes: list[str]
    role_id: str | None
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision.value,
            "reason_codes": self.reason_codes,
            "role_id": self.role_id,
            "synthetic": self.synthetic,
        }


class RbacMatrix:
    def __init__(self, matrix_path: Path | None = None) -> None:
        matrix_path = matrix_path or DATA_DIR / "role_permission_matrix.json"
        self._raw = json.loads(matrix_path.read_text(encoding="utf-8"))
        self._roles = {r["role_id"]: r for r in self._raw["roles"]}
        self._action_map = self._raw.get("action_resource_map", {})
        self._privileged_roles = set(self._raw.get("privileged_roles", []))

    def role_for_assignment(self, assigned_role: str | None) -> str:
        mapping = {
            "Standard Employee": "ROLE-EMPLOYEE",
            "Helpdesk Operator": "ROLE-HELPDESK",
            "IG Reviewer": "ROLE-IG-REVIEWER",
            "Global Administrator": "ROLE-GLOBAL-ADMIN",
        }
        if assigned_role and assigned_role in mapping:
            return mapping[assigned_role]
        return "ROLE-EMPLOYEE"

    def authorize(
        self,
        *,
        role_id: str,
        action: str,
        resource_id: str | None = None,
        onboarding: bool = False,
    ) -> AuthzResult:
        role = self._roles.get(role_id)
        if not role:
            return AuthzResult(AuthzDecision.DENY, ["UNKNOWN_ROLE"], None)
        if onboarding and role.get("privileged"):
            return AuthzResult(AuthzDecision.DENY, ["PRIVILEGED_ROLE_ONBOARDING_REJECTED"], role_id)
        actions = role.get("actions", [])
        if "*" in actions:
            if role.get("pim_eligible_only"):
                return AuthzResult(
                    AuthzDecision.DENY,
                    ["PRIVILEGED_ROLE_REQUIRES_PIM_ACTIVATION"],
                    role_id,
                )
            return AuthzResult(AuthzDecision.ALLOW, ["PRIVILEGED_ALLOW_SIMULATED"], role_id)
        if action not in actions:
            return AuthzResult(AuthzDecision.DENY, ["LEAST_PRIVILEGE_DENY"], role_id)
        if resource_id and action in self._action_map:
            allowed_resources = self._action_map[action]
            if resource_id not in allowed_resources:
                return AuthzResult(AuthzDecision.DENY, ["RESOURCE_SCOPE_DENY"], role_id)
        return AuthzResult(AuthzDecision.ALLOW, ["RBAC_ALLOW"], role_id)

    def privileged_role_names(self) -> set[str]:
        return set(self._privileged_roles)