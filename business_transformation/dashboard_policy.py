"""Role-based redaction for business-value dashboard."""

from __future__ import annotations

from typing import Any

FINANCIAL_ROLES = frozenset({"ROLE-EXEC-SPONSOR", "ROLE-EXEC-OPS"})


def apply_business_value_redaction(payload: dict[str, Any], *, role_id: str) -> dict[str, Any]:
    redacted = dict(payload)
    if role_id not in FINANCIAL_ROLES:
        redacted.pop("financial_estimates", None)
        fe = {"access": "redacted", "reason": "financial_assumptions_restricted"}
        redacted["financial_estimates"] = fe
    if role_id == "ROLE-EMPLOYEE":
        redacted.pop("blockers", None)
        redacted["blockers"] = {"access": "summary_only", "copilot_gate_failed": True}
    redacted["role_id"] = role_id
    return redacted