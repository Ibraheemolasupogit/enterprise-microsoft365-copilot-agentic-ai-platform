# ADR-021: Declarative knowledge agent and permission-aware retrieval

**Status:** Accepted
**Date:** 2026-11-26
**Milestone:** M11

## Context

M9 keeps Copilot rollout behind a failed M2 readiness gate (26 blockers, maturity 1.15). M10 established permission-aware grounding, prompt catalogues and workplace scenarios without live Copilot execution. M11 must package a **declarative Microsoft 365 knowledge agent** for NOVA Healthcare Services, reuse M4 canonical knowledge documents without mutating the dataset, and demonstrate Scenario C (PROC-POLICY) with deterministic local retrieval that is explicitly **not** native Microsoft 365 Copilot knowledge behaviour.

## Decision

1. Ship a reference **Agents Toolkit-style package** under `copilot/agent_package/nova-policy-knowledge/` with declarative agent manifest, Teams app manifest, versioned instructions, conversation starters, knowledge capability reference and icons — validated locally only; no fabricated tenant URLs, app registrations or deployment evidence.
2. Implement **`PolicyKnowledgeRetrieval`** composing M6 RBAC, M8 Purview (classification, DLP, sharing) and M10 `KnowledgeGroundingService` patterns. Authorisation runs **before** permitted hits are exposed; withheld documents do not leak titles or citations.
3. Bind M4 `knowledge_documents` DOC-SYN-0001–0006 to seven policy domains; add **synthetic supplements** (`copilot/data/knowledge_supplements.json`) only where required (remote working, version-conflict fixture) without altering M4 checksum.
4. Run **Scenario C** via `PolicyKnowledgeScenarioC` with personas (employee, HR, IT support, administrator, IG reviewer, external partner) covering abstention, injection, unauthorised access, outdated sources and conflicting versions.
5. Maintain a **deterministic evaluation dataset** (`knowledge_evaluation_dataset.json`) — benchmark retrieval and access control, not generative model quality.
6. **Live declarative agent deployment remains denied**; `KnowledgeAgentDeploymentReadiness` reuses `CopilotRolloutAuthorization` from M9.
7. Agent is **read-only** — no actions/tools (M12 reserved).

## Consequences

### Positive

- Clear separation between local retrieval engine and future SharePoint semantic index deployment.
- Reuses enterprise identifiers, Purview labels and RBAC matrix with minimal extension (Helpdesk SharePoint read for IT support scenarios).
- Auditable Scenario C outputs and package validation artefacts for governance registers.

### Negative / limitations

- No validation against real Copilot declarative agent runtime, semantic ranking or Microsoft-hosted model behaviour.
- SharePoint item IDs in the declarative manifest remain empty until an authorised pilot tenant is available.
- M2 gate and 26 blockers remain open.

## Alternatives considered

| Alternative | Rejected because |
| --- | --- |
| Invoke external LLM for answers | Violates scope; conflates retrieval tests with generative evaluation |
| Mutate M4 documents for richer policy text | Breaks checksum regression |
| Single SharePoint “everyone” library for grounding | Conflicts with M8 oversharing and M10 grounding controls |

## References

- [ADR-019](ADR-019-gated-copilot-pilot-adoption.md) — Rollout gates
- [ADR-020](ADR-020-governed-workplace-productivity.md) — Grounding and human review
- `docs/copilot/policy-knowledge-agent.md`
- `docs/copilot/declarative-agent-deployment-runbook.md`