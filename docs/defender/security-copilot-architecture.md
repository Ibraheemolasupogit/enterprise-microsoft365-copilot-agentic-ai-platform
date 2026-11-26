# Security Copilot Integration Architecture (M8)

**Status:** reference architecture only — **not deployed**

## Intended capabilities

- Analyst assistance for incident triage and hunting queries.
- Incident summarisation grounded in Defender evidence and audit logs.
- Human review before containment or tenant-wide response actions.

## Licensing and prerequisites

- Validate Security Copilot SKUs against current Microsoft licensing documentation before pilot.
- Requires Defender XDR onboarding and appropriate admin roles.
- Separate from Microsoft 365 Copilot readiness gate (M2).

## Simulation boundary

`defender/simulation/summary.py` produces deterministic narrative with `security_copilot_executed: false`. This is **not** Microsoft Security Copilot output.

## Human review

All simulated summaries set `requires_human_review: true`. High-impact containment remains approval-gated via `defender/authorization.py`.