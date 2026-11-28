# Reliability and failure-recovery demonstration

**Status:** implemented (guidance)
**Harness:** `agent_evaluation/reliability_harness.py`
**Verification debt:** [verification-debt-register.md](../governance/verification-debt-register.md)

This guide documents **engineered reliability behaviours** evidenced in tests and JSON outputs. It does **not** claim full distributed fault tolerance or production SLO attainment.

---

## Outcome vocabulary

| Label | Meaning |
| --- | --- |
| Recovered | Transient fault cleared within bounded retries |
| Escalated | Human or operational hand-off required |
| Unresolved | Permanent failure or exhausted retries |
| Partially verified | Behaviour tested locally; native scale unproven |
| Unsupported | Explicitly out of scope |

**Dead-letter states are not classified as successful recovery.**

---

## Evidenced behaviours

| Behaviour | Origin | Status |
| --- | --- | --- |
| Transient read recovery | M15/M16 | closed |
| Bounded retry exhaustion | M15/M16 | closed |
| Permanent failure without retry | M16 harness | closed |
| Ambiguous mutation outcome | M16 reconciliation | closed |
| Durable reconciliation | M16 `mutation_reconciliation.py` | closed |
| Duplicate transaction prevention | M13/M17/M21 tests | partially closed (VD-M17-DUPLICATE-DELEGATION) |
| A2A specialist unavailability | M17 tests | closed |
| Partial task completion | Scenario F JSON | tested |
| Salesforce dead-letter state | M15 reliability tests | closed — quarantine, not “recovered” |
| Authorised recovery / redrive | M15 quarantine tests | closed where implemented |
| Stale evidence suppression | M18/M20 | closed |
| Operational incident escalation | M22 dashboards | design + local JSON |
| Failed evaluation gate detection | M20 gate | closed |
| Failed release integrity detection | M21 manifest tests | closed |

---

## Representative tests

```bash
PYTHONPATH=. python3 -m pytest tests/test_m15_reliability_correction.py -q
PYTHONPATH=. python3 -m pytest tests/test_m16_correction.py -q
PYTHONPATH=. python3 -m pytest tests/test_m20_a2a_reliability.py -q
PYTHONPATH=. python3 -m agent_evaluation
```

---

## Partially closed debt (preserved)

| ID | Topic |
| --- | --- |
| VD-M17-RETRY-EXHAUSTION-A2A | Specialist read retry vs mutation policy |
| VD-M17-DUPLICATE-DELEGATION | Duplicate delegation suppression |
| VD-M19-RUNTIME-ISOLATION | Concurrent worker isolation |

M24 does **not** force closure without new test evidence.

---

## Adapter honesty

Timeout adapters **do not claim rollback** when outcome is unknown (VD-M16-TIMEOUT-NO-ROLLBACK). Cancellation does not imply transaction reversal (VD-M17-CANCEL-NO-ROLLBACK).
