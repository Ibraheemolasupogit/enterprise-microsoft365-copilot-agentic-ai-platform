# Verification debt register

**Last updated:** 2026-11-28 (M22)
**Status:** implemented (register); closure evidenced by executable tests only
**Machine-readable copy:** `agent_evaluation/data/verification_debt_register.json`

This register traces accumulated reliability and verification requirements from M15–M19 to executable tests. Items are marked `closed`, `partially_closed` or `retained` — never closed without test evidence.

## M15 — Salesforce interoperability

| ID | Requirement | Origin | Status | Evidence |
| --- | --- | --- | --- | --- |
| VD-M15-TRANSIENT-RETRY | Transient failure then bounded retry | M15 | **closed** | `tests/test_m15_reliability_correction.py` |
| VD-M15-RETRY-EXHAUSTION | Retry exhaustion and dead-letter | M15 | **closed** | `tests/test_m15_reliability_correction.py` |
| VD-M15-QUARANTINE | Quarantine and authorised redrive | M15 | **closed** | `tests/test_m15_reliability_correction.py` |
| VD-M15-INBOUND-RECOVERY | Inbound acknowledgement recovery | M15 | **closed** | `tests/test_m15_reliability_correction.py` |
| VD-M15-OUTBOX | M19 controlled payload correction | M19 | **closed** | `tests/test_m19_security_assurance.py` |

## M16 — MCP and REST

| ID | Requirement | Origin | Status | Evidence |
| --- | --- | --- | --- | --- |
| VD-M16-TRANSIENT-READ-RETRY | Transient read then successful retry | M16 | **closed** | `agent_evaluation/reliability_harness.py` |
| VD-M16-READ-EXHAUSTION | Bounded read retry exhaustion | M16 | **closed** | `integration/reliability/read_retry.py`, harness |
| VD-M16-PERMANENT-READ | Permanent errors not retried | M16 | **closed** | harness |
| VD-M16-MUTATION-RECONCILE | Ambiguous mutation timeout reconciliation | M16 | **closed** | `integration/reliability/mutation_reconciliation.py`, harness |
| VD-M16-TIMEOUT-NO-ROLLBACK | Adapter timeout does not claim rollback | M16 | **closed** | `tests/test_m16_completion_audit.py` |

## M17 — A2A orchestration

| ID | Requirement | Origin | Status | Evidence |
| --- | --- | --- | --- | --- |
| VD-M17-SPECIALIST-TIMEOUT | Specialist timeout handling | M17 | **closed** | `tests/test_m17_completion_audit.py` |
| VD-M17-CANCEL-NO-ROLLBACK | Cancellation does not imply transaction reversal | M17 | **closed** | `tests/test_m17_completion_audit.py` |
| VD-M17-RETRY-EXHAUSTION-A2A | Bounded specialist READ retry; uncertain mutations reconciled (not blind non-idempotent retry) | M17 | **partially_closed** | `tests/test_m20_a2a_reliability.py`; residual owner **R-02** |
| VD-M17-DUPLICATE-DELEGATION | Duplicate delegation suppression | M17 | **partially_closed** | `tests/test_m21_platform_alm.py`; residual owner **R-30** |

## M18 — Analytical reliability

| ID | Requirement | Origin | Status | Evidence |
| --- | --- | --- | --- | --- |
| VD-M18-STALE-ANALYTICS | Stale evidence not presented as current | M18 | **closed** | `tests/test_m20_analytical_freshness.py`, `extensions/fabric/temporal_enforcement.py` |

## M19 — Runtime isolation

| ID | Requirement | Origin | Status | Evidence |
| --- | --- | --- | --- | --- |
| VD-M19-RUNTIME-ISOLATION | Concurrent evaluation worker isolation | M19 | **partially_closed** | `tests/test_m20_runtime_isolation.py`; `tests/test_m21_platform_alm.py`; residual owner **R-30** |

## Honesty notes

- **Not all debt is closed.** Retained and partially closed items remain in programme risk treatment.
- Passing the M20 evaluation gate does **not** authorise Copilot rollout or production deployment.