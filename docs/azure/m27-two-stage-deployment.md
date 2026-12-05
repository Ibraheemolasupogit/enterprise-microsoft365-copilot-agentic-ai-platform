# M27 two-stage controlled deployment sequence

**Status:** implemented (M27A.1); **not executed**

## Stage 1 — foundation (`stage1-foundation.bicep`)

Subscription deployment creates:

- Dedicated resource group `rg-nova-m28-{environment}-{region}`
- Log Analytics workspace (PerGB2018, 30-day retention)
- User-assigned managed identity
- Azure Container Registry (Basic, admin disabled)
- **AcrPull** role assignment scoped to the registry (registry reader for the workload identity)
- Container Apps **managed environment** only (consumption)

**No** NOVA container app with public ingress in this stage.

Script mode: `NOVA_DEPLOY_MODE=foundation`

## Stage 2 — application (`stage2-application.bicep`)

Resource group deployment creates/updates:

- Container App with **digest-pinned** image from ACR (`nova-agent-workload@sha256:...`)
- Registry authentication via user-assigned identity on `configuration.registries`
- ACA secrets: Entra client secret + `NOVA_A2A_DELEGATION_SIGNING_KEY`
- Easy Auth auth config (`Return401` default; health paths excluded)
- External HTTPS ingress enabled **together** with Easy Auth in the same template pass

Script modes:

1. `NOVA_DEPLOY_MODE=publish-image` — local `linux/amd64` image → ACR (digest recorded)
2. `NOVA_DEPLOY_MODE=deploy-app` — stage 2 Bicep/ARM with manifest digest
3. `NOVA_DEPLOY_MODE=validate` — `azure-smoke.sh` against `NOVA_SMOKE_BASE_URL`

## Local image ID vs registry manifest digest

| Identifier | Purpose |
| --- | --- |
| `docker inspect` config hash / `sha256:7b5c6173…` | Local build configuration identity (M26/M27A assurance) |
| `*.azurecr.io/nova-agent-workload@sha256:…` | Authoritative pull reference for Azure Container Apps (record after push) |

Do not treat local and registry digests as interchangeable.