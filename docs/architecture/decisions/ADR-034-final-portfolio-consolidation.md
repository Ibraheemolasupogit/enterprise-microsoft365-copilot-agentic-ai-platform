# ADR-034: Final portfolio consolidation, evidence integrity and publication governance

**Status:** Accepted (M24)
**Date:** 2026-11-28
**Related:** ADR-002, ADR-005, ADR-033

## Context

After M23, the repository contained twenty-three milestones of local engineering, assurance gates and adoption design, but lacked a single portfolio narrative, claims traceability and a final acceptance boundary. Stakeholders could confuse **programme completion** with **native production readiness**, **forecast financial models** with **realised returns**, or **local protocol execution** with **live Microsoft tenant operation.

## Decision

1. Introduce **`portfolio_assurance`** as the M24 consolidation package with an executable final gate, evidence catalogue and bounded demonstration runner (`scripts/portfolio-demo.sh`).
2. Publish portfolio case studies, scenario guides, architecture diagrams and readiness matrices under **`docs/portfolio/`**, using progressive disclosure rather than duplicating every milestone module in the root README.
3. Redesign the **root README** as the portfolio entry point with explicit classification of local, simulated, reference and blocked capabilities.
4. Require **claims-to-evidence** traceability for quantitative statements in executive materials and the README, backed by machine-readable catalogue output.
5. Preserve **independent M19–M23 gates**, M2 maturity **1.15/5**, **26** Copilot blockers and **zero** realised ROI/ROAI unless future authorised native evidence exists.
6. State that **M24 gate pass** authorises **local portfolio acceptance only** — not native deployment, Copilot licensing or public publication without separate human authorisation.

## Consequences

- Portfolio quality improves without introducing a competing orchestration engine or new frontend.
- Publication readiness becomes a distinct decision from software milestone completion.
- Residual verification debt and limitation registers remain visible in final assurance output.

## Alternatives considered

- Single PDF export only — rejected (poor version control and reproducibility).
- Automatic full regression on every demo — rejected (bounded reviewer experience; deeper mode optional).
