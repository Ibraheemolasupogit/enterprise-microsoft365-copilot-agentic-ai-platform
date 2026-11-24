# ADR-009 — Deterministic Workflows versus Agent Orchestration

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

Power Automate flows already exist with weak ALM. Multi-agent orchestration is attractive but M2 automation maturity is 1.33.

## Decision

1. **Default to deterministic Power Automate / Dataverse workflows** for known, stable business steps (procurement, joiner tasks).
2. **Agent orchestration** for ambiguous, multi-step assistance with mandatory human approval on mutating branches (WAVE-6).
3. Orchestration must emit auditable traces; no silent chained writes.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Agents for everything | Unpredictable; hard to test |
| Flows only | Poor natural-language UX |

## Security, cost, limitations

- Security: approval gateway required for writes (GAP-11).
- Cost: orchestration engineering and evaluation overhead.
- Limitation: A2A patterns immature in org — assess in M16/M17.

## Revisit when

- M20 reliability targets met for first orchestrated use case, or deterministic maintenance cost exceeds measured agent benefit (M23 evidence required).