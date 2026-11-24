# ADR-002 — Status Honesty and Evidence Model

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

Enterprise portfolio repositories often over-claim maturity (“production ready”, “secured”, “30% efficiency gain”) without artefacts. That destroys trust with assessors and creates unsafe assumptions for Copilot/agent work.

## Decision

The programme adopts a mandatory status vocabulary and evidence register:

| Status | Meaning |
| --- | --- |
| implemented | Artefacts or code exist in-repo for the capability |
| tested | Verification evidence exists and is linked |
| simulated | Behaviour demonstrated with mocks/synthetic runs, not production |
| reference architecture | Design guidance only; not built |
| design-only | Documented intent without implementation |
| planned | On the roadmap; not started |
| blocked | Cannot proceed; reason recorded |

Evidence entries must state what was observed, when, by whom (persona/role), and must not fabricate metrics. Milestone completion reports must cite validation command output.

## Consequences

- Extra discipline updating `implementation-status.md` and `evidence-register.md`.
- Marketing-style benefit claims are forbidden until measurement methods exist (M23+) and real evidence is attached.
- AI agents are instructed in `AGENTS.md` to refuse fabricated evidence.

## Alternatives considered

| Alternative | Why not chosen |
| --- | --- |
| Binary done/not done | Too coarse for architecture programmes |
| Traffic-light RAG without definitions | Ambiguous across contributors |

## References

- [Implementation status register](../../governance/implementation-status.md)
- [Evidence register](../../governance/evidence-register.md)
