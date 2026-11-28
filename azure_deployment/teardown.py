"""Teardown and residual resource verification design (not executed in M25)."""

from __future__ import annotations

from typing import Any


def build_teardown_plan() -> dict[str, Any]:
    resource_types = [
        "Microsoft.App/containerApps",
        "Microsoft.App/managedEnvironments",
        "Microsoft.ContainerRegistry/registries",
        "Microsoft.OperationalInsights/workspaces",
        "Microsoft.KeyVault/vaults",
        "Microsoft.ManagedIdentity/userAssignedIdentities",
        "Microsoft.Storage/storageAccounts",
        "Microsoft.Authorization/roleAssignments",
        "Microsoft.ManagedIdentity/federatedIdentityCredentials",
        "Microsoft.Consumption/budgets",
    ]

    return {
        "milestone": "M25",
        "execution_authorised_m25": False,
        "execution_target_milestone": "M28",
        "principles": [
            "verify subscription and resource ownership before delete",
            "restrict deletion to explicitly authorised deployment resource group",
            "never run subscription-wide destructive commands",
            "capture sanitised evidence before deletion",
            "verify deletion success with GET polls, not create response alone",
            "reconcile costs when billing data becomes available",
        ],
        "ordered_cleanup": resource_types,
        "asynchronous_deletion": [
            "Key Vault soft-delete and purge",
            "Container registry firewall rule propagation",
            "Role assignment eventual consistency",
        ],
        "soft_deleted_resources": [
            "Key Vault purge required after delete",
            "ACR may retain untagged manifests until purge task runs",
        ],
        "outside_resource_group_risks": [
            "Federated credentials on app registration created in Entra (M26 if authorised)",
            "GitHub environment secrets (not Azure resources)",
        ],
        "residual_billable_checks": [
            "ACR registry still exists",
            "Log Analytics workspace retention",
            "Public IP on managed environment if misconfigured",
        ],
    }