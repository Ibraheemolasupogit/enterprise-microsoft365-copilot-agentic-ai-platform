# Organisational intelligence integration (M18)

**Status:** reference architecture + local cross-domain contracts
**Milestone:** M18

## Relationships

| Capability | Role in NOVA programme | Local M18 implementation |
| --- | --- | --- |
| Microsoft 365 / Work IQ | Collaboration and work context | M10 workplace scenarios |
| Fabric IQ | Analytical semantic context | Allowlisted queries + semantic contracts |
| Foundry IQ | Specialist reasoning context | Grounded synthesis with citations |
| Microsoft Graph | Organisational directory and activity | M5 mock Graph (not live) |
| Enterprise semantic contracts | Shared business terminology | `extensions/data/semantic_contracts.json` |
| Knowledge retrieval | Policy grounding | M11 retrieval reused in Foundry service |

**Important:** Microsoft IQ product capabilities are **not** conflated with local Python modules. Native IQ integration remains `native_iq_verified: false`.

## Cross-domain context contracts

`extensions/org/context_contracts.py` preserves entity identifiers, metric definitions, source authority, classification, actor permissions, temporal context, provenance and uncertainty across agents.

Consistent terminology (for example `service_case`, `sla_breach_risk`) reduces semantic drift between Copilot, Studio, analytical and specialist responses.