# Teardown and residual resource verification plan

**Execution authorised (M25):** false
**Target:** M28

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
