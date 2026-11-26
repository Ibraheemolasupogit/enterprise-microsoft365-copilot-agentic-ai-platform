"""Workload and agent execution authorisation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from entra.identity.model import IdentityCatalogue, load_identity_catalogue
from entra.paths import CANONICAL_DATASET, DATA_DIR
from entra.rbac.matrix import RbacMatrix


class PrincipalKind(str, Enum):
    USER_DELEGATED = "user_delegated"
    APPLICATION = "application"
    SERVICE_PRINCIPAL = "service_principal"
    MANAGED_IDENTITY = "managed_identity"
    AGENT = "agent"


@dataclass
class ExecutionContext:
    principal_kind: PrincipalKind
    identity_id: str
    agent_id: str | None = None
    on_behalf_of_user: str | None = None
    requested_scopes: list[str] | None = None


@dataclass
class AuthorizationResult:
    decision: str
    reason_codes: list[str]
    synthetic: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"decision": self.decision, "reason_codes": self.reason_codes, "synthetic": self.synthetic}


ALLOWED_AGENT_TOOLS = {
    "graph_read_service_case",
    "graph_read_knowledge_document",
}


class AuthorizationService:
    def __init__(
        self,
        catalogue: IdentityCatalogue | None = None,
        rbac: RbacMatrix | None = None,
    ) -> None:
        self._catalogue = catalogue or load_identity_catalogue()
        self._rbac = rbac or RbacMatrix()
        self._dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))

    def authorize_agent_action(
        self,
        *,
        agent_id: str,
        run_as_identity_id: str,
        action: str,
        resource_id: str,
        on_behalf_of_user: str | None = None,
        tool_name: str | None = None,
    ) -> AuthorizationResult:
        agents = self._dataset.get("agent_governance", {}).get("agent_definitions", [])
        known = {a["agent_id"] for a in agents}
        if agent_id not in known:
            return AuthorizationResult("deny", ["UNKNOWN_AGENT"])
        if on_behalf_of_user:
            user = next(
                (u for u in self._dataset["identity"]["entra_users"] if u["employee_id"] == on_behalf_of_user),
                None,
            )
            if not user or not user.get("account_enabled", True):
                return AuthorizationResult("deny", ["INVALID_USER_CONTEXT"])
        principal = self._catalogue.get(run_as_identity_id)
        if not principal:
            return AuthorizationResult("deny", ["UNKNOWN_EXECUTION_IDENTITY"])
        if tool_name and tool_name not in ALLOWED_AGENT_TOOLS:
            return AuthorizationResult("deny", ["AGENT_TOOL_NOT_ALLOWED"])
        scopes = set(principal.granted_scopes)
        if action == "user.read.all" and "User.Read.All" not in scopes:
            return AuthorizationResult("deny", ["AGENT_EXCESSIVE_SCOPE"])
        if action.startswith("user.read") and principal.kind not in (
            "service_principal",
            "workload",
        ):
            return AuthorizationResult("deny", ["AGENT_MUST_USE_WORKLOAD_IDENTITY"])
        rbac = self._rbac.authorize(role_id="ROLE-EMPLOYEE", action=action, resource_id=resource_id)
        if rbac.decision.value == "deny":
            return AuthorizationResult("deny", ["LEAST_PRIVILEGE"] + rbac.reason_codes)
        return AuthorizationResult("deny", ["AGENT_ACTION_DENIED_DEFAULT"])

    def authorize_service_principal(
        self,
        *,
        identity_id: str,
        action: str,
        requested_scopes: list[str] | None = None,
    ) -> AuthorizationResult:
        principal = self._catalogue.get(identity_id)
        if not principal or principal.kind != "service_principal":
            return AuthorizationResult("deny", ["UNKNOWN_SERVICE_PRINCIPAL"])
        granted = set(principal.granted_scopes)
        requested = set(requested_scopes or [])
        if requested - granted:
            return AuthorizationResult("deny", ["EXCESSIVE_APPLICATION_PERMISSIONS"])
        scope_for_action = {
            "mail.read.all": "Mail.Read.All",
            "user.read.all": "User.Read.All",
        }
        needed = scope_for_action.get(action)
        if needed and needed not in granted:
            return AuthorizationResult("deny", ["SCOPE_NOT_GRANTED"])
        return AuthorizationResult("allow", ["APPLICATION_PERMISSION_ALLOW_SIMULATED"])

    def authorize_privileged_action(
        self,
        *,
        identity_id: str,
        action: str,
        role: str,
        pim_activation_id: str | None,
        now_utc: str,
    ) -> AuthorizationResult:
        from entra.rbac.pim import PimSimulator

        pim = PimSimulator()
        if action == "directory.role.activate":
            result = pim.can_activate(
                identity_id=identity_id,
                role=role,
                activation_id=pim_activation_id,
                now_utc=now_utc,
            )
            if not result.allowed:
                return AuthorizationResult("deny", result.reason_codes)
        return AuthorizationResult("allow", ["PRIVILEGED_ACTION_SIMULATED"])