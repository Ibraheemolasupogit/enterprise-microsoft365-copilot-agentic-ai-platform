# Environment topology

| Environment | Purpose | Data class | Native mapping |
| --- | --- | --- | --- |
| Local | Engineer validation | Synthetic | Workstation only |
| Development | Integrated features | Synthetic | Power Platform dev (planned) |
| Test | CI regression | Synthetic | GitHub Actions ubuntu-latest |
| UAT | Business acceptance | Synthetic | Copilot Studio test env (planned) |
| Pre-production | Dress rehearsal | Synthetic | Optional PP pre-prod (planned) |
| Production | Live estate | Regulated | Entra, M365, Dataverse prod — **not provisioned in M21** |

Contracts: `platform_alm/data/environment_contracts.json`. Production **fails closed** when fixture credentials or native readiness evidence is absent.

### Component notes

- **Dynamics 365** remains internal service-case authority; Salesforce is integration boundary only (ADR-012).
- **Copilot Studio** agent behaviour is version-controlled separately from environment bindings (`docs/delivery/copilot-studio-agent-alm.md`).
- **Foundry/Fabric** extensions require re-evaluation when model or prompt versions change (M18/M20 coupling).