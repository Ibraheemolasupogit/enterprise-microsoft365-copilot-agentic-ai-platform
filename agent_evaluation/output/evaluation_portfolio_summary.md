# M20 evaluation portfolio summary (synthetic NOVA)

**Milestone:** M20 — Agent Testing, Evaluation and Reliability
**Evaluation mode:** deterministic local execution only (no LLM-as-judge, no Microsoft-hosted evaluation)

## Scope

The M20 framework evaluates the enterprise agent chain through golden scenarios A–G, reusing M11/M12 benchmarks, M16 reliability probes, M17–M19 assurance boundaries and new mutation reconciliation. Passing the M20 gate does **not** authorise Copilot rollout (M2 gate remains failed with 26 blockers).

## Highlights

- **15** golden evaluation cases across scenarios **A–G** (positive, negative and adversarial mixes).
- **M16 mutation reconciliation** demonstrated with timeout boundary, durable operation identifiers and exact persisted business-record counts.
- **Verification debt:** 8 items **closed**, 3 **partially closed**, 1 **retained** (A2A mutation retry exhaustion).
- **Full unittest regression:** 427 tests, **425 passed**, **0 failed**, **2 skipped** (local).

## Artefact index

| Artefact | Path |
| --- | --- |
| Evaluation gate | `agent_evaluation/output/evaluation_readiness_gate.json` |
| Case results | `agent_evaluation/output/evaluation_case_results.json` |
| Verification debt | `agent_evaluation/output/verification_debt_closure_register.json` |
| Performance (local) | `agent_evaluation/output/local_performance_report.json` |
| Microsoft mapping | `docs/agent-evaluation/microsoft-platform-evaluation-reference.md` |

## Residual limitations

See `agent_evaluation/output/residual_limitations.json`. Native Foundry, Fabric, Copilot Studio and production telemetry evaluation remain future authorised work.