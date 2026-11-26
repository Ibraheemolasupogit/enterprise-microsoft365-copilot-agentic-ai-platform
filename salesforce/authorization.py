"""Salesforce integration and partner field-level authorization."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from salesforce.paths import DATA_DIR

Operation = Literal["outbound_map", "inbound_apply", "partner_read", "reconcile_redrive"]


@dataclass
class AuthorizationDecision:
    permitted: bool
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"permitted": self.permitted, "reason_codes": self.reason_codes}


class SalesforceAuthorizationEngine:
    def __init__(self, roles_path: Path | None = None) -> None:
        path = roles_path or (DATA_DIR / "security_roles.json")
        self._config = json.loads(path.read_text(encoding="utf-8"))
        self._roles = {r["role_logical_name"]: r for r in self._config["security_roles"]}
        mappings = json.loads((DATA_DIR / "field_mappings.json").read_text(encoding="utf-8"))
        self._outbound_allowlist = set(
            self._roles["sf_integration_service"]["field_allowlist_outbound"]
        )
        self._inbound_allowlist = set(mappings["inbound_partner_allowlist"])
        self._denied_inbound = set(mappings["denied_inbound_fields"])

    def authorize_outbound_field(self, field_name: str) -> AuthorizationDecision:
        if field_name in self._outbound_allowlist:
            return AuthorizationDecision(True, ["FIELD_ALLOWLISTED"])
        return AuthorizationDecision(False, ["OUTBOUND_FIELD_DENIED"])

    def authorize_inbound_payload(
        self,
        *,
        role_logical_name: str,
        partner_account_id: str,
        payload: dict[str, Any],
        idempotent_replay: bool = False,
    ) -> AuthorizationDecision:
        del idempotent_replay  # Idempotent replay must still satisfy partner scope and field rules.

        role = self._roles.get(role_logical_name)
        if not role:
            return AuthorizationDecision(False, ["UNKNOWN_PARTNER_ROLE"])
        if not role.get("object_permissions"):
            return AuthorizationDecision(False, ["PARTNER_ROLE_NO_PERMISSIONS"])
        scope = role.get("partner_account_scope", [])
        if partner_account_id not in scope:
            return AuthorizationDecision(False, ["PARTNER_ACCOUNT_DENIED"])

        for key in payload:
            if key in self._denied_inbound:
                return AuthorizationDecision(False, ["DENIED_INBOUND_FIELD", key])
            if key not in self._inbound_allowlist:
                return AuthorizationDecision(False, ["INBOUND_FIELD_NOT_ALLOWLISTED", key])

        return AuthorizationDecision(True, ["INBOUND_AUTHORIZED"])

    def authorize_integration_identity(
        self,
        *,
        role_logical_name: str,
        operation: Operation,
        initiating_user_employee_id: str | None,
        connector_identity: bool = True,
    ) -> AuthorizationDecision:
        if connector_identity and not initiating_user_employee_id:
            return AuthorizationDecision(False, ["CONNECTOR_REQUIRES_INITIATING_USER"])
        role = self._roles.get(role_logical_name)
        if not role:
            return AuthorizationDecision(False, ["UNKNOWN_INTEGRATION_ROLE"])
        perms = role.get("object_permissions", {})
        if operation == "outbound_map" and "Case" in perms and "create" in perms["Case"]:
            return AuthorizationDecision(True, ["INTEGRATION_AUTHORIZED"])
        if operation == "inbound_apply" and "Case" in perms and "update" in perms.get("Case", []):
            return AuthorizationDecision(True, ["PARTNER_UPDATE_AUTHORIZED"])
        return AuthorizationDecision(False, ["INTEGRATION_OPERATION_DENIED"])

    def authorize_reconciliation(
        self,
        *,
        role_logical_name: str,
        actor_employee_id: str,
        source_reference: str,
    ) -> AuthorizationDecision:
        role = self._roles.get(role_logical_name)
        if not role:
            return AuthorizationDecision(False, ["UNKNOWN_RECONCILIATION_ROLE"])
        if not role.get("reconciliation_permissions", {}).get("redrive_outbound"):
            return AuthorizationDecision(False, ["RECONCILIATION_PERMISSION_DENIED"])
        if not actor_employee_id or actor_employee_id.startswith("SF-"):
            return AuthorizationDecision(False, ["RECONCILIATION_REQUIRES_HUMAN_ACTOR"])
        if not source_reference:
            return AuthorizationDecision(False, ["SOURCE_REFERENCE_REQUIRED"])
        return AuthorizationDecision(True, ["RECONCILIATION_AUTHORIZED"])