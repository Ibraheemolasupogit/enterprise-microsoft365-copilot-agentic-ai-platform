"""Teardown guard logic — dry-run inventory checks without destructive Azure calls."""

from __future__ import annotations

from typing import Any


def evaluate_teardown_guards(
    *,
    deployment_id: str,
    subscription_id: str,
    resource_group: str,
    expected_tags: dict[str, str] | None = None,
    mock_inventory: list[dict[str, Any]] | None = None,
    confirm_destructive: bool = False,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Validate teardown preconditions using mock inventory in M26."""
    expected_tags = expected_tags or {
        "programme": "enterprise-microsoft365-copilot-agentic-ai-platform",
        "teardown_planned": "M28",
    }
    inventory = mock_inventory or []
    failures: list[str] = []
    if not deployment_id.startswith("DEPLOY-"):
        failures.append("INVALID_DEPLOYMENT_ID")
    if subscription_id == "00000000-0000-0000-0000-000000000000":
        failures.append("SUBSCRIPTION_GUARD_REQUIRED")
    if not resource_group.startswith("rg-nova-m28-"):
        failures.append("RESOURCE_GROUP_PATTERN_MISMATCH")

    protected_hits: list[str] = []
    authorised_hits: list[str] = []
    for item in inventory:
        name = str(item.get("name", ""))
        tags = item.get("tags") or {}
        if tags.get("deployment_id") != deployment_id and deployment_id not in name:
            if tags.get("programme") != expected_tags.get("programme"):
                protected_hits.append(name)
            continue
        if all(tags.get(k) == v for k, v in expected_tags.items()):
            authorised_hits.append(name)

    if protected_hits:
        failures.append("PROTECTED_RESOURCE_COLLISION")

    destructive_permitted = confirm_destructive and not dry_run and len(failures) == 0
    return {
        "milestone": "M26",
        "synthetic": True,
        "dry_run": dry_run,
        "destructive_permitted": destructive_permitted,
        "destructive_executed": False,
        "failures": failures,
        "authorised_resource_candidates": authorised_hits,
        "protected_resource_rejections": protected_hits,
        "note": "M26 validates guard logic only; no Azure deletions.",
    }