# ADR-015 — Mock-First Graph Automation with Isolated Simulation State

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

M2 Copilot gate failed; M4 provides synthetic identities. M5 requires testable admin automation without tenant mutation or fabricated live evidence.

## Decision

1. Default `GraphClient` uses `MockGraphProvider` backed by M4 canonical data.
2. `LiveGraphProvider` is disabled unless `NOVA_M365_LIVE_ENABLED=true` and blocks synthetic identifiers.
3. Onboarding **planning** is separate from **simulated execution**; execution records go to `m365/simulation/simulation_state.json` only.
4. v1.0 Graph paths only in M5; permissions documented per operation.

## Consequences

- Tests and inventory reports are deterministic in CI.
- Live integration deferred with explicit safeguards.
- PowerShell scripts default to mock/local JSON.

## Revisit when

IG approves dev/test tenant and REM-GATE-COPILOT evidence exists for Copilot-related automation.