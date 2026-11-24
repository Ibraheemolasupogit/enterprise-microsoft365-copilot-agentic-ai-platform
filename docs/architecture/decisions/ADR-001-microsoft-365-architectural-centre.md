# ADR-001 — Microsoft 365 as Architectural Centre

- **Status:** Accepted
- **Date:** 2026-11-24
- **Decision makers:** Portfolio engineering / enterprise architecture (design)

## Context

NOVA Healthcare Services already standardises employee collaboration on Microsoft 365. The transformation programme must add Copilot, agents, Power Platform, Dynamics 365 patterns and external interoperability without creating a parallel digital workplace that fragments identity, compliance and user experience.

## Decision

Microsoft 365 (including Entra ID identity alignment, Graph, Teams/SharePoint/Exchange/OneDrive, and Microsoft 365 Copilot) is the **architectural centre of gravity**.

All other platforms are treated as:

- **Extensions** of the Microsoft 365 workplace (agents, Copilot Studio, Agents SDK), or
- **Adjacent business applications** that must federate identity and honour Purview-aligned data handling (Power Platform, Dynamics 365, Salesforce interoperability, Foundry/Fabric).

Designs that would make Salesforce, a custom portal, or an unmanaged bot fabric the primary employee hub are out of programme intent.

## Consequences

- Graph and Microsoft 365 governance become default integration and control planes.
- Agent grounding prefers governed M365 knowledge sources before arbitrary web or siloed databases.
- Dynamics 365 and Power Platform work must reuse Entra identity and enterprise DLP patterns.
- Some best-of-breed point tools may be deferred if they weaken the centre.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Dynamics 365-centred programme | Strong for line-of-business ops, weak as everyday workplace hub for all staff |
| Salesforce-centred experience | Conflicts with existing M365 estate and IG model; limited to interoperability |
| Custom agent portal first | Higher build cost; duplicates Teams/Copilot surfaces |

## References

- [Logical architecture](../logical-architecture.md)
- [Scope and boundaries](../../charter/scope-and-boundaries.md)
- Official Microsoft 365 Copilot and Microsoft Graph documentation (validate at implementation time)
