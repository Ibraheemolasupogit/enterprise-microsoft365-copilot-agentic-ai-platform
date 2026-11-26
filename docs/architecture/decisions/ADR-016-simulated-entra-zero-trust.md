# ADR-016 — Simulated Entra ID and Zero Trust with Fail-Closed Evaluation

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

M2 Copilot readiness gate remains **failed** with 26 blockers; privileged access, MFA coverage and Conditional Access gaps are tracked as remediations only. M4 supplies immutable canonical identities. M5 established mock-first Graph automation without tenant mutation. M6 must model Zero Trust controls testably without claiming live Entra enforcement.

## Decision

1. **Read-only M4 coupling** — Identity catalogue and CA evaluation read `enterprise/output/canonical_dataset.json`; M6 overlays live in `entra/data/` and never mutate M4 output.
2. **Deterministic Conditional Access simulator** — `ConditionalAccessEngine` evaluates JSON policies with explicit priority, report-only mode, reason codes and fail-closed behaviour when required context is absent.
3. **Isolated lifecycle state** — Joiner, mover, leaver and guest-expiry execution records persist only under `entra/simulation/` (gitignored), separate from M5 simulation state.
4. **No live Entra** — No Microsoft Graph identity write paths, no PIM activation against a tenant, and no representation of simulated controls as live remediation.
5. **Agent and workload boundaries** — Agent authorisation rejects unrestricted inheritance of creator privileges; service principals and managed identities are scoped via the RBAC matrix and fixture catalogue.

## Consequences

- Security scenarios (`SEC-01`–`SEC-10`) are reproducible in CI via `python3 -m entra`.
- Gap-to-control mapping records `remediated_in_tenant: false` for M2/M3 blockers.
- Live Entra integration requires a separate approved milestone and runbook extension.

## Alternatives considered

- **Entra Graph policy export only** — Rejected for M6; would imply live tenant access.
- **In-place mutation of M4 users for lifecycle** — Rejected; breaks M4 checksum regression.

## Revisit when

IG approves a dev/test tenant, REM-GATE-COPILOT prerequisites clear, and live Conditional Access validation is explicitly in scope.