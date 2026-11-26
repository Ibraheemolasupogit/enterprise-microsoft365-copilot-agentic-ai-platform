"""Synthetic A2A transport authentication and delegation identity binding."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from multi_agent.paths import DATA_DIR
from multi_agent.security.delegation_envelope import (
    DelegationAssertion,
    DelegationEnvelopeAuthority,
)
from multi_agent.security.fixture_registry import fixture_key_to_token


@dataclass(frozen=True)
class DelegationIdentity:
    identity_kind: str
    fixture_token: str
    employee_id: str | None
    agent_id: str | None
    coordinating_agent_id: str | None
    concierge_role_id: str | None
    delegation_depth: int
    correlation_id: str | None
    orchestration_id: str | None

    def to_audit_dict(self) -> dict[str, Any]:
        return {
            "identity_kind": self.identity_kind,
            "employee_id": self.employee_id,
            "agent_id": self.agent_id,
            "coordinating_agent_id": self.coordinating_agent_id,
            "concierge_role_id": self.concierge_role_id,
            "delegation_depth": self.delegation_depth,
            "correlation_id": self.correlation_id,
            "orchestration_id": self.orchestration_id,
            "fixture_token_suffix": self.fixture_token[-6:],
        }


@dataclass
class DelegationAuthResult:
    ok: bool
    identity: DelegationIdentity | None
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "reason_codes": self.reason_codes,
            "identity": self.identity.to_audit_dict() if self.identity else None,
        }


class A2ATransportAuthenticator:
    """Validates Bearer fixtures and binds initiating user metadata — never trusts message-only identity."""

    def __init__(self, envelope_authority: DelegationEnvelopeAuthority | None = None) -> None:
        config = json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))
        self._fixtures = {row["fixture_token"]: row for row in config["identities"]}
        self._headers = config["headers"]
        policies = json.loads((DATA_DIR / "delegation_policies.json").read_text(encoding="utf-8"))
        self._max_depth = policies["max_delegation_depth"]
        self._specialist_tokens = set(policies["allowed_specialist_inbound_tokens"])
        self._coordinator_tokens = set(policies["allowed_coordinator_tokens"])
        self._coordinator_id = policies["coordinator_agent_id"]
        self._envelope = envelope_authority or DelegationEnvelopeAuthority()
        self._employee_ids = {
            row["employee_id"]
            for row in config["identities"]
            if row.get("identity_kind") == "initiating_user" and row.get("employee_id")
        }

    def _header(self, headers: dict[str, str], name: str) -> str | None:
        lowered = {k.lower(): v for k, v in headers.items()}
        return lowered.get(name.lower())

    def authenticate_headers(self, headers: dict[str, str]) -> DelegationAuthResult:
        auth = self._header(headers, "Authorization") or ""
        if not auth.startswith("Bearer "):
            return DelegationAuthResult(False, None, ["AUTHENTICATION_REQUIRED"])

        token = auth.removeprefix("Bearer ").strip()
        fixture = self._fixtures.get(token)
        if fixture is None:
            return DelegationAuthResult(False, None, ["UNKNOWN_FIXTURE_TOKEN"])

        initiating = self._header(headers, self._headers["initiating_user"]) or self._header(
            headers, self._headers["delegated_user"]
        )
        coordinating = self._header(headers, self._headers["coordinating_agent"]) or self._header(
            headers, self._headers["agent_id"]
        )
        depth_raw = self._header(headers, self._headers["delegation_depth"]) or "0"
        try:
            depth = int(depth_raw)
        except ValueError:
            return DelegationAuthResult(False, None, ["INVALID_DELEGATION_DEPTH"])

        if depth < 0 or depth > self._max_depth:
            return DelegationAuthResult(False, None, ["DELEGATION_DEPTH_EXCEEDED"])

        if fixture["identity_kind"] == "initiating_user":
            if depth > 0 or coordinating:
                return DelegationAuthResult(False, None, ["DELEGATION_PRIVILEGE_ESCALATION_DENIED"])
            if not fixture.get("employee_id"):
                return DelegationAuthResult(False, None, ["FIXTURE_MISCONFIGURED"])
            if initiating and initiating != fixture["employee_id"]:
                return DelegationAuthResult(False, None, ["INITIATING_USER_SPOOFING_DENIED"])
            employee_id = fixture["employee_id"]
            agent_id = None
        else:
            if token not in self._specialist_tokens and fixture["identity_kind"] == "coordinating_agent":
                pass
            elif token not in self._specialist_tokens:
                return DelegationAuthResult(False, None, ["AGENT_TOKEN_NOT_AUTHORISED"])
            if not initiating:
                return DelegationAuthResult(False, None, ["INITIATING_USER_REQUIRED"])
            if initiating not in self._employee_ids:
                return DelegationAuthResult(False, None, ["INITIATING_USER_SPOOFING_DENIED"])
            employee_id = initiating
            agent_id = fixture.get("agent_id") or coordinating
            if coordinating and agent_id and coordinating != agent_id:
                return DelegationAuthResult(False, None, ["COORDINATING_AGENT_SPOOFING_DENIED"])

        identity = DelegationIdentity(
            identity_kind=fixture["identity_kind"],
            fixture_token=token,
            employee_id=employee_id,
            agent_id=agent_id,
            coordinating_agent_id=coordinating or fixture.get("agent_id"),
            concierge_role_id=fixture.get("concierge_role_id"),
            delegation_depth=depth,
            correlation_id=self._header(headers, self._headers["correlation_id"]),
            orchestration_id=self._header(headers, self._headers["orchestration_id"]),
        )
        return DelegationAuthResult(True, identity, [])

    def validate_message_metadata(
        self, auth: DelegationAuthResult, metadata: dict[str, Any]
    ) -> DelegationAuthResult:
        if not auth.ok or auth.identity is None:
            return auth
        msg_employee = metadata.get("initiating_employee_id")
        msg_agent = metadata.get("coordinating_agent_id")
        if msg_employee and msg_employee != auth.identity.employee_id:
            return DelegationAuthResult(False, None, ["METADATA_EMPLOYEE_MISMATCH"])
        if msg_agent and auth.identity.coordinating_agent_id and msg_agent != auth.identity.coordinating_agent_id:
            return DelegationAuthResult(False, None, ["METADATA_AGENT_MISMATCH"])
        return auth

    def reconcile_headers_with_assertion(
        self, headers: dict[str, str], assertion: DelegationAssertion
    ) -> list[str]:
        """Transport metadata must not contradict a verified delegation assertion."""
        mismatches: list[str] = []
        auth = self._header(headers, "Authorization") or ""
        bearer = auth.removeprefix("Bearer ").strip() if auth.startswith("Bearer ") else ""
        expected_token = fixture_key_to_token(assertion.fixture_key)
        if bearer and expected_token and bearer != expected_token:
            mismatches.append("TRANSPORT_BEARER_ASSERTION_MISMATCH")
        initiating = self._header(headers, self._headers["initiating_user"])
        if initiating and initiating != assertion.initiating_employee_id:
            mismatches.append("TRANSPORT_INITIATING_USER_MISMATCH")
        coordinating = self._header(headers, self._headers["coordinating_agent"])
        if coordinating and coordinating != assertion.coordinating_agent_id:
            mismatches.append("TRANSPORT_COORDINATING_AGENT_MISMATCH")
        depth_raw = self._header(headers, self._headers["delegation_depth"])
        if depth_raw is not None:
            try:
                if int(depth_raw) != assertion.delegation_depth:
                    mismatches.append("TRANSPORT_DEPTH_MISMATCH")
            except ValueError:
                mismatches.append("TRANSPORT_DEPTH_MISMATCH")
        correlation = self._header(headers, self._headers["correlation_id"])
        if correlation and correlation != assertion.correlation_id:
            mismatches.append("TRANSPORT_CORRELATION_MISMATCH")
        return mismatches

    def authenticate_delegation_request(
        self,
        *,
        headers: dict[str, str],
        assertion_wire: dict[str, Any] | None,
        receiving_agent_id: str,
        skill_id: str,
    ) -> DelegationAuthResult:
        """
        Fail-closed boundary: verified signed assertion required; headers supplement only when consistent.
        """
        if not assertion_wire:
            return DelegationAuthResult(False, None, ["DELEGATION_ASSERTION_REQUIRED"])

        ok, reasons = self._envelope.verify(
            assertion_wire,
            receiving_agent_id=receiving_agent_id,
            skill_id=skill_id,
        )
        if not ok:
            return DelegationAuthResult(False, None, reasons)

        assertion = DelegationAssertion.from_wire_dict(assertion_wire)
        mismatches = self.reconcile_headers_with_assertion(headers, assertion)
        if mismatches:
            return DelegationAuthResult(False, None, mismatches)

        resolved = fixture_key_to_token(assertion.fixture_key)
        if not resolved:
            return DelegationAuthResult(False, None, ["UNKNOWN_FIXTURE_KEY"])
        synthetic_headers = {
            "Authorization": f"Bearer {resolved}",
            self._headers["initiating_user"]: assertion.initiating_employee_id,
            self._headers["coordinating_agent"]: assertion.coordinating_agent_id,
            self._headers["correlation_id"]: assertion.correlation_id,
            self._headers["orchestration_id"]: assertion.orchestration_id,
            self._headers["delegation_depth"]: str(assertion.delegation_depth),
        }
        merged = {**synthetic_headers, **{k: v for k, v in headers.items() if v}}
        return self.authenticate_headers(merged)


def endpoint_in_allowlist(url: str, allowed_host: str, allowed_ports: set[int]) -> bool:
    parsed = urlparse(url)
    if parsed.hostname != allowed_host:
        return False
    if parsed.port is None:
        return False
    return parsed.port in allowed_ports