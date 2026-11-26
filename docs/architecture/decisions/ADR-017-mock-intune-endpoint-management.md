# ADR-017 — Mock-First Intune and Endpoint Lifecycle Simulation

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

M4 supplies canonical devices and Scenario B anchors (`DEV-SYN-00007`). M5 established mock Graph patterns; M6 provides Conditional Access and RBAC that must gate access and remediation. M7 must model Intune inventory, compliance, lifecycle and remediation without mutating M4 or claiming live tenant operations.

## Decision

1. **Read-only M4 coupling** — Device inventory reads `enterprise/output/canonical_dataset.json`; extended attributes live in `intune/data/device_overlays.json` and `intune/simulation/` only.
2. **Policy taxonomy** — Compliance policies, configuration profiles and endpoint security baselines are evaluated distinctly with shared reason codes and fail-closed behaviour for unknown or stale evidence.
3. **M6 integration** — `EntraIntuneIntegration` supplies compliance signals to `ConditionalAccessEngine`; remediation authorisation uses the M6 `RbacMatrix` without bypass.
4. **Scenario B boundary** — Endpoint workflow ends with simulated remediation or a Dynamics 365 service-case **contract stub** (`planned_m14`); no M14 implementation.
5. **No live Intune** — Graph paths are documented and mocked; no tenant enrolment, wipe or licence purchase.

## Consequences

- CI runs `python3 -m intune` and `tests/test_intune_endpoint.py`.
- `intune/output/` holds deterministic evidence artefacts.
- Live Intune integration requires explicit approval and a runbook extension.

## Alternatives considered

- **Mutate M4 compliance_state in simulation** — Rejected; breaks checksum regression.
- **Bypass CA for remediated devices** — Rejected; violates Zero Trust integration requirement.

## Revisit when

IG approves pilot device cohort, REM-GAP device-compliance items move to live validation, and Microsoft Graph deviceManagement write scopes are authorised.