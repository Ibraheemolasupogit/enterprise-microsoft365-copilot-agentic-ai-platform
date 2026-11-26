# ADR-022: Governed Copilot Studio orchestration and transactional boundaries

**Status:** Accepted
**Date:** 2026-11-26
**Milestone:** M12

## Context

M11 delivered a **read-only** declarative knowledge agent with local retrieval and Scenario C. M9 still denies live Copilot rollout (M2 gate failed, 26 blockers, maturity 1.15). The programme requires a **Copilot Studio Operations Concierge** (`AGENT-SYN-OPS`) with tool use, human approval for mutations, and Scenario B alignment without premature Dataverse, Dynamics 365, MCP or A2A implementation.

## Decision

1. Implement **`copilot/operations_concierge/`** as a deterministic local orchestration engine separate from **`ConciergeToolExecutor`**, covering classification, clarification, retrieval delegation (M11), tool execution and escalation.
2. Publish **Copilot Studio reference configuration** under `copilot/studio_package/nova-operations-concierge/` with explicit `package_type: reference_configuration` — not claimed as import-ready solution export.
3. Model eight mock-backed tools (case lookup, service prepare, compliance, procurement prepare, PO status, onboarding status, policy knowledge, escalation) with M13/M14 **contracts only**.
4. Enforce **transaction phases** (read, prepare, request approval, approve, execute, cancel) via `TransactionAuthorizationEngine` with parameter fingerprints, replay prevention, cross-user execution block and self-approval denial.
5. Store simulated mutations and approvals in **`ConciergeRuntimeState`** only; never mutate M4 canonical JSON.
6. **`OperationsConciergeScenarioB`** provides the agent-facing PROC-LAPTOP workflow and emits `M14ServiceCaseRequest` without claiming Dynamics persistence.
7. **Live Copilot Studio publication remains denied** via M9 `CopilotRolloutAuthorization`.

## Consequences

### Positive

- Clear boundary between conversational orchestration and governed tool execution.
- Reuses M6 RBAC, M7 Intune, M11 knowledge retrieval and M4 identifiers.
- Evaluation produces transcripts, action traces and approval evidence deterministically.

### Negative / limitations

- No validation against real Copilot Studio generative orchestration or connector runtime.
- Dataverse and Dynamics write paths are stubs until M13/M14.
- M2 gate and 26 blockers remain open.

## Alternatives considered

| Alternative | Rejected because |
| --- | --- |
| Single monolithic agent script | Violates separation of orchestration and execution; hard to test |
| Immediate Dataverse implementation | Premature M13 scope |
| External LLM for routing | Violates M12 constraints and honesty model |

## References

- [ADR-007](ADR-007-copilot-studio-vs-foundry.md)
- [ADR-019](ADR-019-gated-copilot-pilot-adoption.md)
- [ADR-021](ADR-021-declarative-knowledge-agent.md)
- `docs/copilot/operations-concierge.md`