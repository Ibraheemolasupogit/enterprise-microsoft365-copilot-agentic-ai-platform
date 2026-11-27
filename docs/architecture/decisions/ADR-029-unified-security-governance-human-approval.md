# ADR-029 — Unified security, governance and human approval

- **Status:** Accepted
- **Date:** 2026-11-27

## Context

M1–M18 delivered business capabilities, simulated Microsoft 365 controls and local agent orchestration boundaries. Accumulated verification debt spanned delegation assertions, approval integrity, knowledge grounding, partner redrive, analytical governance and custom application transport. M19 must unify assurance without duplicating identity platforms, approval engines or security scanners.

## Decision

1. Introduce **`security_assurance/`** as the M19 assurance boundary: threat model artefacts, control catalogue, principal matrices, human-approval policy, audit contract, executable scenario evaluation and local security readiness gate.
2. **Strengthen** existing enforcement in `entra`, `intune`, `multi_agent/security`, `salesforce`, `extensions/foundry` and `extensions/custom_app` — no second approval engine.
3. Bind delegation assertions with explicit **issuer, audience, permitted operation** claims and synthetic HMAC verification; document Entra workload-identity as a future production boundary.
4. Enforce **task-access replay** semantics: read-only `get_task` may replay within TTL; `cancel_task` is single-use.
5. Split **Intune lifecycle RBAC** into reassign, deploy, retire and destructive operations with approval gating for high-impact actions.
6. Add **controlled Salesforce outbox correction** with allowlisted fields, fingerprints, justification and audit.
7. Require **evidence authorization** before Foundry specialist grounding when M11 knowledge sources are cited.
8. Harden **custom application UI** with synthetic session cookies and CSRF for form posts — tokens not rendered in HTML.
9. Preserve **M2 Copilot readiness** (`maturity_score` 1.15, 26 blockers) and **M4 checksum**; passing M19 does not authorise production deployment or NHS accreditation.
10. Route Intune simulation mutations through **`NOVA_INTUNE_SIMULATION_STATE_PATH`** during assurance execution so regression tests do not require manual `device_state.json` cleanup.
11. Persist simulation overlay updates with **atomic file replace** and tolerate empty or partial runtime JSON so parallel regression does not require manual repair.

## Consequences

- Security controls are **tested locally** with honest status labels (`implemented`, `tested`, `simulated`, `reference architecture`).
- M16/M17 **reliability verification debt** remains open for M20 unless a defect is genuinely corrected with tests.
- Native Purview, Defender, Entra and Copilot rollout gates remain **unverified** in a live tenant.

## References

- [ADR-002](ADR-002-status-honesty-and-evidence-model.md)
- [ADR-011](ADR-011-delegated-vs-application-identities.md)
- [ADR-027](ADR-027-governed-a2a-multi-agent-orchestration.md)
- [ADR-028](ADR-028-foundry-fabric-custom-application-extensions.md)
- [Enterprise threat model](../security/enterprise-threat-model.md)