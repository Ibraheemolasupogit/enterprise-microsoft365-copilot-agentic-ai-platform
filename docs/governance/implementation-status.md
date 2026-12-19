# Implementation Status Register

**Last updated:** 2026-12-19 (M29A)
**Vocabulary:** implemented · tested · simulated · reference architecture · design-only · planned · blocked
**Related ADR:** [ADR-002](../architecture/decisions/ADR-002-status-honesty-and-evidence-model.md)

---

## Milestone roll-up

| Milestone | Name | Status | Notes |
| --- | --- | --- | --- |
| M1 | Repository Foundation and Transformation Charter | **implemented** (documentation & tooling) | No cloud deployment |
| M2 | Current-State Microsoft 365 Assessment | **implemented** (synthetic fixtures and tested engine) | Not a live tenant audit |
| M3 | Target Architecture and Adoption Strategy | **implemented** (reference architecture, remediation & adoption mappings) | Copilot gate still failed |
| M4 | Synthetic Healthcare Enterprise | **implemented** (generator & validator tested) | Canonical dataset in `enterprise/output/` |
| M5 | Microsoft 365 Administration and Graph Automation | **implemented** (mock Graph; simulation-only writes) | Live provider not implemented |
| M6 | Entra ID and Zero Trust | **implemented** (simulated CA, RBAC, lifecycle) | No live Entra |
| M7 | Endpoint Management and Intune | **implemented** (mock Graph Intune; simulated compliance) | No live enrolment |
| M8 | Microsoft Defender and Purview Readiness | **implemented** (simulated XDR, Purview, oversharing) | M2 gate still failed |
| M9 | Copilot Readiness and Pilot Design | **implemented** (readiness, pilot design, ROAI illustration) | M2 gate still failed |
| M10 | Workplace Copilot Productivity Scenarios | **implemented** (six workload scenarios, Scenario D, prompt catalogue) | M2 gate still failed |
| M11 | Declarative Microsoft 365 Knowledge Agent | **implemented** (declarative package, Scenario C, local retrieval) | M2 gate still failed |
| M12 | Copilot Studio Operations Concierge | **implemented** (local orchestration, Scenario B, Studio reference) | M2 gate still failed |
| M13 | Power Platform and Dataverse Workflows | **implemented** (SQLite workflow store, Scenario B integration, reference Automate designs) | No live Dataverse |
| M14 | Dynamics 365 Healthcare Operations | **implemented** (SQLite operations store, M13 inbox, paths A/B, M15 contracts) | No live Dynamics tenant |
| M15 | Salesforce Interoperability | **implemented** (SQLite Salesforce store, outbound/inbound sync, Scenario B/G) | No live Salesforce tenant |
| M16 | MCP Tools and REST Integration | **implemented** (stdio MCP, loopback REST, shared facade) | No live Entra; native Studio/Foundry MCP unverified |
| M17 | Multi-Agent Orchestration | **implemented** (local A2A JSON-RPC, Scenario F) | |
| M18 | Microsoft Foundry, Fabric and Custom App Extensions | **implemented** (Foundry fixture, allowlisted analytics, custom app) | Native Foundry/Fabric/SDK unverified |
| M19 | Security, Governance and Human Approval | **implemented** (local assurance layer, adversarial tests) | Does not pass M2 Copilot gate |
| M20 | Agent Testing, Evaluation and Reliability | **implemented** (golden dataset, gate, reliability probes) | Deterministic local only |
| M21 | GitHub CI/CD and Platform ALM | **implemented** (split CI, platform_alm, local release gates) | GitHub Actions not remotely evidenced unless authorised |
| M22 | Observability and Operating Model | **implemented** (local observability, operating model, dashboard extension) | Native Azure Monitor/Sentinel not deployed |
| M23 | Adoption, Business Value and Rollout | **implemented** (business value models, rollout planning, dashboard extension) | Pilot and Copilot rollout not authorized |
| M24 | Final Enterprise Case Study and Portfolio Evidence | **implemented** (portfolio assurance; local acceptance only) | Native deployment blocked |
| M25 | Azure Deployment Readiness and Preflight | **implemented** (assessment · read-only preflight) | Cloud provisioning not authorised |
| M26 | Azure Infrastructure and Secure Application Delivery | **implemented** (local validation only) | Live Entra and cloud deploy blocked (M27) |
| M27A | Native AMD64 container assurance (CI) | **tested** (authoritative CI pass) | Historical CI digest ≠ live ACR manifest unless re-recorded |
| M28A | First live foundation session | **tested** (foundation-only) | No ACR push; AcrPull recovery documented |
| M28B | Live deployment evidence consolidation (S2) | **tested** (teardown verified) | **Authenticated access unverified** — defect open for M29 |
| M29A | Cloud authentication root-cause investigation | **tested** (synthetic probes) | Confirmed F01/F04 locally; live ACA casing unverified |
| M29B | Cloud authentication remediation | **planned** | Scope recommended in M29A findings JSON |

---

## Milestone 1 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Portfolio README | `README.md` | implemented |
| AGENTS.md | `AGENTS.md` | implemented |
| Organisation profile | `docs/organisation/nova-healthcare-profile.md` | design-only / implemented as doc |
| Transformation charter | `docs/charter/transformation-charter.md` | design-only / implemented as doc |
| Business problem & objectives | `docs/charter/business-problem-and-objectives.md` | design-only / implemented as doc |
| Scope & boundaries | `docs/charter/scope-and-boundaries.md` | design-only / implemented as doc |
| Capability map | `docs/architecture/capability-map.md` | design-only / implemented as doc |
| Logical architecture | `docs/architecture/logical-architecture.md` | reference architecture |
| Context source register | `docs/governance/context-source-register.md` | implemented |
| ADRs 001–005 | `docs/architecture/decisions/` | implemented |
| Evidence register | `docs/governance/evidence-register.md` | implemented |
| Risk register | `docs/governance/risk-register.md` | implemented |
| Security policy | `docs/governance/security-policy.md` | implemented |
| Synthetic data policy | `docs/governance/synthetic-data-policy.md` | implemented |
| Documentation standards | `docs/standards/documentation-standards.md` | implemented |
| Engineering standards | `docs/standards/engineering-standards.md` | implemented |
| CONTRIBUTING / SECURITY / CHANGELOG | repo root | implemented |
| .gitignore | `.gitignore` | implemented |
| GitHub Actions CI | `.github/workflows/ci.yml` | implemented |
| Validation script | `scripts/validate-repo.sh` | implemented |

---

## Milestone 2 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Estate inventories | `assessment/data/estate/` | simulated (synthetic fixtures) |
| Maturity model and control scores | `assessment/data/maturity/` | simulated |
| Copilot readiness gaps | `assessment/data/gaps/copilot_readiness_gaps.json` | simulated |
| Business processes | `assessment/data/processes/business_processes.json` | design-only / simulated narrative |
| Value baseline | `assessment/data/baseline/value_baseline.json` | simulated baselines; ROAI not claimed |
| Assessment engine | `assessment/engine/` | implemented and tested |
| Deterministic report | `assessment/output/current_state_assessment.json` | implemented |
| Assessment narrative | `docs/assessment/current-state-assessment.md` | implemented |
| Unit tests | `tests/test_assessment_engine.py` | tested |

---

## Milestone 3 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Target enterprise architecture | `docs/architecture/target-enterprise-architecture.md` | reference architecture |
| Environment and deployment architecture | `docs/architecture/environment-deployment-architecture.md` | reference architecture |
| Transformation remediation plan | `docs/architecture/transformation-remediation-plan.md` | design-only |
| Adoption strategy | `docs/adoption/adoption-strategy.md` | design-only |
| Remediation mapping | `assessment/data/m3/remediation_plan.json` | planned (all remediated=false) |
| Adoption waves | `assessment/data/m3/adoption_waves.json` | design-only |
| Architecture components | `assessment/data/m3/architecture_components.json` | design-only / planned |
| ADR-006–014 | `docs/architecture/decisions/` | implemented |
| Traceability engine and report | `assessment/engine/traceability.py`, `assessment/output/m3_traceability_report.json` | implemented / tested |
| Traceability tests | `tests/test_traceability.py` | tested |

---

## Milestone 4 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Canonical dataset | `enterprise/output/canonical_dataset.json` | simulated |
| Manifest & checksum | `enterprise/output/manifest.json` | tested |
| Generator / validator | `enterprise/generator/`, `enterprise/validator/` | implemented |
| Schemas & SOR mapping | `enterprise/schemas/` | implemented |
| Adversarial samples | `enterprise/adversarial/invalid_records.json` | isolated test fixtures |
| Enterprise docs | `docs/enterprise/` | implemented |
| Unit tests | `tests/test_enterprise_dataset.py` | tested |

---

## Milestone 5 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Graph client & providers | `m365/graph/` | implemented · tested (mock) |
| Inventory report | `m365/output/m365_inventory_report.json` | simulated |
| Onboarding workflow | `m365/onboarding/workflow.py` | implemented |
| Licence engine | `m365/licensing/engine.py` | tested |
| Simulation state | `m365/simulation/state.py` | isolated from M4 |
| PowerShell scripts | `scripts/powershell/` | design-only / local validation |
| Tests | `tests/test_m365_graph.py` | tested |
| ADR-015 | `docs/architecture/decisions/ADR-015-mock-first-graph-automation.md` | Accepted |

---

## Milestone 6 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Identity catalogue | `entra/identity/model.py` | implemented · tested |
| Conditional Access simulator | `entra/conditional_access/engine.py` | implemented · tested |
| RBAC and PIM simulation | `entra/rbac/` | implemented |
| Agent authorisation | `entra/authorization/agent.py` | implemented · tested |
| Lifecycle workflows | `entra/lifecycle/workflow.py` | implemented · tested |
| Security scenarios | `entra/scenarios/runner.py`, `entra/data/security_scenarios.json` | tested |
| Scenario outputs | `entra/output/security_scenario_results.json` | simulated |
| Entra documentation | `docs/entra/` | implemented |
| Unit tests | `tests/test_entra_zero_trust.py` | tested |
| ADR-016 | `docs/architecture/decisions/ADR-016-simulated-entra-zero-trust.md` | Accepted |

---

## Milestone 7 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Device inventory catalogue | `intune/inventory/catalogue.py` | implemented · tested |
| Compliance engine | `intune/compliance/engine.py` | implemented · tested |
| Lifecycle workflow | `intune/lifecycle/workflow.py` | implemented · tested |
| Mock Graph Intune | `intune/graph/mock_provider.py` | implemented |
| M6 integration | `intune/integration/entra.py` | tested |
| Scenario B endpoint flow | `intune/scenarios/scenario_b.py` | tested |
| Policy fixtures | `intune/data/` | simulated |
| Evidence outputs | `intune/output/` | simulated |
| Intune documentation | `docs/intune/` | implemented |
| PowerShell report | `scripts/powershell/Get-NovaIntuneComplianceReport.ps1` | design-only / local |
| Unit tests | `tests/test_intune_endpoint.py` | tested |
| ADR-017 | `docs/architecture/decisions/ADR-017-mock-intune-endpoint-management.md` | Accepted |

---

## Milestone 8 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Incident correlation | `defender/correlation/engine.py` | implemented · tested |
| SOC authorisation | `defender/authorization.py` | implemented · tested |
| Scenario E workflow | `defender/scenarios/scenario_e.py` | tested |
| Mock Graph security | `defender/graph/mock_provider.py` | simulated |
| Purview governance engine | `purview/engine.py` | implemented · tested |
| Oversharing assessment | `sharepoint/oversharing/engine.py` | tested |
| Copilot IG readiness report | `defender/readiness/evaluator.py` | simulated |
| Security Copilot architecture | `docs/defender/security-copilot-architecture.md` | reference architecture |
| Evidence outputs | `defender/output/`, `purview/output/` | simulated |
| Unit tests | `tests/test_defender_purview.py` | tested |
| ADR-018 | `docs/architecture/decisions/ADR-018-mock-defender-purview-readiness.md` | Accepted |

---

## Milestone 9 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Integrated readiness engine | `copilot/readiness/integrated.py` | implemented · tested |
| Pilot selection engine | `copilot/pilot/selection.py` | implemented · tested |
| Use-case prioritisation | `copilot/usecases/prioritisation.py` | tested |
| ROAI / TCO illustration | `copilot/evaluation/roai.py` | design-only |
| Rollout authorization | `copilot/authorization.py` | implemented · tested |
| Capability catalogue | `copilot/data/capability_catalogue.json` | reference architecture |
| Pilot charter | `docs/copilot/pilot-charter.md` | design-only |
| Operating model | `docs/copilot/operating-model.md` | design-only |
| Evaluation framework | `docs/copilot/evaluation-framework.md` | design-only |
| Evidence outputs | `copilot/output/` | simulated |
| Unit tests | `tests/test_copilot_readiness.py` | tested |
| ADR-019 | `docs/architecture/decisions/ADR-019-gated-copilot-pilot-adoption.md` | Accepted |

---

## Milestone 10 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Workplace scenario engine | `copilot/workplace/engine.py` | implemented · tested |
| Executive KPI calculator | `copilot/workplace/kpi.py` | implemented · tested |
| Knowledge grounding | `copilot/workplace/grounding.py` | implemented · tested |
| Publication authorisation | `copilot/workplace/publication.py` | implemented · tested |
| Scenario D | `copilot/workplace/scenarios/scenario_d.py` | tested |
| Prompt catalogue | `copilot/data/prompt_catalogue.json` | reference architecture |
| Workplace fixtures | `copilot/data/workplace_fixtures.json` | simulated |
| Evaluation benchmarks | `copilot/workplace/evaluation.py` | simulated |
| Security audit | `copilot/workplace/security_audit.py` | tested |
| Documentation | `docs/copilot/workplace-productivity-scenarios.md` | implemented |
| Evidence outputs | `copilot/output/workplace_*.json` | simulated |
| Unit tests | `tests/test_workplace_copilot.py` | tested |
| ADR-020 | `docs/architecture/decisions/ADR-020-governed-workplace-productivity.md` | Accepted |

---

## Explicit non-claims

- No Microsoft 365 tenant was connected, assessed live, or modified. M2 uses synthetic fixtures only.
- No Copilot, agent, Power Platform or Dynamics 365 solution was deployed.
- No licences were purchased.
- No business benefits were measured.
- No security control was tested in a live environment.
- M6 Conditional Access, PIM and lifecycle outcomes are simulated only; `entra/output/gap_simulation_mapping.json` records `remediated_in_tenant: false`.
- M7 Intune enrolment, remediation and compliance outputs are simulated only; M4 canonical checksum is unchanged.
- M8 Defender containment, Purview enforcement and Security Copilot summaries are simulated only; M2 Copilot gate and blocker count unchanged.
- M9 pilot cohort and ROAI outputs are design-only; no authorised live Copilot participants; `realised_roai` is null.
- M10 workplace outputs are simulated drafts only; Scenario D KPIs are deterministic; live Copilot execution and publication remain blocked.
- M11 declarative agent package passes local structural checks only (`official_json_schema_validated: false`); Scenario C and evaluation benchmarks are deterministic; live agent deployment remains blocked.
- M12 Operations Concierge uses local orchestration only (`copilot_studio_executed: false`); Copilot Studio reference configuration is not an import-ready export; Dynamics 365 case creation is not executed (`dynamics_case_persisted: false`).
- M13 workflows persist to local SQLite only (`live_power_platform_executed: false`); Dataverse table contracts and Power Automate JSON are reference designs, not imported solutions; M14 consumes integration events locally (`live_dynamics_executed: false`).
- M14 operations persist to local SQLite only (`live_dynamics_executed: false`); reference Customer Service, Field Service and ERP JSON are not exported solutions.
- M15 Salesforce sync persists to local SQLite only (`live_salesforce_executed: false`); REST/Automate JSON is reference architecture; partner updates cannot mutate finance or close NOVA cases from inbound messages alone.
- M5 live Graph provider and M6 live Entra limitations remain — see respective runbooks.

---

## Milestone 11 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Permission-aware retrieval | `copilot/knowledge_agent/retrieval.py` | implemented · tested |
| Grounded response builder | `copilot/knowledge_agent/response.py` | implemented · tested |
| Scenario C | `copilot/knowledge_agent/scenario_c.py` | tested |
| Package validator | `copilot/knowledge_agent/manifest.py` | tested |
| Evaluation benchmark | `copilot/knowledge_agent/evaluation.py` | simulated |
| Deployment readiness | `copilot/knowledge_agent/deployment.py` | design-only |
| Declarative package | `copilot/agent_package/nova-policy-knowledge/` | reference architecture |
| Corpus index | `copilot/data/knowledge_corpus_index.json` | reference architecture |
| Evaluation dataset | `copilot/data/knowledge_evaluation_dataset.json` | simulated |
| Documentation | `docs/copilot/policy-knowledge-agent.md` | implemented |
| Deployment runbook | `docs/copilot/declarative-agent-deployment-runbook.md` | reference architecture |
| Evidence outputs | `copilot/output/knowledge_*.json`, `scenario_c_*.json` | simulated |
| Unit tests | `tests/test_knowledge_agent.py` | tested |
| ADR-021 | `docs/architecture/decisions/ADR-021-declarative-knowledge-agent.md` | Accepted |

---

## Milestone 12 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Orchestration engine | `copilot/operations_concierge/orchestration.py` | implemented · tested |
| Transaction authorization | `copilot/operations_concierge/authorization.py` | implemented · tested |
| Tool executor | `copilot/operations_concierge/tools/executor.py` | implemented · tested |
| Scenario B (agent entry) | `copilot/operations_concierge/scenario_b.py` | tested |
| Evaluation benchmark | `copilot/operations_concierge/evaluation.py` | simulated |
| Deployment readiness | `copilot/operations_concierge/deployment.py` | design-only |
| Studio reference validator | `copilot/operations_concierge/studio_manifest.py` | tested |
| Tool and topic catalogues | `copilot/data/operations_concierge_*.json` | reference architecture |
| Studio reference package | `copilot/studio_package/nova-operations-concierge/` | reference architecture |
| Documentation | `docs/copilot/operations-concierge.md` | implemented |
| Security and ALM | `docs/copilot/copilot-studio-security-alm.md` | reference architecture |
| Evidence outputs | `copilot/output/operations_concierge_*.json`, `scenario_b_operations_concierge.json` | simulated |
| Unit tests | `tests/test_operations_concierge.py` | tested |
| ADR-022 | `docs/architecture/decisions/ADR-022-governed-copilot-studio-orchestration.md` | Accepted |

---

## Milestone 13 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Dataverse table contracts | `power_platform/data/dataverse_table_contracts.json` | reference architecture |
| SQLite workflow store | `power_platform/store/database.py` | implemented · tested |
| Workflow execution | `power_platform/workflows/executor.py` | implemented · tested |
| Row-level authorisation mirror | `power_platform/authorization.py` | implemented · tested |
| Scenario B integration | `power_platform/scenario_b.py` | tested |
| Power Automate references | `power_platform/reference/automate/` | reference architecture |
| Power Apps designs | `power_platform/reference/power_apps/` | reference architecture |
| Documentation | `docs/power-platform/*.md` | implemented |
| Evidence outputs | `power_platform/output/*.json` | simulated |
| Unit tests | `tests/test_power_platform.py` | tested |
| ADR-023 | `docs/architecture/decisions/ADR-023-local-dataverse-workflow-simulation.md` | Accepted |

---

## Milestone 14 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Dynamics SQLite store | `dynamics365/store/database.py` | implemented · tested |
| M13 integration inbox | `dynamics365/integration/m13_inbox.py` | implemented · tested |
| Customer Service cases | `dynamics365/customer_service.py` | implemented · tested |
| Field Service work orders | `dynamics365/field_service.py` | implemented · tested |
| Inventory and procurement | `dynamics365/inventory.py`, `dynamics365/procurement.py` | implemented · tested |
| Finance controls | `dynamics365/finance.py` | implemented · tested |
| Scenario B paths A/B | `dynamics365/scenario_b.py`, `dynamics365/orchestrator.py` | tested |
| M15 outbound contracts | `dynamics365/integration/m15_contracts.py` | implemented (emit) · consumed by M15 |
| Reference configurations | `dynamics365/reference/` | reference architecture |
| Documentation | `docs/dynamics365/*.md` | implemented |
| Evidence outputs | `dynamics365/output/*.json` | simulated |
| Unit tests | `tests/test_dynamics365.py`, `tests/test_dynamics365_transaction_integrity.py` | tested |
| ADR-024 | `docs/architecture/decisions/ADR-024-local-dynamics-365-operations-simulation.md` | Accepted |

---

## Milestone 15 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Salesforce SQLite store | `salesforce/store/database.py` | implemented · tested |
| Outbound processor | `salesforce/integration/outbound_processor.py` | implemented · tested |
| Inbound processor | `salesforce/integration/inbound_processor.py` | implemented · tested |
| Provider boundary | `salesforce/provider/sqlite_provider.py`, `live_connector.py` | implemented · tested |
| Data contracts | `salesforce/data/*.json` | reference architecture |
| Partner inbound (Dynamics) | `dynamics365/partner_inbound.py` | implemented · tested |
| Scenario B extension | `salesforce/scenario_b.py` | tested |
| Scenario G | `salesforce/scenario_g.py` | tested |
| Reference configurations | `salesforce/reference/` | reference architecture |
| Documentation | `docs/salesforce/*.md` | implemented |
| Evidence outputs | `salesforce/output/*.json` | simulated |
| Unit tests | `tests/test_salesforce.py` | tested |
| ADR-025 | `docs/architecture/decisions/ADR-025-governed-salesforce-interoperability.md` | Accepted |

---

## Milestone 16 artefact checklist

| Artefact | Path | Status |
| --- | --- | --- |
| Enterprise operations facade | `integration/services/enterprise_operations.py` | implemented · tested |
| MCP stdio server | `integration/mcp/server.py` | tested (protocol client) |
| REST loopback API | `integration/rest/app.py` | tested |
| OpenAPI contract | `integration/rest/openapi.yaml` | implemented |
| Tool catalogue | `integration/data/enterprise_tool_catalogue.json` | reference architecture |
| Protocol metadata | `integration/data/protocol_metadata.json` | implemented |
| Scenario B (MCP) | `integration/scenario_b.py` | tested |
| Scenario G (REST/MCP) | `integration/scenario_g.py` | tested |
| Platform reference configs | `integration/reference/` | reference architecture |
| Documentation | `docs/integration/mcp-rest-integration-architecture.md` | implemented |
| Evidence outputs | `integration/output/*.json` | tested |
| Unit tests | `tests/test_m16_integration.py` | tested |
| ADR-026 | `docs/architecture/decisions/ADR-026-governed-mcp-rest-integration.md` | Accepted |

### M16 honesty notes

- MCP SDK **current pin** `mcp==1.30.0` (dependency remediation 2026-11-28; M16 completion recorded `1.28.1`); protocol family includes `2025-11-25` — negotiate per official MCP specification at deploy time.
- Copilot Studio and Foundry MCP references are **not** live-verified (`native_*_mcp_verified: false`).
- A2A implemented locally in M17 (`a2a-sdk==1.3.1`); native Studio/Foundry A2A **not** live-verified.
- M4 canonical checksum and M2 gate unchanged.

---

## Milestone 17 — Multi-agent orchestration (M17)

| Component | Location | Status |
| --- | --- | --- |
| A2A protocol metadata | `multi_agent/data/protocol_metadata.json` | implemented |
| Agent registry | `multi_agent/data/agent_registry.json` | implemented |
| Specialist server pool | `multi_agent/a2a/server_pool.py` | tested |
| Delegation client | `multi_agent/a2a/client_bridge.py` | tested |
| Orchestration engine | `multi_agent/orchestration/engine.py` | implemented · tested |
| SQLite task store | `multi_agent/store/database.py` | tested |
| Scenario F | `multi_agent/scenario_f.py` | tested |
| Evidence outputs | `multi_agent/output/*.json` | tested |
| Unit tests | `tests/test_m17_a2a_orchestration.py` | tested |
| ADR-027 | `docs/architecture/decisions/ADR-027-governed-a2a-multi-agent-orchestration.md` | Accepted |

### M17 honesty notes

- Official `a2a-sdk==1.3.1` JSON-RPC on loopback — **tested**; not Entra-integrated production agent mesh.
- `native_copilot_studio_a2a_verified: false`; `native_foundry_a2a_verified: false`.
- M16 read retry / mutation timeout reconciliation debt **retained** for M20.

---

## Milestone 18 — Foundry, Fabric and custom application extensions (M18)

| Component | Location | Status |
| --- | --- | --- |
| Extension decision framework | `docs/extensions/extension-decision-framework.md` | implemented |
| Model catalogue and governance | `extensions/foundry/governance.py`, `extensions/data/model_catalogue.json` | tested |
| Deterministic Foundry provider | `extensions/foundry/providers/deterministic_fixture.py` | tested |
| Fabric analytical engine | `extensions/fabric/analytical_engine.py` | tested |
| Fabric data agent | `extensions/fabric/data_agent.py` | tested |
| Custom application | `extensions/custom_app/app.py` | tested |
| Scenario D extension | `extensions/scenarios/scenario_d.py` | tested |
| Scenario F extension | `extensions/scenarios/scenario_f.py` | tested |
| Custom app scenario | `extensions/scenarios/custom_app.py` | tested |
| Evidence outputs | `extensions/output/*.json` | tested |
| Unit tests | `tests/test_m18_extensions.py`, `tests/test_m18_completion_audit.py` | tested |
| ADR-028 | `docs/architecture/decisions/ADR-028-foundry-fabric-custom-application-extensions.md` | Accepted |

### M18 honesty notes

- Deterministic model fixture only — **not** live Azure OpenAI/Foundry execution (`live_foundry_executed: false`).
- Allowlisted SQLite/canonical analytics — **not** native Fabric data agent (`native_fabric_data_agent_verified: false`).
- Loopback custom HTTP app — **not** Microsoft 365 app publication (`native_m365_app_published: false`).
- M16/M17 reliability and verification debt **retained** for M20.

---

## Milestone 19 — Security, governance and human approval (M19)

| Component | Location | Status |
| --- | --- | --- |
| Threat model | `docs/security/enterprise-threat-model.md` | implemented |
| Control catalogue | `security_assurance/data/control_catalogue.json` | implemented |
| Principal capability matrix | `security_assurance/data/principal_capability_matrix.json` | implemented |
| Human approval policy | `security_assurance/data/human_approval_policy.json` | implemented |
| Audit contract | `security_assurance/audit_contract.py` | implemented |
| Security evaluation runner | `security_assurance/scenarios/runner.py` | tested |
| Local readiness gate | `security_assurance/readiness_gate.py` | tested |
| Purview/Defender mapping | `docs/security/purview-defender-agent-governance.md` | reference architecture |
| Delegation signing lifecycle | `docs/security/delegation-signing-lifecycle.md` | design-only / tested locally |
| Outbox correction | `salesforce/outbox_correction.py` | tested |
| Evidence outputs | `security_assurance/output/*.json` | tested |
| Unit tests | `tests/test_m19_security_assurance.py`, `tests/test_m19_completion_audit.py` | tested |
| ADR-029 | `docs/architecture/decisions/ADR-029-unified-security-governance-human-approval.md` | Accepted |

### M19 honesty notes

- Local M19 gate **tested** — does not authorise Copilot rollout or production deployment.
- M2 maturity **1.15** and **26** Copilot blockers unchanged.
- M16/M17 reliability verification debt **retained** for M20 unless corrected with tests.
- Synthetic HMAC delegation — **not** Entra workload identity or production PKI.
- NHS accreditation and regulatory certification **not** claimed.

---

## Milestone 20 — Agent testing, evaluation and reliability (M20)

| Component | Location | Status |
| --- | --- | --- |
| Evaluation framework | `agent_evaluation/` | implemented · tested |
| Golden dataset | `agent_evaluation/data/golden_evaluation_dataset.json` | tested (15 cases, scenarios A–G) |
| Threshold policy | `agent_evaluation/data/evaluation_threshold_policy.json` | implemented |
| Verification debt register | `docs/governance/verification-debt-register.md` | implemented |
| Durable operation ledger | `integration/reliability/durable_operations.py` | tested |
| Mutation reconciliation | `integration/reliability/mutation_reconciliation.py` | tested |
| Analytical temporal contract | `extensions/fabric/evidence_temporal.py` | implemented |
| Microsoft platform reference | `docs/agent-evaluation/microsoft-platform-evaluation-reference.md` | reference architecture |
| Regression strategy | `docs/agent-evaluation/regression-execution-strategy.md` | implemented |
| Evidence outputs | `agent_evaluation/output/*.json` | tested |
| Unit tests | `tests/test_m20_*.py` | tested |
| ADR-030 | `docs/architecture/decisions/ADR-030-enterprise-agent-evaluation-reliability.md` | Accepted |

### M20 honesty notes

- Deterministic local evaluation only — **not** live LLM or Microsoft-hosted evaluation (`generative_model_evaluation: false`).
- M20 gate **tested** — does not authorise Copilot rollout or replace M2/M19 gates.
- M4 canonical checksum and M2 gate unchanged.
- Verification debt: M15/M16 core reliability **closed** with probes; M17 A2A mutation retry exhaustion **retained**; runtime isolation **partially closed**.

---

## Milestone 21 — GitHub CI/CD and platform ALM (M21)

| Component | Location | Status |
| --- | --- | --- |
| Platform ALM package | `platform_alm/` | implemented · tested |
| Split CI workflow | `.github/workflows/ci.yml` | implemented (YAML only; remote run not evidenced) |
| Environment contracts | `platform_alm/data/environment_contracts.json` | tested |
| Release manifest | `platform_alm/release_manifest.py` | tested |
| Delivery gates A–G | `platform_alm/gates.py` | tested |
| Delivery documentation | `docs/delivery/` | implemented |
| CODEOWNERS | `.github/CODEOWNERS` | implemented (enforcement needs GitHub admin) |
| Unit tests | `tests/test_m21_*.py` | tested |
| ADR-031 | `docs/architecture/decisions/ADR-031-secure-enterprise-cicd-platform-alm.md` | Accepted |

### M21 honesty notes

- Local software release readiness **does not** authorise native production deployment (gate G **blocked**).
- M2 Copilot gate remains **failed** with **26** blockers (gate F).
- Power Platform solution descriptors are **reference only** — not PAC-validated imports.
- GitHub Actions workflow is defined locally; **no fabricated remote workflow run results**.

---

## Milestone 22 — Observability and operating model (M22)

| Component | Location | Status |
| --- | --- | --- |
| Enterprise operations package | `enterprise_operations/` | implemented · tested |
| Telemetry contract v1 | `enterprise_operations/data/telemetry_contract_v1.json` | tested |
| Trace correlation (Scenarios B & F) | `enterprise_operations/correlation.py` | tested |
| Metrics, SLI/SLO, alerts, incidents | `enterprise_operations/*.py` | tested |
| Recovery scenarios (×6) | `enterprise_operations/recovery.py` | tested |
| Runbook catalogue | `enterprise_operations/data/runbooks.json` | implemented |
| Operations dashboard extension | `extensions/custom_app/app.py` (`/v1/operations/dashboard`) | tested |
| Operational readiness gate | `enterprise_operations/readiness_gate.py` | tested |
| Documentation | `docs/operations/` | implemented |
| Unit tests | `tests/test_m22_*.py` | tested |
| ADR-032 | `docs/architecture/decisions/ADR-032-unified-enterprise-observability-operating-model.md` | Accepted |
| ADR-033 | `docs/architecture/decisions/ADR-033-enterprise-adoption-business-value-rollout.md` | Accepted |

### M22 honesty notes

- Local operational readiness **does not** authorise Copilot rollout or native production operating posture.
- M2 Copilot gate remains **failed** with **26** blockers; independent M19/M20/M21 gates preserved.
- Native Microsoft monitoring integrations are **reference mapping only** — not configured in tenant or Azure.
- Incident coordination is a **local contract** — Dynamics 365 and Defender remain authoritative for service/security records.

---

## Milestone 23 — Adoption, business value and rollout (M23)

| Component | Location | Status |
| --- | --- | --- |
| Business transformation package | `business_transformation/` | implemented · tested |
| Business baseline catalogue | `business_transformation/baseline.py` | tested |
| Financial models (TCO, ROI, ROAI) | `business_transformation/financial.py` | tested |
| Use-case prioritisation | `business_transformation/prioritisation.py` | tested |
| Blocker traceability (26) | `business_transformation/blockers.py` | tested |
| Phased rollout plan | `business_transformation/rollout.py` | tested |
| Business transformation gate | `business_transformation/gate.py` | tested |
| Business value dashboard extension | `extensions/custom_app/app.py` (`/v1/business-value/dashboard`) | tested |
| Adoption documentation | `docs/adoption/` | implemented |
| Unit tests | `tests/test_m23_*.py` | tested |
| ADR-033 | `docs/architecture/decisions/ADR-033-enterprise-adoption-business-value-rollout.md` | Accepted |

### M23 honesty notes

- Local M23 business **design** gate may pass while **pilot** and **enterprise rollout** authorization remain **false**.
- M2 Copilot gate remains **failed** with **26** blockers; **13** organisational gaps preserved.
- ROI, ROAI and benefits are **estimates**; realised values are **null**.
- Microsoft commercial list prices are **unverified** unless explicitly cited with retrieval date.

---

## Milestone 24 — Final enterprise case study and portfolio evidence (M24)

| Component | Location | Status |
| --- | --- | --- |
| Portfolio assurance package | `portfolio_assurance/` | implemented · tested |
| Portfolio case studies and diagrams | `docs/portfolio/` | implemented |
| Evidence catalogue (machine-readable) | `portfolio_assurance/output/evidence_catalogue.json` | tested (generated) |
| Portfolio demonstration runner | `scripts/portfolio-demo.sh` | implemented |
| Flagship README | `README.md` | implemented |
| Evaluation policy isolation | `agent_evaluation/policy_paths.py`, `NOVA_EVALUATION_THRESHOLD_POLICY` | tested |
| Financial NPV reconciliation | `business_transformation/financial.py` (`npv_reconciliation`) | tested |
| Unit tests | `tests/test_m24_*.py` | tested |
| ADR-034 | `docs/architecture/decisions/ADR-034-final-portfolio-consolidation.md` | Accepted |

### M24 honesty notes

- **24/24** local milestones complete ≠ native production readiness.
- M24 gate authorises **local portfolio acceptance only**; publication and native deployment remain **blocked** without separate authorisation.
- Remote GitHub Actions execution remains **unverified** unless separately evidenced.

---

## Milestone 25 — Azure deployment readiness and preflight (M25)

| Component | Location | Status |
| --- | --- | --- |
| Azure deployment package | `azure_deployment/` | implemented · tested |
| Read-only preflight collector | `azure_deployment/preflight.py`, `scripts/azure-preflight.sh` | tested (offline when `az` unavailable) |
| Production gap register | `azure_deployment/gaps.py`, `docs/azure/production-gap-register.md` | implemented |
| Target architecture summary | `docs/azure/target-architecture.md` | reference architecture |
| FinOps cost scenarios | `azure_deployment/cost.py`, `docs/azure/cost-finops-assessment.md` | design-only estimates |
| Cloud security model | `docs/azure/cloud-deployment-security-model.md` | design-only |
| Validation / rollback plan (M27) | `docs/azure/deployment-validation-rollback-plan.md` | planned (not executed) |
| Teardown plan (M28) | `docs/azure/teardown-verification-plan.md` | tested (S2 session per M28B evidence) |
| M25–M28 roadmap | `docs/azure/m25-m28-deployment-roadmap.md` | implemented |
| Deployment preflight gate | `azure_deployment/gate.py` | tested |
| Unit tests | `tests/test_m25_*.py` | tested |
| ADR-035 | `docs/architecture/decisions/ADR-035-azure-container-deployment-scope.md` | Accepted |

### M25 honesty notes

- **M24 remains the historical completion point** of the original 24-milestone programme; M25 extends the repository without reversing portfolio gates.
- **Cloud provisioning authorised:** false · **Native production deployment authorised:** false.
- **M25 assessment completion** is distinct from **cloud provisioning readiness** (`cloud_provisioning_readiness` remains false until write validation and human authorisation).
- Azure CLI preflight may be **offline** when `az` is missing or the operator is unauthenticated; unresolved blockers must not be represented as successful live preflight.
- **Live read-only preflight** (when authenticated) establishes UK South Container Apps availability via `Microsoft.App` provider metadata; formal quota headroom remains **unverified** until M26.
- **No Azure resources** created, registered, assigned or deleted during M25.

---

## Milestone 26 — Azure infrastructure and secure application delivery (M26)

| Component | Location | Status |
| --- | --- | --- |
| Container image and runtime | `Dockerfile`, `container/runtime.py` | implemented · tested (Python smoke; Docker when available) |
| Enterprise agent UI | `extensions/custom_app/enterprise_ui.py`, extended `app.py` | implemented · tested |
| Cloud authentication | `extensions/custom_app/cloud_auth.py`, `entra_identity_mapping.json` | implemented · tested |
| Agent orchestration bridge | `extensions/custom_app/agent_bridge.py` | implemented · tested |
| Bicep modules | `infrastructure/bicep/` | implemented · compile validated when `az bicep` available |
| Deployment workflow scaffold | `.github/workflows/azure-deploy.yml` | design-only (live jobs disabled) |
| M26 assurance gate | `azure_deployment/m26_gate.py` | tested |
| ADR-036 | `docs/architecture/decisions/ADR-036-cloud-authentication-and-container-runtime.md` | Accepted |

### M26 honesty notes

- **M26 local implementation acceptance ≠ M27 cloud authorisation.**
- **Cloud provisioning authorised:** false · **Human provisioning authorisation:** false.
- **Live Entra integration:** not verified (no app registration in M26).
- **Azure write validation** and **actual cloud deployment** remain unverified.
- **Container security deployment acceptance:** true on selected **trixie** base (`m26_security_remediation_comparison.json`); zero unique CRITICAL and zero fixable HIGH/CRITICAL at last Trivy scan; thirteen residual unique HIGH without Debian fix version reported.
- **Easy Auth trust boundary:** syntactic forged `X-MS-CLIENT-PRINCIPAL` rejected in cloud fixture test locally; ACA ingress header stripping not verifiable without M27 deploy.
- **No Azure resources** created, registered, assigned or deleted during M26.

---

## Milestone 27A — Native AMD64 container assurance and engineering closure (M27A)

| Component | Location | Status |
| --- | --- | --- |
| Isolated AMD64 CI workflow | `.github/workflows/container-assurance-amd64.yml` | tested (GitHub Actions run 47486035909) |
| Validation orchestration | `scripts/ci-native-amd64-container-validation.sh` | tested |
| Authoritative evidence index | `docs/azure/m27a-authoritative-ci-evidence.md`, `azure_deployment/output/m27a_authoritative_ci_evidence.json` | tested (curated from CI artefact) |
| M27 deploy guards and ops (design) | `azure_deployment/deploy_guards.py`, `deploy_ops.py`, `docs/azure/m27-two-stage-deployment.md` | implemented · tested (unit) |

### M27A honesty notes

- **M27A CI anchor (historical):** run **47486035909** — linux/amd64 **config digest** `sha256:40b05ece…2d120c`; **not** the live registry manifest for S2.
- **Authoritative container assurance:** GitHub Actions **ubuntu-latest** (native AMD64), **not** local emulation on Apple Silicon.
- **Security deployment acceptance (M27A scan):** true on CI scan — **0** fixable unique HIGH/CRITICAL; **11** residual unique HIGH without Debian fix version at scan time.
- **M26 assurance JSON in Git** rebinding to CI is for portfolio review; merge to `main` requires human review (M27A.5 checkpoint).

---

## Milestone 28A — First live foundation session (M28A)

| Component | Location | Status |
| --- | --- | --- |
| Sanitised session evidence | `docs/azure/m28a-first-foundation-session-evidence.md` | tested |
| Ops hardening (orchestration) | M28A.5 Bicep/deploy scripts | implemented · tested |

### M28A honesty notes

- **Foundation-only** session; **no** container application and **no** ACR image push.
- Initial nested **AcrPull** failure and targeted recovery **documented** — not erased by M28B.
- Final billing reconciliation **outstanding**.

---

## Milestone 28B — Live deployment evidence consolidation (M28B)

| Component | Location | Status |
| --- | --- | --- |
| Sanitised S2 deployment evidence | `docs/azure/m28b-live-deployment-evidence.md` | tested |
| Machine-readable evidence | `azure_deployment/output/m28b_live_deployment_evidence.json` | tested |
| Authentication defect register | Embedded in M28B artefacts | tested (open defect) |

### M28B honesty notes

- **Second live session** `DEPLOY-M27-20261218-S2` (UK South): foundation, ACR publication, stage-2 ACA, teardown — **resources at zero** after verified deletion.
- **ACR registry manifest digest (immutable pin):** `sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813`; workload lineage from CI run **48990577081** / commit **eddbc97**; orchestration baseline **`feed409`**.
- **Ingress and unauthenticated rejection:** verified (**HTTP 401**); health/readiness **passed**.
- **Authenticated application access:** **not verified** — Entra account selection observed; application returned **`CLOUD_AUTHENTICATION_REQUIRED`**; root cause **unconfirmed**.
- **Not production readiness** — validation criteria **V-04**, **V-LIVE-02** and related live experience items **not satisfied**.
- **FinOps:** preliminary December spend **£0.04** against **£2.00** budget (**2%** utilisation); final billing reconciliation **outstanding**; budget **not** a hard cap.
- **No authentication implementation changes** in M28B; **no** Azure or Entra mutations during this milestone work.

---

## Milestone 29A — Cloud authentication root-cause investigation (M29A)

| Component | Location | Status |
| --- | --- | --- |
| Investigation report | `docs/azure/m29a-cloud-authentication-root-cause-investigation.md` | tested |
| Findings register (JSON) | `azure_deployment/output/m29a_auth_investigation_findings.json` | tested |
| Synthetic probes | `tests/test_m29a_cloud_auth_investigation.py` | tested (12 tests) |

### M29A honesty notes

- **Investigation only** — no production authentication code, Azure or Entra changes.
- **Primary local defect (F01):** case-sensitive `X-MS-CLIENT-PRINCIPAL` lookup → `CLOUD_AUTHENTICATION_REQUIRED` when header keys are lowercase (handler-equivalent path).
- **Primary UX defect (F04):** cloud UI session uses **fixture cookies only**; platform principal ignored for `/ui`.
- **S2 causality:** F01 + F04 **plausibly explain** M28B symptoms; ACA on-the-wire header casing **not** re-measured (teardown complete).
- **M29B GO** recommended for minimal secure remediation per findings JSON.
