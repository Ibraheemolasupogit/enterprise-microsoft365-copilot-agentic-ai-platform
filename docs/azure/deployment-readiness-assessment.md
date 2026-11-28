# Azure deployment readiness assessment (M25)

**Status:** design-only · read-only preflight
**Milestone:** M25

## Programme boundary

The original **24/24** local engineering programme (M24) remains the historical completion point. M25 adds Azure deployment **readiness and preflight** only — no resources are provisioned.

## Executive summary

- **Cloud provisioning authorised:** false
- **Native production deployment authorised:** false
- **Synthetic data only:** preserved
- **MCP stdio:** remains an internal subprocess; no public MCP HTTP surface required

## Runtime entry points reviewed

| Surface | Bind | Production posture |
| --- | --- | --- |
| `extensions/custom_app/app.py` | 127.0.0.1 | Requires Entra and 0.0.0.0 bind adaptation |
| `integration/rest/app.py` | 127.0.0.1 | Must not expose fixture auth publicly |
| `integration/mcp` stdio | subprocess | Deploy unchanged inside container |
| `multi_agent/a2a` specialists | 127.0.0.1 | In-container supervisor required |

## Preflight snapshot

- Azure CLI available: **True**
- Authentication verified: **True**
- Offline assessment only: **False**
- Regional service availability verified: **True**
- Regional quota/capacity verified: **True**

See [sanitised preflight evidence](sanitised-preflight-evidence.md) and machine-readable `azure_deployment/output/sanitised_preflight_evidence.json`.

## Related artefacts

- [Production gap register](production-gap-register.md)
- [Target architecture](target-architecture.md)
- [ADR-035](../architecture/decisions/ADR-035-azure-container-deployment-scope.md)
