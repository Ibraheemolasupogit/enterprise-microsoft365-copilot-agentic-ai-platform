# ADR-003 — Synthetic Data Only

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

Healthcare-shaped scenarios are essential for realism, but real patient identifiable information (PII/PHI) and confidential employee data must never enter this portfolio repository or its CI logs.

## Decision

1. Only **synthetic** organisational, staff, patient and operational data may be created or stored in this repository.
2. Synthetic data must be explicitly labelled as fictional.
3. Generators and samples introduced in Milestone 4+ must avoid using real NHS numbers, real hospital names as if asserting truth, or scraped personal data.
4. Production tenant exports are forbidden unless fully redacted and approved under the security policy — default is **do not import**.

## Consequences

- Demo realism is slightly reduced; mitigated with carefully designed synthetic personas and sites.
- Validation scripts may include heuristics to flag likely real-data markers over time.
- Contributors must not “just use a sample from work”.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Anonymised real extracts | Re-identification risk; governance overhead inappropriate for portfolio repo |
| No healthcare-shaped data | Weakens relevance of Dynamics/Copilot scenarios |

## References

- [Synthetic data policy](../../governance/synthetic-data-policy.md)
- [Security policy](../../governance/security-policy.md)
