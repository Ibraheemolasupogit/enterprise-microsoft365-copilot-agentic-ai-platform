"""Graph error classification."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class GraphErrorKind(str, Enum):
    PERMISSION_DENIED = "permission_denied"
    NOT_FOUND = "not_found"
    THROTTLED = "throttled"
    TIMEOUT = "timeout"
    INVALID_IDENTITY = "invalid_identity"
    LIVE_PROVIDER_BLOCKED = "live_provider_blocked"
    RETRY_EXHAUSTED = "retry_exhausted"
    PAGINATION_FAILED = "pagination_failed"
    VALIDATION = "validation"
    UNKNOWN = "unknown"


@dataclass
class GraphError(Exception):
    kind: GraphErrorKind
    message: str
    status_code: int | None = None
    retry_after_seconds: int | None = None

    def __str__(self) -> str:
        return f"{self.kind.value}: {self.message}"


class RetryExhaustedError(GraphError):
    def __init__(self, message: str):
        super().__init__(GraphErrorKind.RETRY_EXHAUSTED, message)