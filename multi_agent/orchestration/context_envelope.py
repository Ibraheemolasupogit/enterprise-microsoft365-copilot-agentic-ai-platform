"""Typed, bounded context envelopes for specialist delegation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


ALLOWED_ENVELOPE_KEYS = frozenset(
    {
        "scenario_key",
        "device_id",
        "employee_id",
        "query",
        "case_id",
        "partner_org_id",
        "requisition_hint",
        "risk_topic",
        "persona_key",
        "correlation_id",
        "skill_payload",
    }
)


@dataclass
class ContextEnvelope:
    initiating_employee_id: str
    correlation_id: str
    fields: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        unknown = set(self.fields) - ALLOWED_ENVELOPE_KEYS
        if unknown:
            reasons.append("ENVELOPE_KEY_NOT_ALLOWED")
        if any(k in self.fields for k in ("conversation_history", "raw_token", "approval_secret")):
            reasons.append("SENSITIVE_FIELD_DENIED")
        return len(reasons) == 0, reasons

    def to_dict(self) -> dict[str, Any]:
        return {
            "initiating_employee_id": self.initiating_employee_id,
            "correlation_id": self.correlation_id,
            **self.fields,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ContextEnvelope":
        employee = payload.get("initiating_employee_id", "")
        correlation = payload.get("correlation_id", "")
        fields = {k: v for k, v in payload.items() if k not in ("initiating_employee_id", "correlation_id")}
        return cls(initiating_employee_id=employee, correlation_id=correlation, fields=fields)