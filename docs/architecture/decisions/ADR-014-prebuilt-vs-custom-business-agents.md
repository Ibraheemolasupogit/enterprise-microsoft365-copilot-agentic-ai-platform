# ADR-014 — Prebuilt versus Custom Business Agents

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

M2 use-case prioritisation (baseline JSON) ranks policy assistant first (prebuilt/declarative), operations concierge (Studio), partner reconciliation (custom). Agent governance is absent.

## Decision

1. **Prebuilt/declarative** for policy Q&A on governed libraries (WAVE-3, M11).
2. **Copilot Studio** for operations concierge with connectors (WAVE-4, M12).
3. **Custom (SDK/orchestration)** only for partner reconciliation and multi-system flows after M19/M20 gates (WAVE-6).
4. Each agent requires named owners and evaluation pack before production promotion.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Custom-first for differentiation | Time, cost, governance debt |
| Prebuilt-only | Cannot cover transactional scenarios |

## Security, cost, limitations

- Security: transactional agents require human approval matrix.
- Cost: custom build highest TCO; prebuilt lowest for equivalent Q&A.
- Limitation: Prebuilt agents may not access all legacy systems without governed connectors.

## Revisit when

- Evaluation results (M20) show prebuilt quality below threshold for a scenario **with measured evidence**, not anecdote.