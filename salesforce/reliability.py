"""Bounded retry, quarantine and sanitised failure recording for M15 integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Literal

FailureKind = Literal["transient", "permanent", "denied"]

SENSITIVE_DETAIL_KEYS = frozenset(
    {
        "employee_email",
        "employee_salary",
        "clinical_record",
        "finance_approval",
        "budget_commit",
        "procurement_amount",
        "payload",
        "payload_json",
    }
)


def utc_iso_from_clock(clock: Callable[[], float]) -> str:
    return datetime.fromtimestamp(clock(), tz=timezone.utc).isoformat()


def _sanitise_scalar(value: object) -> object:
    from security_assurance.audit_contract import sanitise_error_message

    if isinstance(value, str):
        return sanitise_error_message(value)
    return value


def sanitise_failure_detail(detail: dict) -> dict:
    """Drop sensitive or oversized payload fragments from persisted failure records."""
    safe: dict = {}
    for key, value in detail.items():
        if key in SENSITIVE_DETAIL_KEYS:
            continue
        if isinstance(value, dict):
            nested = {
                k: _sanitise_scalar(v) if not isinstance(v, dict) else v
                for k, v in value.items()
                if k not in SENSITIVE_DETAIL_KEYS
            }
            if nested:
                safe[key] = nested
        else:
            safe[key] = _sanitise_scalar(value)
    return safe


def classify_outbound_failure(reason_codes: list[str]) -> FailureKind:
    if any("DENIED" in c or "CONNECTOR_REQUIRES" in c for c in reason_codes):
        return "denied"
    permanent_markers = (
        "MISSING_FIELDS",
        "INVALID_INTEGRATION_TARGET",
        "OUTBOUND_CONTRACT_INCOMPLETE",
        "SENSITIVE_FIELD_LEAKAGE_BLOCKED",
        "OUTBOUND_FIELD_DENIED",
        "OUTBOUND_PAYLOAD_NOT_ALLOWLISTED",
        "QUARANTINE",
    )
    if any(any(m in c for m in permanent_markers) for c in reason_codes):
        return "permanent"
    transient_markers = ("SF_UPSERT_FAILED", "TRANSIENT", "CONCURRENCY", "PROVIDER_UNAVAILABLE")
    if any(any(m in c for m in transient_markers) for c in reason_codes):
        return "transient"
    return "permanent"


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_backoff_seconds: float = 2.0

    def backoff_seconds(self, attempt: int) -> float:
        return self.base_backoff_seconds * (2 ** max(0, attempt - 1))


@dataclass
class RetryDecision:
    attempt_now: bool
    status: str
    reason_codes: list[str]
    attempt_count: int = 0
    next_attempt_at_utc: str | None = None