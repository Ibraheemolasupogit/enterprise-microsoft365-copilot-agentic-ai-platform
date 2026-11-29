# NOVA Azure Bicep (M26)

**Compilation only in M26** — no live deployment.

## Compile

```bash
./scripts/validate-bicep.sh
```

## Parameters

- `environmentName` — short deployment id (e.g. `m27-demo`)
- `location` — default `uksouth`
- `expectedSubscriptionId` — guard value; workflows inject at runtime in M27 (never commit live IDs)
- `containerImage` — ACR image reference set during M27 push

## Trade-offs

Temporary architecture optimises cost and speed for portfolio validation. A durable enterprise deployment would add private networking, dedicated compute, externalised databases, and Key Vault-backed secrets.