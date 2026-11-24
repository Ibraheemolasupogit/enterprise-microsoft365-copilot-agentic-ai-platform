# ADR-006 — Native Microsoft 365 Copilot versus Custom Agents

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

NOVA must improve productivity without multiplying unaudited custom AI surfaces. M2 Copilot readiness gate failed; custom agents without governance (score 0 agent governance) would increase risk.

## Decision

1. **Default to Microsoft 365 Copilot and declarative/prebuilt extensions** for knowledge-worker productivity within the M365 hub.
2. **Custom agents (SDK, complex orchestration)** only after WAVE-2 gate, agent ownership (REM-GAP-10), human approval (REM-GAP-11), and evaluation harness (M20).
3. Custom agents must not replace M365 as primary UX for general staff.

## Consequences

- Faster time-to-value for briefing and policy discovery scenarios (WAVE-2/3).
- Custom build cost deferred until governance exists.
- Some niche workflows wait for WAVE-6.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Custom-first portal | Duplicates Teams/Copilot; higher cost and IG risk |
| Copilot-only, no agents | Insufficient for operational concierge |

## Security, cost, limitations

- Security: Copilot inherits user permissions — oversharing must be fixed first (M2 GAP-01).
- Cost: Copilot seat licence per user; custom agents add engineering and runtime cost.
- Limitation: Native Copilot cannot fully automate transactional writes without governed agents.

## Revisit when

- M20 evaluation shows prebuilt agents insufficient for approved use case with evidence, or Microsoft product capabilities materially change (re-validate docs).