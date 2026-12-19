# Teardown and residual resource verification plan

**Execution authorised (M25):** false (assessment milestone)
**Target:** M28
**Executed (S2 session):** tested — see [M28B live deployment evidence](m28b-live-deployment-evidence.md) (teardown initiated 2026-12-19T01:32:55Z; resource group deletion verified 2026-12-19T01:54:08Z)

## Principles

- verify subscription and resource ownership before delete
- restrict deletion to explicitly authorised deployment resource group
- never run subscription-wide destructive commands
- capture sanitised evidence before deletion
- verify deletion success with GET polls, not create response alone
- reconcile costs when billing data becomes available

## Ordered cleanup

- Microsoft.App/containerApps
- Microsoft.App/managedEnvironments
- Microsoft.ContainerRegistry/registries
- Microsoft.OperationalInsights/workspaces
- Microsoft.KeyVault/vaults
- Microsoft.ManagedIdentity/userAssignedIdentities
- Microsoft.Storage/storageAccounts
- Microsoft.Authorization/roleAssignments
- Microsoft.ManagedIdentity/federatedIdentityCredentials
- Microsoft.Consumption/budgets
