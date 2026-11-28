# ADR-026 — Governed MCP and REST integration

## Status

Accepted — implemented (local stdio MCP and loopback REST)

**Post-implementation note (2026-11-28):** MCP PyPI pin raised to `1.30.0` for CVE remediation. M16 evidence and Decision item 2 above record the **completion-time** SDK `1.28.1`. Transport remains **stdio** only; Streamable HTTP is not deployed.

## Context

ADR-010 reserved MCP mediation for M16. M12–M15 established approval integrity, Dynamics case ownership and Salesforce partner boundaries. The programme requires standardised agent tool exposure without bypassing existing authorization or duplicating business rules.

## Decision

1. Introduce package `integration/` with a **shared** `EnterpriseOperationsService` facade over M12 tools and M14/M15 reads.
2. Implement an executable **MCP server** using official SDK `mcp==1.28.1` with **stdio** transport for local verification.
3. Implement a **versioned REST API** on `127.0.0.1` with OpenAPI (`integration/rest/openapi.yaml`).
4. Keep Streamable HTTP, Copilot Studio native MCP and Foundry publication as **reference architecture** until explicitly verified.
5. Defer **A2A** to M17 — no agent delegation endpoints in M16.
6. Pin MCP SDK in `integration/requirements-mcp.txt`; CI installs it for protocol tests.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| REST-only tool surface | Poor agent discovery; duplicates tool metadata |
| FastMCP HTTP default | Exposes network attack surface; rejected for local milestone |
| Embed business rules in adapters | Violates M12–M15 integrity; rejected |

## Security, cost, limitations

- Security: fixture authentication locally; Entra integration design-only; revalidate authorization at execution.
- Cost: MCP server operations in production (planned).
- Limitation: Native Microsoft agent surfaces evolve — protocol revision must be re-recorded when SDK updates.

## Revisit when

- CTL-AG-04 mediation is production-assessed, or Microsoft publishes verified Copilot Studio MCP compatibility for NOVA's target SKUs.