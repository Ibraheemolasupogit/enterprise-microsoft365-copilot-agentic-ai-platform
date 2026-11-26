"""Bounded retries with exponential backoff for Graph calls."""

from __future__ import annotations

import time
from typing import Callable, TypeVar

from .errors import GraphError, GraphErrorKind, RetryExhaustedError

T = TypeVar("T")


def with_retries(
    operation: Callable[[], T],
    *,
    max_attempts: int = 4,
    base_delay: float = 0.25,
    is_retryable: Callable[[Exception], bool] | None = None,
) -> T:
    is_retryable = is_retryable or _default_retryable
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return operation()
        except Exception as exc:
            last_exc = exc
            if not is_retryable(exc) or attempt >= max_attempts - 1:
                if isinstance(exc, GraphError) and exc.kind == GraphErrorKind.THROTTLED:
                    raise RetryExhaustedError(str(exc)) from exc
                raise
            delay = base_delay * (2**attempt)
            if isinstance(exc, GraphError) and exc.retry_after_seconds:
                delay = max(delay, float(exc.retry_after_seconds))
            time.sleep(delay)
    raise RetryExhaustedError(str(last_exc or "unknown"))


def _default_retryable(exc: Exception) -> bool:
    if isinstance(exc, GraphError):
        return exc.kind in {
            GraphErrorKind.THROTTLED,
            GraphErrorKind.TIMEOUT,
            GraphErrorKind.UNKNOWN,
        }
    return False