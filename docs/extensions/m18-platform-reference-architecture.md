# M18 platform reference architecture

**Status:** reference architecture (native components unverified)
**Milestone:** M18

## Component map

| Component | Local implementation | Native reference |
| --- | --- | --- |
| Foundry specialist agent | `extensions/foundry/` | `extensions/reference/foundry_specialist.reference.json` |
| Fabric data agent | `extensions/fabric/` | `extensions/reference/fabric_data_agent.reference.json` |
| Microsoft 365 Agents SDK app | `extensions/custom_app/` | `extensions/reference/m365_agents_sdk.reference.json` |
| Entra workload identity | Fixture tokens | `integration/reference/entra_authentication_design.md` |
| Teams / M365 entry points | Not published | Documented in SDK reference |

## Deployment posture

| Environment | M18 behaviour |
| --- | --- |
| Local developer | Loopback HTTP, SQLite, deterministic model fixture |
| Future sandbox | Would require explicit approval for Azure AI and Fabric capacity |
| Production | Out of scope until M19–M21 governance and ALM milestones |

## Cost and licensing

Synthetic cost assumptions only (`extensions/data/model_catalogue.json`). Copilot, Studio, Fabric and Azure AI SKUs require separate entitlement evidence (not claimed in M18).

## Authoritative Microsoft references (terminology verification)

| Topic | Documentation |
| --- | --- |
| Microsoft Foundry (Azure AI Foundry) | [https://learn.microsoft.com/azure/ai-foundry/](https://learn.microsoft.com/azure/ai-foundry/) |
| Microsoft Fabric | [https://learn.microsoft.com/fabric/](https://learn.microsoft.com/fabric/) |
| Fabric data agents | [https://learn.microsoft.com/fabric/data-science/concept-data-agent](https://learn.microsoft.com/fabric/data-science/concept-data-agent) |
| Microsoft 365 Agents SDK | [https://learn.microsoft.com/microsoft-365/agents-sdk/](https://learn.microsoft.com/microsoft-365/agents-sdk/) |

Native integrations in this repository are **not** verified against live tenants (`native_*_verified: false`).

## Local-to-cloud path

1. Harden model governance and human approval (M19).
2. Add evaluation harness and reliability controls (M20).
3. Publish CI/CD and environment separation (M21).
4. Authorise Fabric/Foundry tenants with Purview alignment (future waves).