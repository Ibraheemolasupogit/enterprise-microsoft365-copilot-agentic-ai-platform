# ADR-020: Governed workplace productivity and human-reviewed outputs

**Status:** Accepted
**Date:** 2026-11-26
**Milestone:** M10

## Context

M9 established pilot design, evaluation contracts and a failed M2 Copilot readiness gate. M10 must demonstrate representative Outlook, Teams, Word, Excel, PowerPoint and Copilot Chat workflows without live Microsoft 365 Copilot execution, fabricated productivity savings or unsupervised publication of drafts.

Scenario D (PROC-EXEC) requires deterministic KPI calculations, traceable M4 source references and explicit identification of missing evidence. Responsible AI controls must reuse Entra authorisation and Purview grounding patterns from M6 and M8.

## Decision

1. Implement a **simulated workplace scenario engine** under `copilot/workplace/` that produces draft-only outputs for six capability areas, consuming M9 use cases and M4 canonical records.
2. Calculate **financial and operational numbers** only via `ExecutiveKpiCalculator` — never via simulated generative text.
3. Maintain a **versioned prompt catalogue** (`copilot/data/prompt_catalogue.json`) with personas, input contracts, permitted sources, output schemas, security restrictions, human-review flags and evaluation criteria.
4. Enforce **three-stage authorisation**: draft generation → human review → publication/send/approval, with `WorkplacePublicationAuthorization` blocking automatic send, publish or transaction approval.
5. Apply **permission-aware grounding** before any simulated generation; withhold documents not authorised for Copilot grounding and block prompt-injection patterns in source content.
6. Record **realised ROAI as null** in all M10 evaluation outputs; benchmark metrics remain `measured: false`.
7. Live Copilot rollout remains **denied** while the M2 gate fails (`CopilotRolloutAuthorization` unchanged).

## Consequences

### Positive

- Reusable workplace patterns for M11 knowledge agents without claiming live Copilot execution.
- Scenario D provides an auditable executive briefing chain with deterministic KPIs.
- Security audit artefacts document negative controls (injection, unauthorised retrieval, auto-send).

### Negative / limitations

- No validation against real Copilot latency, model behaviour or tenant-specific semantic index quality.
- Narrative stubs are placeholders; human authors remain authoritative for final content.
- M2 gate and 26 blockers remain open — workplace scenarios are design and simulation only.

## Alternatives considered

| Alternative | Rejected because |
| --- | --- |
| Invoke external LLM APIs for “realistic” demos | Violates scope; introduces spend and non-synthetic risk |
| Single monolithic prompt file | Poor versioning and persona traceability |
| Auto-publish when human_review flag is true | Conflicts with M19 human approval pattern |

## References

- [ADR-019](ADR-019-gated-copilot-pilot-adoption.md) — Gated pilot adoption
- [ADR-018](ADR-018-mock-defender-purview-readiness.md) — Purview grounding
- `docs/copilot/workplace-productivity-scenarios.md`