# Milestone inventory — M1–M24

**Programme:** Enterprise Microsoft 365, Copilot & Agentic AI Transformation Platform
**Organisation:** NOVA Healthcare Services (fictional)
**Git baseline through M23:** `a8def15`
**M24 status:** implemented (local portfolio assurance)

This inventory consolidates phases A–F. Git commit identifiers are **historical anchors** from repository history; several early milestones share commits. Programme completion (24/24 local milestones) is **not** native enterprise production readiness.

---

## Phase summary

| Phase | Name | Milestones |
| --- | --- | --- |
| A | Enterprise foundation | M1–M4 |
| B | Microsoft 365 engineering | M5–M8 |
| C | Copilot adoption | M9–M11 |
| D | Connected business applications | M12–M15 |
| E | Advanced agent engineering | M16–M18 |
| F | Operational assurance and adoption | M19–M24 |

Machine-readable subset: [portfolio_assurance/data/milestone_inventory.json](../../portfolio_assurance/data/milestone_inventory.json).

---

## M1 — Repository Foundation and Transformation Charter

| Field | Detail |
| --- | --- |
| Business objective | Establish programme charter, standards and honest status vocabulary |
| Capability | Documentation, validation script, governance registers |
| Source | `scripts/validate-repo.sh`, `docs/charter/`, `AGENTS.md` |
| Validation | `./scripts/validate-repo.sh` |
| Evidence | [implementation-status.md](../governance/implementation-status.md) |
| ADRs | ADR-001–ADR-002 (early) |
| Classification | design-only / implemented (docs & tooling) |
| Git commits | `2e3e8ff` (also `74f91d3` on earlier foundation) |
| Limitations | No cloud deployment |

---

## M2 — Current-State Microsoft 365 Assessment

| Field | Detail |
| --- | --- |
| Business objective | Quantify maturity, gaps and Copilot blockers |
| Capability | `assessment/` engine and synthetic fixtures |
| Validation | `python3 -m assessment.engine` |
| Evidence | [assessment/output/current_state_report.json](../../assessment/output/current_state_report.json) |
| Key preserved metrics | Maturity **1.15/5**, blockers **26**, gaps **13** |
| Classification | tested |
| Git commits | `fbce881` (shared with M3) |

---

## M3 — Target Architecture and Adoption Strategy

| Field | Detail |
| --- | --- |
| Business objective | Target architecture, remediation and adoption mappings |
| Capability | Traceability engine, architecture docs |
| Validation | `python3 -m assessment.engine` (traceability) |
| Evidence | [assessment/output/traceability_report.json](../../assessment/output/traceability_report.json) |
| Documentation | [target-enterprise-architecture.md](../architecture/target-enterprise-architecture.md), [adoption-strategy.md](../adoption/adoption-strategy.md) |
| Classification | reference architecture |
| Git commits | `fbce881` |

---

## M4 — Synthetic Healthcare Enterprise

| Field | Detail |
| --- | --- |
| Business objective | Canonical synthetic dataset for 48 employees and scenarios A–G |
| Capability | `enterprise/generator`, `enterprise/validator` |
| Validation | `python3 -m enterprise` |
| Evidence | [enterprise/output/manifest.json](../../enterprise/output/manifest.json) |
| Classification | tested |
| Git commits | `66078b9` (shared M4–M13) |

---

## M5 — Microsoft 365 Administration and Graph Automation

| Field | Detail |
| --- | --- |
| Business objective | Admin automation patterns (onboarding Scenario A) |
| Capability | `m365/` mock Graph client |
| Scenario | A |
| Evidence | `m365/output/onboarding_plan_example.json` |
| ADR | ADR-007 |
| Classification | simulated |
| Git commits | `66078b9` |

---

## M6 — Entra ID and Zero Trust

| Field | Detail |
| --- | --- |
| Business objective | CA, RBAC, lifecycle simulation |
| Capability | `entra/` |
| Evidence | `entra/output/zero_trust_posture.json` |
| Classification | simulated |
| Git commits | `66078b9` |

---

## M7 — Endpoint Management and Intune

| Field | Detail |
| --- | --- |
| Business objective | Compliance, inventory, Scenario B endpoint path |
| Capability | `intune/` |
| Evidence | `intune/output/scenario_b_endpoint_evidence.json` |
| Classification | simulated |
| Git commits | `66078b9` |

---

## M8 — Microsoft Defender and Purview Readiness

| Field | Detail |
| --- | --- |
| Business objective | XDR, IG, Scenario E |
| Capability | `defender/`, `purview/`, `sharepoint/` |
| Evidence | `defender/output/` |
| Classification | simulated |
| Git commits | `66078b9` |

---

## M9 — Copilot Readiness and Pilot Design

| Field | Detail |
| --- | --- |
| Business objective | Readiness engine, 12-seat pilot **design** |
| Capability | `copilot/readiness/` |
| Evidence | `copilot/output/copilot_readiness_assessment.json` |
| Classification | implemented / blocked native rollout |
| Git commits | `66078b9` |

---

## M10 — Workplace Copilot Productivity Scenarios

| Field | Detail |
| --- | --- |
| Business objective | Workplace scenarios including Scenario D |
| Capability | `copilot/workplace/` |
| Evidence | `copilot/output/scenario_d_executive_productivity.json` |
| Classification | implemented (simulated drafts) |
| Git commits | `66078b9` |

---

## M11 — Declarative Microsoft 365 Knowledge Agent

| Field | Detail |
| --- | --- |
| Business objective | Declarative package + Scenario C |
| Capability | `copilot/knowledge_agent/` |
| Evidence | `copilot/output/scenario_c_policy_knowledge.json` |
| ADR | ADR-021 |
| Classification | reference package + local retrieval |
| Git commits | `66078b9` |

---

## M12 — Copilot Studio Operations Concierge

| Field | Detail |
| --- | --- |
| Business objective | Scenario B concierge orchestration |
| Capability | `copilot/operations_concierge/` |
| ADR | ADR-022 |
| Classification | implemented local orchestration |
| Git commits | `66078b9` |

---

## M13 — Power Platform and Dataverse Workflows

| Field | Detail |
| --- | --- |
| Business objective | Durable SQLite workflow authority |
| Capability | `power_platform/` |
| Evidence | `power_platform/output/scenario_b_power_platform_workflow.json` |
| Classification | locally implemented executable |
| Git commits | `66078b9` |

---

## M14 — Dynamics 365 Healthcare Operations

| Field | Detail |
| --- | --- |
| Business objective | Cases, work orders, Scenario B paths A/B |
| Capability | `dynamics365/` |
| Evidence | `dynamics365/output/scenario_b_dynamics365_operations.json` |
| ADR | ADR-024 |
| Classification | locally implemented executable |
| Git commits | `d1b7aae` |

---

## M15 — Salesforce Interoperability

| Field | Detail |
| --- | --- |
| Business objective | Partner sync Scenarios B and G |
| Capability | `salesforce/` |
| Evidence | `salesforce/output/scenario_g_partner_coordination.json` |
| ADR | ADR-025 |
| Classification | deterministic simulation |
| Git commits | `b9d3476` |

---

## M16 — MCP Tools and REST Integration

| Field | Detail |
| --- | --- |
| Business objective | Stdio MCP + REST approval |
| Capability | `integration/` |
| Evidence | `integration/output/scenario_b_mcp_integration.json` |
| ADR | ADR-026 |
| Classification | native SDK/protocol verified locally |
| Git commits | `027a989` |

---

## M17 — Multi-Agent Orchestration

| Field | Detail |
| --- | --- |
| Business objective | A2A delegation Scenario F |
| Capability | `multi_agent/` |
| Evidence | `multi_agent/output/scenario_f_multi_agent_operations.json` |
| ADR | ADR-027 |
| Classification | native SDK/protocol verified locally |
| Git commits | `1d05c32` |

---

## M18 — Microsoft Foundry, Fabric and Custom App Extensions

| Field | Detail |
| --- | --- |
| Business objective | Analytical + specialist + loopback portal |
| Capability | `extensions/` |
| Evidence | `extensions/output/custom_app_governed_access.json` |
| Classification | mixed local + fixture simulation |
| Git commits | `edde784` |

---

## M19 — Security, Governance and Human Approval

| Field | Detail |
| --- | --- |
| Business objective | Unified local security assurance gate |
| Capability | `security_assurance/` |
| Evidence | `security_assurance/output/local_security_readiness_assessment.json` |
| ADR | ADR-029 |
| Classification | implemented |
| Git commits | `47fb535` |

---

## M20 — Agent Testing, Evaluation and Reliability

| Field | Detail |
| --- | --- |
| Business objective | Golden dataset, strict evaluation gate |
| Capability | `agent_evaluation/` |
| Evidence | `agent_evaluation/output/evaluation_readiness_gate.json` |
| Classification | implemented |
| Git commits | `30dba6d` |

---

## M21 — GitHub CI/CD and Platform ALM

| Field | Detail |
| --- | --- |
| Business objective | Split CI, release manifest, ALM gates |
| Capability | `platform_alm/`, `.github/workflows/` |
| Evidence | `platform_alm/output/release_readiness_assessment.json` |
| ADR | ADR-031 |
| Classification | reference CI + local gates |
| Git commits | `4af2cba` |

---

## M22 — Observability and Operating Model

| Field | Detail |
| --- | --- |
| Business objective | Telemetry contract, operations dashboard |
| Capability | `enterprise_operations/` |
| Evidence | `enterprise_operations/output/operational_readiness_assessment.json` |
| ADR | ADR-032 |
| Classification | implemented (local) |
| Git commits | `23fcd77` |

---

## M23 — Adoption, Business Value and Rollout

| Field | Detail |
| --- | --- |
| Business objective | Financial models, rollout decisions |
| Capability | `business_transformation/` |
| Evidence | `business_transformation/output/business_transformation_gate.json` |
| ADR | ADR-033 |
| Classification | implemented (design gate) |
| Git commits | `a8def15` |
| Notes | Pilot **not** authorised; NPV negative |

---

## M24 — Final Enterprise Case Study and Portfolio Evidence

| Field | Detail |
| --- | --- |
| Business objective | Portfolio consolidation, assurance gate, demonstrations |
| Capability | `portfolio_assurance/`, `docs/portfolio/` |
| Validation | `PYTHONPATH=. python3 -m portfolio_assurance` |
| Evidence | `portfolio_assurance/output/portfolio_assurance_gate.json` (on gate pass) |
| ADR | ADR-034 |
| Classification | implemented |
| Git commits | uncommitted workspace atop `a8def15` (post-implementation audit) |

---

## Shared commit note

Milestones **M4–M13** share git commit **`66078b9`** in repository history. This reflects batch delivery, not simultaneous production deployment of every capability.
