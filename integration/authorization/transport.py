"""Synthetic transport authentication — local fixtures only."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from integration.paths import DATA_DIR


@dataclass(frozen=True)
class TransportIdentity:
    employee_id: str | None
    concierge_role_id: str | None
    dynamics_role_logical_name: str | None
    salesforce_role_logical_name: str | None
    agent_id: str | None
    mcp_client_id: str | None
    service_principal_id: str | None
    identity_kind: str
    fixture_token: str

    def to_audit_dict(self) -> dict[str, Any]:
        return {
            "identity_kind": self.identity_kind,
            "employee_id": self.employee_id,
            "concierge_role_id": self.concierge_role_id,
            "agent_id": self.agent_id,
            "mcp_client_id": self.mcp_client_id,
            "service_principal_id": self.service_principal_id,
            "fixture_token_suffix": self.fixture_token[-6:] if self.fixture_token else None,
        }


@dataclass
class TransportAuthResult:
    ok: bool
    identity: TransportIdentity | None
    reason_codes: list[str]
    correlation_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "reason_codes": self.reason_codes,
            "correlation_id": self.correlation_id,
            "identity": self.identity.to_audit_dict() if self.identity else None,
        }


class TransportAuthenticator:
    """Validates Bearer fixture tokens; never trusts caller-provided employee identifiers alone."""

    def __init__(self) -> None:
        config = json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))
        self._fixtures = {row["fixture_token"]: row for row in config["identities"]}
        self._header_names = config["headers"]

    def authenticate_headers(self, headers: dict[str, str]) -> TransportAuthResult:
        auth = headers.get("Authorization", headers.get("authorization", ""))
        correlation_id = headers.get(self._header_names["correlation_id"]) or headers.get("X-Correlation-Id")
        if not auth.startswith("Bearer "):
            return TransportAuthResult(False, None, ["AUTHENTICATION_REQUIRED"], correlation_id)

        token = auth.removeprefix("Bearer ").strip()
        fixture = self._fixtures.get(token)
        if not fixture:
            return TransportAuthResult(False, None, ["UNKNOWN_FIXTURE_TOKEN"], correlation_id)

        delegated = headers.get(self._header_names["delegated_user"])
        initiating = headers.get(self._header_names["initiating_user"])
        agent_header = headers.get(self._header_names["agent_id"])

        employee_id = fixture.get("employee_id")
        role_id = fixture.get("concierge_role_id")

        if fixture.get("requires_delegated_user_header"):
            if not delegated:
                return TransportAuthResult(False, None, ["DELEGATED_USER_HEADER_REQUIRED"], correlation_id)
            employee_id = delegated
            role_id = role_id or "ROLE-EMPLOYEE"

        if fixture.get("requires_initiating_user_header"):
            if not initiating:
                return TransportAuthResult(False, None, ["INITIATING_USER_HEADER_REQUIRED"], correlation_id)
            employee_id = initiating
            role_id = role_id or "ROLE-EMPLOYEE"

        if agent_header and fixture.get("agent_id") and agent_header != fixture["agent_id"]:
            return TransportAuthResult(False, None, ["AGENT_ID_SPOOFING_BLOCKED"], correlation_id)

        identity = TransportIdentity(
            employee_id=employee_id,
            concierge_role_id=role_id,
            dynamics_role_logical_name=fixture.get("dynamics_role_logical_name"),
            salesforce_role_logical_name=fixture.get("salesforce_role_logical_name"),
            agent_id=fixture.get("agent_id") or agent_header,
            mcp_client_id=fixture.get("mcp_client_id"),
            service_principal_id=fixture.get("service_principal_id"),
            identity_kind=str(fixture.get("identity_kind", "unknown")),
            fixture_token=token,
        )
        return TransportAuthResult(True, identity, ["AUTHENTICATED"], correlation_id)