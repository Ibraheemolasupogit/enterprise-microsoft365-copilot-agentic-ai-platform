"""Signed task access assertions for GetTask / CancelTask JSON-RPC boundaries."""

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
from typing import Any, Literal

from multi_agent.paths import DATA_DIR, RUNTIME_DIR
from multi_agent.security.delegation_envelope import DelegationAssertion
from multi_agent.security.fixture_registry import allowed_task_access_signing_keys


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _canonical_json(data: dict[str, Any]) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


TaskAccessOperation = Literal["get_task", "get_task_artifacts", "cancel_task"]


@dataclass(frozen=True)
class TaskAccessAssertion:
    assertion_id: str
    issued_at: str
    expires_at: str
    a2a_task_id: str
    agent_id: str
    initiating_employee_id: str
    orchestration_id: str
    correlation_id: str
    operation: str
    fixture_key: str
    delegation_assertion_id: str
    signature: str

    def claims_dict(self) -> dict[str, Any]:
        return {
            "assertion_id": self.assertion_id,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "a2a_task_id": self.a2a_task_id,
            "agent_id": self.agent_id,
            "initiating_employee_id": self.initiating_employee_id,
            "orchestration_id": self.orchestration_id,
            "correlation_id": self.correlation_id,
            "operation": self.operation,
            "fixture_key": self.fixture_key,
            "delegation_assertion_id": self.delegation_assertion_id,
        }

    def to_wire_dict(self) -> dict[str, Any]:
        payload = self.claims_dict()
        payload["signature"] = self.signature
        return payload

    @staticmethod
    def from_wire_dict(data: dict[str, Any]) -> "TaskAccessAssertion":
        return TaskAccessAssertion(
            assertion_id=str(data["assertion_id"]),
            issued_at=str(data["issued_at"]),
            expires_at=str(data["expires_at"]),
            a2a_task_id=str(data["a2a_task_id"]),
            agent_id=str(data["agent_id"]),
            initiating_employee_id=str(data["initiating_employee_id"]),
            orchestration_id=str(data["orchestration_id"]),
            correlation_id=str(data["correlation_id"]),
            operation=str(data["operation"]),
            fixture_key=str(data["fixture_key"]),
            delegation_assertion_id=str(data["delegation_assertion_id"]),
            signature=str(data.get("signature", "")),
        )


class TaskAccessReplayStore:
    """Single-use consumption for state-changing task-access operations (e.g. cancel_task)."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (RUNTIME_DIR / "task_access_replay.db")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS consumed_task_access(
                    assertion_id TEXT PRIMARY KEY,
                    operation TEXT NOT NULL,
                    consumed_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def consume_state_changing(self, assertion_id: str, operation: str) -> bool:
        if operation not in ("cancel_task",):
            return True
        now = _utc_now().isoformat()
        with sqlite3.connect(self.path) as conn:
            try:
                conn.execute(
                    "INSERT INTO consumed_task_access(assertion_id, operation, consumed_at) VALUES (?, ?, ?)",
                    (assertion_id, operation, now),
                )
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False


class TaskAccessEnvelopeAuthority:
    """Only the coordinator fixture key may sign task-access assertions."""

    def __init__(self, replay_store: TaskAccessReplayStore | None = None) -> None:
        policies = json.loads((DATA_DIR / "delegation_policies.json").read_text(encoding="utf-8"))
        self._ttl_seconds = int(policies.get("task_access_assertion_ttl_seconds", 120))
        self._replay = replay_store or TaskAccessReplayStore()

    @staticmethod
    def _signing_key() -> bytes:
        raw = os.environ.get("NOVA_A2A_DELEGATION_SIGNING_KEY", "").strip()
        return raw.encode("utf-8") if raw else b""

    def _sign(self, claims: dict[str, Any]) -> str:
        key = self._signing_key()
        if not key:
            raise RuntimeError("DELEGATION_SIGNING_KEY_REQUIRED")
        return hmac.new(key, _canonical_json(claims).encode("utf-8"), hashlib.sha256).hexdigest()

    def issue_from_delegation(
        self,
        delegation: DelegationAssertion,
        *,
        a2a_task_id: str,
        operation: TaskAccessOperation,
    ) -> TaskAccessAssertion:
        if delegation.fixture_key not in allowed_task_access_signing_keys():
            raise RuntimeError("TASK_ACCESS_SIGNING_NOT_AUTHORISED")
        now = _utc_now()
        expires = now + timedelta(seconds=self._ttl_seconds)
        claims = {
            "assertion_id": f"TA-{uuid.uuid4().hex}",
            "issued_at": now.isoformat(),
            "expires_at": expires.isoformat(),
            "a2a_task_id": a2a_task_id,
            "agent_id": delegation.receiving_agent_id,
            "initiating_employee_id": delegation.initiating_employee_id,
            "orchestration_id": delegation.orchestration_id,
            "correlation_id": delegation.correlation_id,
            "operation": operation,
            "fixture_key": delegation.fixture_key,
            "delegation_assertion_id": delegation.assertion_id,
        }
        signature = self._sign(claims)
        return TaskAccessAssertion(signature=signature, **claims)

    def verify(
        self,
        wire: dict[str, Any] | TaskAccessAssertion,
        *,
        a2a_task_id: str,
        agent_id: str,
        operation: TaskAccessOperation,
    ) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        try:
            assertion = wire if isinstance(wire, TaskAccessAssertion) else TaskAccessAssertion.from_wire_dict(wire)
        except (KeyError, TypeError, ValueError):
            return False, ["TASK_ACCESS_ASSERTION_MALFORMED"]

        if not self._signing_key():
            return False, ["DELEGATION_SIGNING_KEY_REQUIRED"]

        expected = self._sign(assertion.claims_dict())
        if not hmac.compare_digest(expected, assertion.signature):
            reasons.append("TASK_ACCESS_ASSERTION_SIGNATURE_INVALID")

        try:
            expires = datetime.fromisoformat(assertion.expires_at.replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
        except ValueError:
            reasons.append("TASK_ACCESS_ASSERTION_EXPIRY_INVALID")
            expires = _utc_now()
        if _utc_now() > expires:
            reasons.append("TASK_ACCESS_ASSERTION_EXPIRED")

        if assertion.a2a_task_id != a2a_task_id:
            reasons.append("TASK_ACCESS_TASK_MISMATCH")
        if assertion.agent_id != agent_id:
            reasons.append("TASK_ACCESS_AGENT_MISMATCH")
        if assertion.operation != operation:
            reasons.append("TASK_ACCESS_OPERATION_MISMATCH")
        if assertion.fixture_key not in allowed_task_access_signing_keys():
            reasons.append("TASK_ACCESS_SIGNING_NOT_AUTHORISED")

        if not reasons and operation in ("cancel_task",):
            if not self._replay.consume_state_changing(assertion.assertion_id, operation):
                reasons.append("TASK_ACCESS_ASSERTION_REPLAY_DETECTED")

        return len(reasons) == 0, reasons