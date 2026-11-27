"""Verifiable local delegation assertions — synthetic HMAC boundary, not production Entra."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from multi_agent.paths import DATA_DIR, RUNTIME_DIR
from multi_agent.security.fixture_registry import fixture_key_to_token, token_to_fixture_key


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _canonical_json(data: dict[str, Any]) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class DelegationAssertion:
    assertion_id: str
    issued_at: str
    expires_at: str
    initiating_employee_id: str
    coordinating_agent_id: str
    receiving_agent_id: str
    skill_id: str
    resource_scope: dict[str, Any]
    correlation_id: str
    orchestration_id: str
    delegation_depth: int
    delegation_chain: tuple[str, ...]
    fixture_key: str
    audience: str
    issuer_agent_id: str
    permitted_operation: str
    signature: str

    def claims_dict(self) -> dict[str, Any]:
        return {
            "assertion_id": self.assertion_id,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "issuer_agent_id": self.issuer_agent_id,
            "initiating_employee_id": self.initiating_employee_id,
            "coordinating_agent_id": self.coordinating_agent_id,
            "receiving_agent_id": self.receiving_agent_id,
            "skill_id": self.skill_id,
            "permitted_operation": self.permitted_operation,
            "resource_scope": self.resource_scope,
            "audience": self.audience,
            "correlation_id": self.correlation_id,
            "orchestration_id": self.orchestration_id,
            "delegation_depth": self.delegation_depth,
            "delegation_chain": list(self.delegation_chain),
            "fixture_key": self.fixture_key,
        }

    def to_wire_dict(self) -> dict[str, Any]:
        out = self.claims_dict()
        out["signature"] = self.signature
        return out

    @staticmethod
    def from_wire_dict(data: dict[str, Any]) -> "DelegationAssertion":
        chain = data.get("delegation_chain") or []
        return DelegationAssertion(
            assertion_id=str(data["assertion_id"]),
            issued_at=str(data["issued_at"]),
            expires_at=str(data["expires_at"]),
            initiating_employee_id=str(data["initiating_employee_id"]),
            coordinating_agent_id=str(data["coordinating_agent_id"]),
            receiving_agent_id=str(data["receiving_agent_id"]),
            skill_id=str(data["skill_id"]),
            resource_scope=dict(data.get("resource_scope") or {}),
            correlation_id=str(data["correlation_id"]),
            orchestration_id=str(data["orchestration_id"]),
            delegation_depth=int(data["delegation_depth"]),
            delegation_chain=tuple(str(x) for x in chain),
            fixture_key=str(data.get("fixture_key") or token_to_fixture_key(str(data.get("fixture_token", ""))) or ""),
            audience=str(data.get("audience") or data.get("receiving_agent_id", "")),
            issuer_agent_id=str(data.get("issuer_agent_id") or data.get("coordinating_agent_id", "")),
            permitted_operation=str(data.get("permitted_operation") or f"skill:{data.get('skill_id', '')}"),
            signature=str(data.get("signature", "")),
        )


class DelegationReplayStore:
    """Consumes assertion identifiers once — local SQLite, not tracked in Git."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (RUNTIME_DIR / "delegation_replay.db")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS consumed_assertions(
                    assertion_id TEXT PRIMARY KEY,
                    consumed_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def consume(self, assertion_id: str) -> bool:
        """Returns True when assertion_id is newly consumed."""
        now = _utc_now().isoformat()
        with sqlite3.connect(self.path) as conn:
            try:
                conn.execute(
                    "INSERT INTO consumed_assertions(assertion_id, consumed_at) VALUES (?, ?)",
                    (assertion_id, now),
                )
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False


class DelegationEnvelopeAuthority:
    """
    Issues and verifies signed delegation assertions.

    Signing material is supplied at runtime via ``NOVA_A2A_DELEGATION_SIGNING_KEY``
    (synthetic local credential — not Entra, never embedded in committed messages).
    """

    def __init__(self, replay_store: DelegationReplayStore | None = None) -> None:
        policies = json.loads((DATA_DIR / "delegation_policies.json").read_text(encoding="utf-8"))
        self._ttl_seconds = int(policies.get("delegation_assertion_ttl_seconds", 300))
        self._replay = replay_store or DelegationReplayStore()

    @staticmethod
    def signing_key_available() -> bool:
        return bool(os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY", "").strip())

    @staticmethod
    def _signing_key() -> bytes:
        raw = os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY", "").strip()
        if not raw:
            return b""
        return raw.encode("utf-8")

    def _sign(self, claims: dict[str, Any]) -> str:
        key = self._signing_key()
        if not key:
            raise RuntimeError("DELEGATION_SIGNING_KEY_REQUIRED")
        digest = hmac.new(key, _canonical_json(claims).encode("utf-8"), hashlib.sha256).hexdigest()
        return digest

    def issue(
        self,
        *,
        initiating_employee_id: str,
        coordinating_agent_id: str,
        receiving_agent_id: str,
        skill_id: str,
        resource_scope: dict[str, Any],
        correlation_id: str,
        orchestration_id: str,
        delegation_depth: int,
        delegation_chain: list[str],
        fixture_token: str,
    ) -> DelegationAssertion:
        key = token_to_fixture_key(fixture_token)
        if not key:
            raise RuntimeError("UNKNOWN_FIXTURE_TOKEN")
        now = _utc_now()
        expires = now + timedelta(seconds=self._ttl_seconds)
        permitted_operation = f"skill:{skill_id}"
        audience = receiving_agent_id
        claims = {
            "assertion_id": f"DA-{uuid.uuid4().hex}",
            "issued_at": now.isoformat(),
            "expires_at": expires.isoformat(),
            "issuer_agent_id": coordinating_agent_id,
            "initiating_employee_id": initiating_employee_id,
            "coordinating_agent_id": coordinating_agent_id,
            "receiving_agent_id": receiving_agent_id,
            "skill_id": skill_id,
            "permitted_operation": permitted_operation,
            "resource_scope": resource_scope,
            "audience": audience,
            "correlation_id": correlation_id,
            "orchestration_id": orchestration_id,
            "delegation_depth": delegation_depth,
            "delegation_chain": list(delegation_chain),
            "fixture_key": key,
        }
        signature = self._sign(claims)
        return DelegationAssertion(
            assertion_id=claims["assertion_id"],
            issued_at=claims["issued_at"],
            expires_at=claims["expires_at"],
            initiating_employee_id=claims["initiating_employee_id"],
            coordinating_agent_id=claims["coordinating_agent_id"],
            receiving_agent_id=claims["receiving_agent_id"],
            skill_id=claims["skill_id"],
            resource_scope=claims["resource_scope"],
            correlation_id=claims["correlation_id"],
            orchestration_id=claims["orchestration_id"],
            delegation_depth=claims["delegation_depth"],
            delegation_chain=tuple(claims["delegation_chain"]),
            fixture_key=claims["fixture_key"],
            audience=claims["audience"],
            issuer_agent_id=claims["issuer_agent_id"],
            permitted_operation=claims["permitted_operation"],
            signature=signature,
        )

    @staticmethod
    def resolve_fixture_token(assertion: DelegationAssertion) -> str | None:
        return fixture_key_to_token(assertion.fixture_key)

    def verify(
        self,
        assertion: DelegationAssertion | dict[str, Any],
        *,
        receiving_agent_id: str,
        skill_id: str,
    ) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        if isinstance(assertion, dict):
            try:
                assertion = DelegationAssertion.from_wire_dict(assertion)
            except (KeyError, TypeError, ValueError):
                return False, ["DELEGATION_ASSERTION_MALFORMED"]

        if not self._signing_key():
            return False, ["DELEGATION_SIGNING_KEY_REQUIRED"]

        expected_sig = self._sign(assertion.claims_dict())
        if not hmac.compare_digest(expected_sig, assertion.signature):
            reasons.append("DELEGATION_ASSERTION_SIGNATURE_INVALID")

        try:
            expires = datetime.fromisoformat(assertion.expires_at.replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
        except ValueError:
            reasons.append("DELEGATION_ASSERTION_EXPIRY_INVALID")
            expires = _utc_now()

        if _utc_now() > expires:
            reasons.append("DELEGATION_ASSERTION_EXPIRED")

        if assertion.receiving_agent_id != receiving_agent_id:
            reasons.append("DELEGATION_TARGET_AGENT_MISMATCH")
        if assertion.skill_id != skill_id:
            reasons.append("DELEGATION_SKILL_MISMATCH")
        if assertion.audience != receiving_agent_id:
            reasons.append("DELEGATION_AUDIENCE_MISMATCH")
        if assertion.issuer_agent_id != assertion.coordinating_agent_id:
            reasons.append("DELEGATION_ISSUER_MISMATCH")
        if assertion.permitted_operation != f"skill:{skill_id}":
            reasons.append("DELEGATION_OPERATION_MISMATCH")

        if assertion.receiving_agent_id in assertion.delegation_chain[:-1]:
            reasons.append("DELEGATION_CYCLE_DETECTED")

        if not self._replay.consume(assertion.assertion_id):
            reasons.append("DELEGATION_ASSERTION_REPLAY_DETECTED")

        return len(reasons) == 0, reasons