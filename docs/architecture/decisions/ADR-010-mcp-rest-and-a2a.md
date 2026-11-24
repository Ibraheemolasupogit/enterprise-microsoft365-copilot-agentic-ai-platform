# ADR-010 — MCP versus REST and A2A

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

MCP enables standardised tool exposure; REST remains ubiquitous. M2 has no enterprise API catalogue (CTL-BA-04). CTL-AG-04 unassessed.

## Decision

1. **REST/Graph connectors first** for well-documented Microsoft and Dynamics APIs with least privilege.
2. **MCP tool servers** where multiple agents need the same mediated tools (M16), behind approval gateway and audit.
3. **A2A** only between owned agents in the same security domain — no autonomous cross-vendor agent chaining without IG review.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| MCP-only | Fewer legacy integrations |
| Ad-hoc REST per agent | Duplicated credentials and scopes |

## Security, cost, limitations

- Security: tool mediation mandatory; no direct database credentials in prompts.
- Cost: MCP server operations and maintenance.
- Limitation: MCP/A2A standards evolve rapidly — re-validate.

## Revisit when

- MCP mediation design accepted under REM-COV-AG-04, or official Microsoft guidance changes integration recommendations.