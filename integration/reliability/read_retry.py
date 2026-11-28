"""Bounded retry for classified transient read failures — never used for mutations."""

from __future__ import annotations

import time
from typing import Callable, TypeVar

from integration.services.types import OperationResult

T = TypeVar("T")

TRANSIENT_READ_REASONS = frozenset(
    {
        "TRANSIENT_READ_FAILURE",
        "PROVIDER_UNAVAILABLE_TRANSIENT",
    }
)


def is_transient_read_failure(reason_codes: list[str] | None) -> bool:
    if not reason_codes:
        return False
    return any(code in TRANSIENT_READ_REASONS or "TRANSIENT" in code for code in reason_codes)


def retry_read_operation(
    operation: Callable[[], OperationResult],
    *,
    max_attempts: int = 3,
    base_backoff_seconds: float = 0.05,
) -> OperationResult:
    last: OperationResult | None = None
    for attempt in range(1, max_attempts + 1):
        last = operation()
        if last.status != "error" or not is_transient_read_failure(last.reason_codes):
            return last
        if attempt < max_attempts:
            time.sleep(base_backoff_seconds * attempt)
    if last is not None and is_transient_read_failure(last.reason_codes):
        return OperationResult(
            "error",
            reason_codes=[*(last.reason_codes or []), "READ_RETRY_EXHAUSTED"],
        )
    return last if last is not None else OperationResult("error", reason_codes=["READ_RETRY_EXHAUSTED"])