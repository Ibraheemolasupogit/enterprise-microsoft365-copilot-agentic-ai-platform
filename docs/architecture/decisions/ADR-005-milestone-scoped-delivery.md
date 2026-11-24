# ADR-005 — Milestone-Scoped Delivery Without Premature Scaffolding

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

A 24-milestone programme invites empty folder trees (`m1`…`m24`, dozens of stub projects) that create noise, false sense of progress and maintenance burden.

## Decision

1. Implement **only** the authorised milestone’s artefacts.
2. Do **not** create hundreds of empty directories or stub projects for future milestones.
3. The roadmap remains documented in `README.md` and the capability map; links to future work are textual, not empty paths.
4. New top-level directories (`src/`, `infra/`, `agents/`, `evidence/`, etc.) are added when a milestone first needs them.
5. Basic CI and validation in Milestone 1 are limited to repository foundation checks; full ALM belongs to Milestone 21.

## Consequences

- Repository stays lean and reviewable.
- Later milestones may need to introduce structure deliberately (acceptable).
- Contributors must resist “helpful” scaffolding PRs.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Full monorepo skeleton for all milestones | High noise; violates milestone discipline |
| Separate repository per milestone | Fragments the coherent programme story |

## References

- [AGENTS.md](../../../AGENTS.md)
- [Transformation charter](../../charter/transformation-charter.md)
