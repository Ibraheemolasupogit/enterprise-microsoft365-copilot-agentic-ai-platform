"""Persistence for retry, quarantine and reconciliation audit state."""

from __future__ import annotations

import json
import uuid
from typing import Any, Callable

from salesforce.reliability import RetryPolicy, RetryDecision, sanitise_failure_detail, utc_iso_from_clock
from salesforce.store.database import SalesforceDatabase

FAILURE_KIND = str


class IntegrationReliabilityStore:
    def __init__(
        self,
        database: SalesforceDatabase,
        *,
        clock: Callable[[], float],
        policy: RetryPolicy | None = None,
    ) -> None:
        self._db = database
        self._clock = clock
        self._policy = policy or RetryPolicy()

    def get_retry_state(self, source_reference: str) -> dict[str, Any] | None:
        with self._db._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sf_integration_retry_state WHERE source_reference = ?",
                (source_reference,),
            ).fetchone()
        return dict(row) if row else None

    def pre_attempt_check(self, source_reference: str) -> RetryDecision:
        state = self.get_retry_state(source_reference)
        if not state:
            return RetryDecision(True, "ready", ["READY"], 0, None)
        if state["status"] == "quarantined":
            return RetryDecision(False, "quarantined", ["QUARANTINED_PERMANENT"], int(state["attempt_count"]))
        if state["status"] == "dead_letter":
            return RetryDecision(False, "dead_letter", ["DEAD_LETTER"], int(state["attempt_count"]))
        next_at = state.get("next_attempt_at_utc")
        if next_at:
            next_ts = _parse_iso(next_at)
            if next_ts > self._clock():
                return RetryDecision(
                    False,
                    "backoff",
                    ["BACKOFF_PENDING"],
                    int(state["attempt_count"]),
                    next_at,
                )
        return RetryDecision(True, "ready", ["READY"], int(state["attempt_count"]), next_at)

    def record_transient_failure(
        self,
        *,
        source_reference: str,
        direction: str,
        correlation_id: str | None,
        failure_class: str,
        reason_codes: list[str],
    ) -> RetryDecision:
        state = self.get_retry_state(source_reference)
        attempt = int(state["attempt_count"]) + 1 if state else 1
        max_attempts = int(state["max_attempts"]) if state else self._policy.max_attempts
        now = utc_iso_from_clock(self._clock)
        if attempt >= max_attempts:
            self._upsert_retry_state(
                source_reference=source_reference,
                direction=direction,
                correlation_id=correlation_id,
                attempt_count=attempt,
                max_attempts=max_attempts,
                failure_kind="transient",
                failure_class=failure_class,
                status="dead_letter",
                next_attempt_at=None,
                last_attempt_at=now,
            )
            self._db.record_dead_letter(
                source_reference=source_reference,
                correlation_id=correlation_id,
                failure_class=failure_class,
                detail=sanitise_failure_detail({"reason_codes": reason_codes, "attempt_count": attempt}),
            )
            return RetryDecision(False, "dead_letter", ["RETRY_EXHAUSTED"], attempt)
        from datetime import datetime, timezone

        backoff = self._policy.backoff_seconds(attempt)
        next_at = datetime.fromtimestamp(self._clock() + backoff, tz=timezone.utc).isoformat()
        self._upsert_retry_state(
            source_reference=source_reference,
            direction=direction,
            correlation_id=correlation_id,
            attempt_count=attempt,
            max_attempts=max_attempts,
            failure_kind="transient",
            failure_class=failure_class,
            status="pending",
            next_attempt_at=next_at,
            last_attempt_at=now,
        )
        return RetryDecision(False, "backoff", ["TRANSIENT_BACKOFF_SCHEDULED"], attempt, next_at)

    def record_permanent_failure(
        self,
        *,
        source_reference: str,
        direction: str,
        correlation_id: str | None,
        failure_class: str,
        reason_codes: list[str],
    ) -> None:
        now = utc_iso_from_clock(self._clock)
        self._upsert_retry_state(
            source_reference=source_reference,
            direction=direction,
            correlation_id=correlation_id,
            attempt_count=0,
            max_attempts=self._policy.max_attempts,
            failure_kind="permanent",
            failure_class=failure_class,
            status="quarantined",
            next_attempt_at=None,
            last_attempt_at=now,
        )
        qid = f"QUA-{uuid.uuid4().hex[:12].upper()}"
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO sf_quarantine(
                    quarantine_id, source_reference, correlation_id,
                    failure_class, reason_codes_json, created_at_utc, cleared_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    qid,
                    source_reference,
                    correlation_id,
                    failure_class,
                    json.dumps(reason_codes, sort_keys=True),
                    now,
                ),
            )

    def clear_success(self, source_reference: str) -> None:
        with self._db.transaction() as conn:
            conn.execute("DELETE FROM sf_integration_retry_state WHERE source_reference = ?", (source_reference,))

    def clear_quarantine_for_redrive(self, source_reference: str) -> bool:
        with self._db.transaction() as conn:
            row = conn.execute(
                "SELECT quarantine_id FROM sf_quarantine WHERE source_reference = ? AND cleared_at_utc IS NULL",
                (source_reference,),
            ).fetchone()
            if not row:
                return False
            now = utc_iso_from_clock(self._clock)
            conn.execute(
                "UPDATE sf_quarantine SET cleared_at_utc = ? WHERE source_reference = ?",
                (now, source_reference),
            )
            conn.execute(
                """
                UPDATE sf_integration_retry_state
                SET status = 'pending', attempt_count = 0, next_attempt_at_utc = NULL, updated_at_utc = ?
                WHERE source_reference = ?
                """,
                (now, source_reference),
            )
            return True

    def record_reconciliation_audit(
        self,
        *,
        source_reference: str,
        correlation_id: str | None,
        actor_role: str,
        actor_employee_id: str,
        operation: str,
        outcome: str,
        reason_codes: list[str],
    ) -> str:
        audit_id = f"RECON-{uuid.uuid4().hex[:12].upper()}"
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO sf_reconciliation_audit(
                    audit_id, source_reference, correlation_id,
                    actor_role, actor_employee_id, operation, outcome,
                    reason_codes_json, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    source_reference,
                    correlation_id,
                    actor_role,
                    actor_employee_id,
                    operation,
                    outcome,
                    json.dumps(reason_codes, sort_keys=True),
                    utc_iso_from_clock(self._clock),
                ),
            )
        return audit_id

    def _upsert_retry_state(
        self,
        *,
        source_reference: str,
        direction: str,
        correlation_id: str | None,
        attempt_count: int,
        max_attempts: int,
        failure_kind: str,
        failure_class: str,
        status: str,
        next_attempt_at: str | None,
        last_attempt_at: str,
    ) -> None:
        now = utc_iso_from_clock(self._clock)
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO sf_integration_retry_state(
                    source_reference, direction, correlation_id,
                    attempt_count, max_attempts, failure_kind, failure_class,
                    status, next_attempt_at_utc, last_attempt_at_utc, updated_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_reference) DO UPDATE SET
                    attempt_count = excluded.attempt_count,
                    failure_kind = excluded.failure_kind,
                    failure_class = excluded.failure_class,
                    status = excluded.status,
                    next_attempt_at_utc = excluded.next_attempt_at_utc,
                    last_attempt_at_utc = excluded.last_attempt_at_utc,
                    updated_at_utc = excluded.updated_at_utc
                """,
                (
                    source_reference,
                    direction,
                    correlation_id,
                    attempt_count,
                    max_attempts,
                    failure_kind,
                    failure_class,
                    status,
                    next_attempt_at,
                    last_attempt_at,
                    now,
                ),
            )


def _parse_iso(value: str) -> float:
    from datetime import datetime, timezone

    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()