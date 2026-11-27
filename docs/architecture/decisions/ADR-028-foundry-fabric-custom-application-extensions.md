# ADR-028 — Foundry, Fabric and custom application extensions

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

M17 delivered governed A2A multi-agent orchestration. NOVA must extend Microsoft 365 with specialist AI, governed analytical intelligence and custom application experiences without displacing the collaboration hub, duplicating data platforms or introducing unaudited model and SQL execution.

## Decision

1. Implement **`extensions/`** as the M18 integration boundary: Foundry-style specialist synthesis, Fabric-style analytical intelligence and a local custom application.
2. Use a **deterministic model provider fixture** for specialist output; `native_foundry_execution_verified: false`. Azure Foundry adapter remains **disabled reference**.
3. Enforce **model governance** via an approved catalogue; separate model selection from instruction selection; block caller-supplied model override and untrusted hints.
4. Implement **allowlisted analytical queries** over existing SQLite and canonical M4 data — no unrestricted SQL, no Fabric capacity provisioning.
5. Expose a **loopback custom application** (stdlib HTTP + server-rendered `/ui`) reusing M16 REST patterns and M17 orchestration; `native_m365_agents_sdk_verified: false`.
6. Extend Scenarios **D** and **F** and add a **custom application scenario** with authorised and unauthorised analytical paths.
7. Enforce **grounding integrity** so specialist citations must map to supplied evidence; fabricated knowledge references are rejected before provider invocation.
8. Block **model-authorised transactions** by executing adversarial paths through the existing M13 workflow executor without valid approval.

## Consequences

- Specialist and analytical capabilities are **tested locally** with honest synthetic markers.
- Microsoft 365 remains the architectural centre; Foundry/Fabric are complementary extensions.
- Model output **cannot** satisfy approval requirements for business transactions.
- M16/M17 reliability and verification debt is **retained** for M19/M20.

## Alternatives considered

| Alternative | Trade-off |
| --- | --- |
| Second orchestration engine in Foundry | Violates M17 boundary; rejected |
| Separate Fabric data engineering repo | Scope creep; rejected |
| Live Azure OpenAI / Fabric capacity | Unapproved spend; rejected |

## References

- [ADR-007](ADR-007-copilot-studio-vs-foundry.md)
- [ADR-010](ADR-010-mcp-rest-and-a2a.md)
- [ADR-027](ADR-027-governed-a2a-multi-agent-orchestration.md)
- [Extension decision framework](../extensions/extension-decision-framework.md)