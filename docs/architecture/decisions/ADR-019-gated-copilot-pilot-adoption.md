# ADR-019 — Gated Copilot Pilot Adoption

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

M2 retains overall maturity **1.15** and a **failed** Copilot readiness gate with **26** blockers. M3 defines WAVE-2 as the first wave that may enable Copilot features, but only after `REM-GATE-COPILOT` and `m2_copilot_readiness_gate_passed`. M8 confirms information-security preconditions are still not met for live deployment. M9 must enable pilot **design** and evaluation planning without licence assignment, tenant mutation or fabricated productivity evidence.

## Decision

1. Implement an integrated Copilot readiness engine that reports **M2 baseline**, **simulated target-control** and **live deployment** postures separately; unknown evidence remains `unassessed`, never compliant.
2. Permit **proposed** and **eligible** (hypothetical) pilot cohort selection from M4 employees; **authorised live participants** remain empty while the M2 gate fails.
3. Default capability path: **Licensed Microsoft 365 Copilot** for WAVE-2 pilot scenarios; declarative and Copilot Studio agents remain behind later waves (ADR-006, ADR-014).
4. ROAI and TCO engines produce **illustrative estimates** only; `realised_roai` stays null until M10+ pilot measurement exists.
5. Rollout authorization requires passed M2 gate, unchanged blocker count and maturity, human change approval and explicit funding — enforced in code.

## Consequences

- Programme can communicate a governed pilot charter and cohort design without implying rollout.
- Engineering surfaces deny live licence assignment requests while gates fail.
- M10 productivity scenarios can consume prioritised use cases and evaluation contracts.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Pilot without gate code | Violates M2/M3 honesty; risks premature spend |
| Skip ROAI until rollout | Loses AB-100 planning traceability |

## Security, cost, limitations

- Security: Copilot inherits permissions — oversharing and DLP gaps must close before live pilot (M8 findings).
- Cost: Copilot seat and adoption champion costs modelled; no prices guaranteed in repository.
- Limitation: No live Copilot or Copilot Studio execution in M9.

## Revisit when

M2 gate passes with evidence, funding is approved, and M10 authorises controlled pilot execution.