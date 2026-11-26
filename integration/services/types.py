"""Shared integration service types."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class OperationResult:
    status: str
    output: dict[str, Any] | None = None
    reason_codes: list[str] | None = None
    execution_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "output": self.output,
            "reason_codes": self.reason_codes or [],
            "execution_id": self.execution_id,
        }