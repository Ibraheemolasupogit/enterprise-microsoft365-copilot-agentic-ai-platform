# ADR-018 — Mock-First Defender XDR and Purview Readiness

- **Status:** Accepted
- **Date:** 2026-11-26

## Context

M2 retains overall maturity **1.15** and a failed Copilot gate with **26** blockers. M4 supplies canonical knowledge documents and Scenario E anchors. M6 RBAC and M7 endpoint signals must feed security incident correlation without mutating M4. M8 must model Defender XDR, Purview information governance, SharePoint oversharing assessment and Copilot information-security readiness without live tenant or Security Copilot execution.

## Decision

1. **Separate packages** — `defender/` for XDR incident simulation; `purview/` for classification, DLP and retention evaluation; `sharepoint/` for oversharing findings.
2. **Distinct control planes** — Classification, labelling, access authorisation, DLP and retention are evaluated independently; passing one does not imply the others.
3. **SOC authorisation tiers** — Read, investigate and containment actions map to M6 `RbacMatrix`; containment requires explicit human approval and revalidation.
4. **Scenario E** — Implements SCEN-E-security-incident with simulated AI summary (`security_copilot_executed: false`).
5. **Copilot readiness report** — Consumes M6, M7 and M8 findings but does not change M2 gate status or blocker count.
6. **Remediation separation** — Oversharing recommendations are not auto-executed.

## Consequences

- CI runs `python3 -m defender` and `tests/test_defender_purview.py`.
- M4 checksum unchanged; role matrix extended with SOC roles only.
- Security Copilot documented as reference architecture only.

## Alternatives considered

- **Single monolithic security module** — Rejected; obscures Purview vs Defender responsibilities.
- **Pass Copilot gate when simulated controls green** — Rejected; violates M2 baseline honesty.

## Revisit when

IG approves live Purview pilot, Security Copilot licences are procured, and Graph `SecurityIncident.ReadWrite.All` is authorised for containment runbooks.