"""Reject caller attempts to supply identity fields via tool arguments."""

from __future__ import annotations

from typing import Any

FORBIDDEN_IDENTITY_ARGUMENT_KEYS = frozenset(
    {
        "requester_employee_id",
        "employee_id",
        "approver_employee_id",
        "executor_employee_id",
        "role_id",
        "concierge_role_id",
        "agent_id",
        "mcp_client_id",
        "service_principal_id",
        "fixture_token",
        "bearer_token",
        "authorization",
    }
)


def reject_identity_spoofing_in_arguments(
    arguments: dict[str, Any] | None,
    *,
    permitted_keys: frozenset[str] | None = None,
) -> tuple[bool, list[str]]:
    if not arguments:
        return True, []
    allow = permitted_keys or frozenset()
    violations: list[str] = []
    for key in arguments:
        if key in FORBIDDEN_IDENTITY_ARGUMENT_KEYS and key not in allow:
            violations.append(key)
    nested = arguments.get("parameters")
    if isinstance(nested, dict):
        for key in nested:
            if key in FORBIDDEN_IDENTITY_ARGUMENT_KEYS:
                violations.append(f"parameters.{key}")
    if violations:
        return False, ["IDENTITY_SPOOFING_ARGUMENT_REJECTED", *sorted(violations)]
    return True, []