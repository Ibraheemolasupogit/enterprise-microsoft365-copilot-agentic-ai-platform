# Implementation classification matrix

**Status:** implemented
**Model version:** 1.0.0
**Source:** [portfolio_assurance/data/implementation_classification.json](../../portfolio_assurance/data/implementation_classification.json)

Use this matrix to avoid implying every component is a live Microsoft integration.

---

## Categories

| Category | Meaning |
| --- | --- |
| Locally implemented and executable | Python modules run in this repo with deterministic outputs |
| Native SDK/protocol execution verified locally | Official SDK or protocol (MCP, A2A) exercised on loopback |
| Deterministic simulation | Behaviour modelled without live cloud control plane |
| Reference package with structural validation | JSON/YAML packages checked locally, not deployed |
| Native platform design reference | ADRs and reference files only |
| Native deployment unverified | Product feature described but not deployed here |
| Blocked or authorisation required | Human or tenant authorisation missing |

---

## Component classification

| Component | Classification |
| --- | --- |
| Microsoft Graph mock administration | Deterministic simulation |
| Entra policies | Deterministic simulation |
| Intune device management | Deterministic simulation |
| Defender XDR | Deterministic simulation |
| Purview | Deterministic simulation |
| Microsoft 365 Copilot | Native deployment unverified |
| Declarative agent package | Reference package structural validation |
| Copilot Studio | Reference package structural validation |
| Power Platform | Reference package structural validation |
| Dataverse-style SQLite persistence | Locally implemented and executable |
| Dynamics 365 local operations | Locally implemented and executable |
| Salesforce local provider | Deterministic simulation |
| MCP SDK execution | Native SDK/protocol execution verified locally |
| REST loopback | Locally implemented and executable |
| A2A SDK execution | Native SDK/protocol execution verified locally |
| Foundry fixture provider | Deterministic simulation |
| Fabric local analytical simulation | Deterministic simulation |
| Custom application | Locally implemented and executable |
| GitHub Actions workflow | Reference package structural validation |
| Microsoft ALM references | Native platform design reference |
| Native monitoring references | Native platform design reference |

---

## Scenario B vs Scenario F

| Demonstration | Classification summary |
| --- | --- |
| Scenario B | Linked chain of local + simulated components; SQLite transaction authority is real locally |
| Scenario F | Genuine A2A HTTP + MCP stdio; business outcomes still simulated |

---

## README and case study usage

When writing externally, prefix claims:

- “**Locally evidenced:** …”
- “**Reference design:** …”
- “**Blocked pending authorisation:** …”
