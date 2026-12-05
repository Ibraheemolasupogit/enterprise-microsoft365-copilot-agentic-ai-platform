"""Teardown guard logic — inventory and ownership verification without live Azure in tests."""

from __future__ import annotations

from typing import Any

from azure_deployment.deploy_guards import DEPLOYMENT_ID_PATTERN, PROGRAMME_TAG, RG_PATTERN

GUARDED_RESOURCE_TYPES = (
    "Microsoft.App/containerApps",
    "Microsoft.App/managedEnvironments",
    "Microsoft.ContainerRegistry/registries",
    "Microsoft.OperationalInsights/workspaces",
    "Microsoft.ManagedIdentity/userAssignedIdentities",
    "Microsoft.Authorization/roleAssignments",
)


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
    """Validate teardown preconditions using mock inventory when Azure is unavailable."""
    expected_tags = expected_tags or {
        "programme": PROGRAMME_TAG,
        "teardown_planned": "M28",
        "deployment_id": deployment_id,
    }
    inventory = mock_inventory or []
    failures: list[str] = []
    if not DEPLOYMENT_ID_PATTERN.match(deployment_id):
        failures.append("INVALID_DEPLOYMENT_ID")
    if subscription_id == "00000000-0000-0000-0000-000000000000":
        failures.append("SUBSCRIPTION_GUARD_REQUIRED")
    if not RG_PATTERN.match(resource_group):
        failures.append("RESOURCE_GROUP_PATTERN_MISMATCH")

    protected_hits: list[str] = []
    authorised_hits: list[str] = []
    unauthorised_hits: list[str] = []

    for item in inventory:
        name = str(item.get("name", ""))
        tags = item.get("tags") or {}
        item_type = str(item.get("type", ""))
        if item_type and item_type not in GUARDED_RESOURCE_TYPES and not item_type.startswith("Microsoft.App"):
            continue

        matches_deployment = tags.get("deployment_id") == deployment_id
        matches_programme = tags.get("programme") == expected_tags.get("programme")
        if not matches_deployment:
            if not matches_programme:
                protected_hits.append(name)
            else:
                unauthorised_hits.append(name)
            continue

        tag_ok = all(tags.get(k) == v for k, v in expected_tags.items())
        if not tag_ok:
            unauthorised_hits.append(name)
            continue
        authorised_hits.append(name)

    if protected_hits:
        failures.append("PROTECTED_RESOURCE_COLLISION")
    if unauthorised_hits:
        failures.append("UNAUTHORISED_NOVA_RESOURCE_TAG_MISMATCH")
    if inventory and not authorised_hits:
        failures.append("NO_AUTHORISED_DEPLOYMENT_INVENTORY")

    async_pending = [name for name in authorised_hits if name.endswith("-pending")]

    destructive_permitted = confirm_destructive and not dry_run and len(failures) == 0
    return {
        "milestone": "M27",
        "synthetic": True,
        "dry_run": dry_run,
        "destructive_permitted": destructive_permitted,
        "destructive_executed": False,
        "failures": failures,
        "authorised_resource_candidates": authorised_hits,
        "protected_resource_rejections": protected_hits,
        "unauthorised_resource_rejections": unauthorised_hits,
        "async_deletion_pending_mock": async_pending,
        "ownership_proof": "deployment_id_and_programme_tag",
        "note": "Pattern match alone is insufficient — deployment_id must match on every candidate resource.",
    }


def validate_resource_group_name(resource_group: str, *, environment_name: str, region: str) -> bool:
    expected = f"rg-nova-m28-{environment_name}-{region}"
    return resource_group == expected and bool(RG_PATTERN.match(resource_group))