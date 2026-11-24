# ADR-013 — Local Simulation versus Live Integration

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

Programme constraints prohibit unapproved cloud spend. M2/M3 engines run locally on synthetic fixtures. M4 will add synthetic enterprise data without requiring production tenant mutation.

## Decision

1. **Default:** implement and test in this repository (synthetic data, validation engines, unit tests).
2. **Live tenant/sandbox:** only with explicit approval, change record, and evidence capture — after relevant remediation items.
3. Assessment scores update only when new evidence is attached — not when target architecture is documented.

## Alternatives

| Alternative | Trade-off |
| --- | --- |
| Live-first development | Cost, IG risk, irreproducible demos |
| Pure paper architecture | No executable assurance |

## Security, cost, limitations

- Security: reduces accidental production changes.
- Cost: defers licence consumption until gates pass.
- Limitation: Synthetic fixtures may drift from production reality until M2 refreshed with controlled exports (if ever authorised and redacted).

## Revisit when

- REM-GATE-COPILOT remediated and IG approves limited dev/test tenant use for a defined cohort.