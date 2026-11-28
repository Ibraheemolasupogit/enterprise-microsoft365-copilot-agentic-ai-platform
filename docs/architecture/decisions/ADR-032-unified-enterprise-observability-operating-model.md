# ADR-032: Unified enterprise observability and operating model

**Status:** Accepted (M22)
**Date:** 2026-11-28
**Related:** ADR-029, ADR-030, ADR-031

## Context

NOVA accumulated structured logs, audit contracts, metrics, evaluation results and delivery gates across M1–M21 without a single operational contract. M22 must consolidate observability, incident response and operating cadence without competing monitoring platforms, fabricated production metrics or bypassing independent M19/M20/M21 gates.

## Decision

1. Introduce **`enterprise_operations`** as the local observability and operating package, reusing `integration.observability`, `multi_agent.observability`, `security_assurance.audit_contract`, M20 evaluation and M21 delivery gates.
2. Publish a **versioned telemetry contract** distinguishing operational logs, metrics, traces, security audits and business events, with M19 sanitisation.
3. Correlate **Scenario B** and **Scenario F** through executable traces — label conceptual versus transport-actual spans.
4. Implement **executable** alert evaluation, incident coordination, recovery scenarios, SLI/SLO/error-budget maths and an **independent M22 operational readiness gate**.
5. Extend the **M18 custom application** with a bounded read-only operations dashboard view — no second enterprise application.
6. Preserve **M2 Copilot gate failure (26 blockers)** and **production deployment blocked**; do not claim native Azure Monitor, Sentinel or Microsoft 365 monitoring deployment.

## Consequences

- Local operational readiness is distinct from Copilot rollout readiness and native production operating readiness.
- Monitoring partial verification debt does not close architectural weakness.
- Native Microsoft observability remains reference architecture until authorised validation.

## Alternatives considered

- Adopting a parallel APM product — rejected (competes with Microsoft 365-centred strategy and M22 consolidation goal).
- Merging all events into a single generic log — rejected (loses audit and business semantics).