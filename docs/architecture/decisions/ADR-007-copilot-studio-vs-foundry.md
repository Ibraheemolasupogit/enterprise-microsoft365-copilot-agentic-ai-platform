# ADR-007 — Copilot Studio versus Microsoft Foundry

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

NOVA has shadow Copilot Studio bots. Foundry offers deeper custom model/app patterns but increases platform sprawl if it becomes the employee hub.

## Decision

1. **Copilot Studio** is the default for **operational concierge** topics with connectors, aligned to M365 identity and DLP (WAVE-4, M12).
2. **Microsoft Foundry** is for **specialised extensions** (custom models, non-standard reasoning pipelines) that do not replace M365 UX — typically WAVE-6 with architecture review.
3. Foundry workloads require explicit cost cap and IG approval per use case.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Foundry-only agents | Higher build/ops cost; weaker M365 integration |
| Studio-only | May limit advanced multi-agent patterns |

## Security, cost, limitations

- Studio: connector credentials and DLP must be governed; shadow bots retired.
- Foundry: additional Azure cost and data boundary analysis.
- Limitation: Product SKU and feature names evolve — validate at implementation.

## Revisit when

- A documented use case fails in Studio within evaluation harness, or Microsoft consolidates Studio/Foundry positioning materially.