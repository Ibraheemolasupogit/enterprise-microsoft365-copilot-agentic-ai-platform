# ADR-030 — Enterprise agent evaluation and reliability assurance

- **Status:** Accepted
- **Date:** 2026-11-27

## Context

M11–M19 delivered agent capabilities, protocol boundaries and local security assurance. Accumulated verification debt (M15–M19), missing unified evaluation contracts, and ambiguous mutation outcomes required a dedicated M20 boundary without introducing competing orchestration, approval or evaluation engines.

## Decision

1. Introduce **`agent_evaluation/`** as the M20 assurance boundary: typed case contracts, golden dataset, metrics, thresholds, executable gate, verification debt register, fault injection and performance sampling.
2. **Extend** `integration/reliability/` with durable operation ledger and mutation reconciliation using existing approval and idempotency semantics — no second transaction engine.
3. **Extend** M12 runtime fault hooks (`ConciergeRuntimeState`) for deterministic transient read and mutation fault injection in tests.
4. **Reuse** M11/M12 evaluation benchmarks via delegation; distinguish deterministic local evaluation from native Microsoft platform evaluation in documentation.
5. Add **`extensions/fabric/evidence_temporal.py`** for analytical freshness semantics without presenting stale snapshots as current operational evidence.
6. Preserve **M2 Copilot gate** (maturity 1.15, 26 blockers), **M4 checksum**, and **M19 local security gate** as separate concerns.
7. Record verification debt closure honestly — retained items remain open in the register and risk treatment.

## Consequences

- Agent quality evidence is **tested locally** with explicit denominators and honest status labels.
- M16/M17 reliability debt is **substantially addressed**; selected M17/M18/M19 items remain partially closed or retained.
- Production Copilot rollout, NHS accreditation and Microsoft-hosted evaluation remain **unverified**.

## References

- [ADR-002](ADR-002-status-honesty-and-evidence-model.md)
- [ADR-026](ADR-026-governed-mcp-rest-integration.md)
- [ADR-027](ADR-027-governed-a2a-multi-agent-orchestration.md)
- [ADR-029](ADR-029-unified-security-governance-human-approval.md)
- [Verification debt register](../../governance/verification-debt-register.md)