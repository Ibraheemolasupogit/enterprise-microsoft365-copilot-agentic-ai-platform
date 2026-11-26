# NOVA Copilot Pilot Charter (Design-Only)

**Status:** design-only
**Milestone:** M9
**Authorisation:** **none** — live pilot not permitted while M2 gate fails

---

## Scope

Design a **controlled** Microsoft 365 Copilot pilot for knowledge-worker personas across corporate functions. Execution is deferred to M10 once gates pass and funding is approved.

## Objectives

1. Validate prioritised use cases (`copilot/output/use_case_prioritisation.json`).
2. Measure baseline tasks defined in `copilot/data/evaluation_contract.json`.
3. Prove adoption and support models before wider WAVE-3 rollout.

## Out of scope

- Licence assignment or tenant configuration.
- Clinical or patient-facing Copilot scenarios.
- Custom SDK agents (M17–M18).

## Success criteria (pilot ready — not yet met)

- M2 Copilot gate passed with evidence.
- Authorised cohort non-empty with compliant endpoints.
- DPIA and licence audit complete (planned).
- Evaluation harness operational (M20 dependency).

## Governance

- Accountable: **P-ARC-01** (programme architecture).
- Data protection: **P-IG-01**.
- Security: **P-SEC-01**.
- All pilots require human change approval per M19 patterns.

## Rollback

Suspend pilot if DLP regression, oversharing increase, security incidents, or failed approval controls occur (`copilot/output/pilot_operating_model.json`).