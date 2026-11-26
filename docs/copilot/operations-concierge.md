# Operations Concierge (Copilot Studio)

**Agent ID:** `AGENT-SYN-OPS`
**Milestone:** M12
**Status:** implemented (local orchestration and reference configuration)

## Purpose

The NOVA Operations Concierge is a **governed transactional agent design** for Microsoft Copilot Studio. It coordinates IT operations enquiries, device compliance checks, procurement preparation and policy knowledge while enforcing Entra RBAC, human approval and separation of duties.

## Architecture

```mermaid
flowchart TB
  User[Employee / IT user] --> Studio[Copilot Studio reference topics]
  Studio --> Orch[Local orchestration engine]
  Orch --> Classify[Intent classification]
  Orch --> Authz[Transaction authorization]
  Orch --> Tools[Tool executor]
  Tools --> M4[(M4 canonical reads)]
  Tools --> M7[M7 Intune workflow]
  Tools --> M11[M11 policy retrieval]
  Authz --> Approval[Approval store - runtime only]
  Tools --> M14Stub[M14 service case request stub]
```

## Configuration inventory

| Artefact | Path |
| --- | --- |
| Topics and triggers | `copilot/data/operations_concierge_topics.json` |
| Tool catalogue | `copilot/data/operations_concierge_tools.json` |
| Personas | `copilot/data/operations_concierge_personas.json` |
| Studio reference package | `copilot/studio_package/nova-operations-concierge/` |
| Instructions | `copilot/studio_package/nova-operations-concierge/instructions/agent-instructions-v1.0.md` |

Reference JSON under `studio_package/` is **not** claimed as an import-ready Copilot Studio solution export.

## Orchestration behaviour

`OperationsConciergeOrchestrator` performs deterministic:

1. Classification and entity extraction
2. Required-field validation and clarification
3. Tool selection (read vs prepare)
4. Authorization (M6 RBAC + concierge allow lists)
5. Approval routing for mutations
6. Escalation and safe fallback (including prompt-injection block)

Policy questions delegate to M11 `PolicyKnowledgeRetrieval` without A2A integration.

## Scenario B

`OperationsConciergeScenarioB` implements the agent-facing clinical laptop failure path (PROC-LAPTOP), reusing M7 endpoint evidence and M11 troubleshooting policy guidance. It emits a typed **M14 service case request** without claiming Dynamics 365 persistence.

## Execution

```bash
python3 -m copilot
python3 -m unittest tests.test_operations_concierge -v
```

## Related decisions

- [ADR-022](../architecture/decisions/ADR-022-governed-copilot-studio-orchestration.md)
- [ADR-019](../architecture/decisions/ADR-019-gated-copilot-pilot-adoption.md)
- [ADR-021](../architecture/decisions/ADR-021-declarative-knowledge-agent.md)
- [Copilot Studio security and ALM](copilot-studio-security-alm.md)