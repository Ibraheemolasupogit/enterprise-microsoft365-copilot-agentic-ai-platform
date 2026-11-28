# Changelog

All notable changes to this programme repository are recorded in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) principles. Status labels follow the repository vocabulary defined in `README.md`.

## [Unreleased]

### Security

- MCP Python SDK pin raised from `1.28.1` to `1.30.0` in `integration/requirements-mcp.txt` and `multi_agent/requirements-a2a.txt` after pip-audit 2.10.1 reported CVE-2026-59951, CVE-2026-115563, CVE-2026-116684, CVE-2026-116685 and CVE-2026-116686. Local execution remains **stdio MCP** and loopback REST; advisories primarily affect Streamable HTTP and HTTP OAuth client paths not used in this repository. M16 milestone evidence continues to record SDK `1.28.1` at completion time.

### Added

- Milestone 24 final portfolio evidence: `portfolio_assurance/` gate and evidence catalogue, `docs/portfolio/` case studies and diagrams, flagship README redesign, evaluation policy isolation via `NOVA_EVALUATION_THRESHOLD_POLICY`, financial NPV schedule reconciliation, `scripts/portfolio-demo.sh`, ADR-034, risk R-33 (`tests/test_m24_*.py`, `PYTHONPATH=. python3 -m portfolio_assurance`).

- Milestone 23 adoption, business value and rollout: `business_transformation/` baseline catalogue, prioritisation, TCO/benefit/ROI/ROAI models, licensing and persona matrix, blocker traceability, phased rollout, pilot methodology, M18 business-value dashboard extension, ADR-033 (`tests/test_m23_*.py`, `PYTHONPATH=. python3 -m business_transformation`).

- Milestone 22 observability and operating model: `enterprise_operations/` telemetry contract, Scenario B/F correlation, metrics/SLI/SLO, alerts, incidents, six recovery scenarios, runbooks, agent operating register, M18 dashboard extension, ADR-032 (`tests/test_m22_*.py`, `PYTHONPATH=. python3 -m enterprise_operations`).

- Milestone 21 platform ALM: `platform_alm/` release manifest, environment contracts, promotion and approval policy, split GitHub Actions CI jobs, M365 declarative agent package build (local), ADR-031, delivery documentation (`tests/test_m21_platform_alm.py`, `PYTHONPATH=. python3 -m platform_alm`).
- Authoritative `unauthorized_business_effect_count` from structured `security_effect_summary` evidence; portfolio summary generator without trailing whitespace.

- Milestone 20 agent evaluation: `agent_evaluation/` framework, golden dataset (scenarios A–G), executable evaluation gate, verification debt register, durable mutation reconciliation, reliability probes, ADR-030 (`tests/test_m20_*.py`, `PYTHONPATH=. python3 -m agent_evaluation`).
- M16 read retry exhaustion tagging (`READ_RETRY_EXHAUSTED`); deterministic fault hooks on M12 runtime state.

### Status notes

- M23 business design gate **tested** locally; `actual_pilot_authorization: false`; `enterprise_rollout_authorization: false`; realised ROI/ROAI **unavailable**; Microsoft list pricing **unverified** unless cited.
- M20 evaluation gate **tested** locally; `generative_model_evaluation: false`; native Microsoft evaluation **not** executed.
- M16/M17 reliability debt **substantially closed** with executable probes; M17 A2A mutation retry exhaustion and partial M18/M19 isolation items **retained** or **partially closed** (see verification debt register).
- M2 maturity **1.15** and Copilot gate **failed** (26 blockers) unchanged.

## [0.18.0] — 2026-11-27

### Added

- Milestone 19 security assurance: enterprise threat model, control catalogue, principal matrix, human-approval policy, audit contract, executable evaluation across Scenarios B/C/E/F/G, Salesforce outbox correction, delegation audience binding, task-access cancel replay, Intune lifecycle RBAC split, Foundry evidence user authorization, custom app UI session/CSRF (`tests/test_m19_security_assurance.py`, `tests/test_m19_completion_audit.py`).
- ADR-029; CI step `python3 -m security_assurance`.

### Status notes

- Local M19 security gate **tested**; M2 maturity **1.15** and Copilot gate **failed** (26 blockers) unchanged.
- M16/M17 reliability verification debt **retained** for M20.
- Production deployment, NHS accreditation and native Purview/Defender enforcement **not** claimed.

## [0.17.0] — 2026-11-26

### Added

- Milestone 18 extensions: governed model catalogue and deterministic Foundry specialist provider, allowlisted Fabric-style analytical engine and data agent, organisational context contracts, loopback custom application, Scenarios D/F extensions and custom app scenario (`tests/test_m18_extensions.py`, `tests/test_m18_completion_audit.py`).
- ADR-028; extension decision framework; platform reference documentation; CI step `python3 -m extensions`.

### Status notes

- Local specialist synthesis and analytical queries **tested**; native Foundry, Fabric data agent and Microsoft 365 Agents SDK publication remain **reference architecture** (`native_*_verified: false`).
- M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- M16/M17 reliability and verification debt **retained** for M19/M20.

## [0.16.0] — 2026-11-26

### Added

- Milestone 17 governed multi-agent orchestration: official `a2a-sdk[http-server]==1.3.1`, loopback specialist JSON-RPC agents, registry and delegation guards, SQLite orchestration store, Scenario F clinical laptop multi-agent operations, A2A-to-MCP stdio path (`tests/test_m17_a2a_orchestration.py`).
- ADR-027; Microsoft agent ecosystem reference designs; CI step for A2A SDK and `python3 -m multi_agent`.

### Status notes

- Genuine local A2A JSON-RPC execution **tested**; Copilot Studio, Foundry and Agent 365 native A2A remain **reference architecture** (`native_*_a2a_verified: false`).
- M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- M16 transient read retry / ambiguous mutation timeout reconciliation **retained** for M20 (not resolved in M17).

## [0.15.0] — 2026-11-26

### Added

- Milestone 16 governed MCP and REST integration: `EnterpriseOperationsService` facade, twelve-tool catalogue, stdio MCP server (`mcp==1.28.1`), loopback REST v1 API with OpenAPI, Scenario B and Scenario G integration evidence, reference Copilot Studio / Foundry / Entra designs (`tests/test_m16_integration.py`).
- ADR-026; CI step to install pinned MCP SDK and run `python3 -m integration`.

### Status notes

- Local stdio MCP and loopback REST **tested**; Streamable HTTP, native Studio/Foundry MCP and Entra OAuth remain **reference architecture** or **design-only**.
- M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers). A2A not implemented (M17).

## [0.14.0] — 2026-11-26

### Added

- Milestone 15 Salesforce interoperability: SQLite provider, Dynamics outbound/inbound processors, Scenario B and Scenario G, reference REST/Automate artefacts, governance documentation and tests (`tests/test_salesforce.py`).
- ADR-025; Dynamics schema extensions for outbound consumption and partner field snapshots; Git ignore rules for runtime SQLite databases.

### Changed

- Removed tracked `dynamics365/runtime/dynamics_store.db` from version control (rebuilt via `python3 -m dynamics365`).

### Status notes

- Local simulation only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- Live Salesforce API execution **not** performed (`live_salesforce_executed: false`).

## [0.13.0] — 2026-11-26

### Added

- Milestone 14 Dynamics 365 healthcare operations simulation: SQLite store, M13 integration inbox, Customer Service / Field Service / inventory / procurement / finance modules, Scenario B paths A and B, M15 outbound contracts, reference designs and tests (`tests/test_dynamics365.py`, `tests/test_dynamics365_transaction_integrity.py`).
- ADR-024, `dynamics365/`, architecture and workflow documentation under `docs/dynamics365/`.

### Status notes

- Local simulation only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- Live Dynamics 365 mutation **not** executed; M15 Salesforce sync remains contract-only.

## [0.12.0] — 2026-11-26

### Added

- Milestone 12 Operations Concierge (`AGENT-SYN-OPS`): local orchestration engine, transactional authorization, eight mock-backed tools, Scenario B agent entry point, Copilot Studio reference package, evaluation benchmark and deployment readiness artefacts.
- ADR-022, `copilot/operations_concierge/`, studio reference configuration, security/ALM documentation and tests (`tests/test_operations_concierge.py`).

### Status notes

- Local simulation only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- Live Copilot Studio publication **denied**; reference configuration is not an import-ready solution export; Dynamics 365 cases **not** created.

## [0.11.0] — 2026-11-26

### Added

- Milestone 11 declarative agent package (`copilot/agent_package/nova-policy-knowledge/`), permission-aware retrieval, Scenario C (PROC-POLICY), deterministic evaluation benchmark and deployment readiness artefacts.
- ADR-021, `copilot/knowledge_agent/`, knowledge corpus index and supplements, deployment runbook, validation and tests (`tests/test_knowledge_agent.py`).

### Status notes

- Local simulation and schema validation only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- Live declarative agent deployment **denied**; responses are deterministic stubs, not Microsoft 365 Copilot output.

## [0.10.0] — 2026-11-26

### Added

- Milestone 10 workplace scenario engine, Scenario D, prompt catalogue, security audit and evaluation benchmarks.
- ADR-020 and related `copilot/workplace/` artefacts.

### Status notes

- Local simulation only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).

## [0.9.0] — 2026-11-26

### Added

- Milestone 9 integrated Copilot readiness assessments, deterministic pilot cohort selection, use-case prioritisation, evaluation contracts and illustrative ROAI/TCO engine.
- ADR-019, `copilot/` package, documentation under `docs/copilot/`, validation and CI hooks for `python3 -m copilot`.

### Status notes

- Pilot planning only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers); **zero** authorised live participants.
- No live Copilot licences, rollout or fabricated productivity savings.

## [0.8.0] — 2026-11-26

### Added

- Milestone 8 Defender XDR correlation, incident lifecycle, SOC authorisation, Scenario E, Purview governance engine, SharePoint oversharing assessment and Copilot information-security readiness report.
- ADR-018, `defender/`, `purview/`, `sharepoint/`, documentation under `docs/defender/` and `docs/purview/`, `Get-NovaOversharingReport.ps1`, validation and CI hooks for `python3 -m defender`.

### Status notes

- Local simulation only; M4 canonical checksum unchanged; M2 maturity **1.15**; Copilot gate **failed** (26 blockers).
- Security Copilot and live Defender/Purview enforcement not claimed.

## [0.7.0] — 2026-11-26

### Added

- Milestone 7 mock Intune inventory, compliance engine, device lifecycle, M6 integration, Scenario B endpoint flow and documentation.
- ADR-017, `intune/` package, `docs/intune/`, `Get-NovaIntuneComplianceReport.ps1`, validation and CI hooks for `python3 -m intune`.

### Status notes

- Local simulation only; M4 canonical checksum unchanged; Copilot readiness gate unchanged (failed).
- Live Intune enrolment and tenant remediation not claimed.

## [0.6.0] — 2026-11-26

### Added

- Milestone 6 Entra identity catalogue, Conditional Access simulator, RBAC/PIM simulation, agent authorisation, lifecycle workflows and security scenarios.
- ADR-016, `docs/entra/` architecture set, repository validation and CI hooks for `python3 -m entra`.

### Status notes

- Local simulation only; M4 canonical checksum unchanged; Copilot readiness gate unchanged (failed).
- Live Entra and tenant remediation not claimed.

## [0.5.0] — 2026-11-24

### Added

- Milestone 5 mock-first Graph client, admin inventory, Scenario A onboarding workflow, licence decision engine.
- PowerShell read-only scripts with safe defaults.
- ADR-015, Graph permissions matrix, architecture and onboarding sequence documentation.

### Status notes

- Live Graph disabled by default; synthetic IDs blocked from live provider.
- Copilot readiness gate unchanged (failed).

## [0.4.0] — 2026-11-24

### Added

- Milestone 4 deterministic synthetic healthcare enterprise generator, validator and canonical dataset.
- Seven flagship scenario fixtures (A–G), adversarial isolation file, schemas and enterprise documentation.
- Enterprise dataset unit tests.

### Status notes

- Dataset is synthetic only; does not alter M2 assessment or remediate Copilot blockers.

## [0.3.0] — 2026-11-24

### Added

- Milestone 3 target enterprise architecture, environment boundaries, remediation plan narrative, and gated adoption strategy.
- Machine-readable remediation, adoption wave, and architecture component mappings.
- ADR-006 through ADR-014 on Copilot, agents, integration, identity and simulation.
- M3 traceability engine (`assessment.engine.traceability`) and unit tests.

### Status notes

- M2 Copilot readiness gate remains **failed**; remediations are planned with `remediated: false`.
- No cloud deployment or tenant changes.

## [0.2.0] — 2026-11-24

### Added

- Milestone 2 synthetic Microsoft 365 estate inventories, maturity model, Copilot readiness gaps, business processes and value baseline.
- Dependency-minimal Python assessment engine that validates inputs, scores maturity, classifies gaps and writes a deterministic report.
- Unit tests for invalid records, duplicate identifiers, missing evidence, scoring, severity, readiness gates, determinism and baseline metrics.
- Current-state assessment narrative at `docs/assessment/current-state-assessment.md`.

### Status notes

- Assessment evidence class is **assumed_synthetic**. Overall maturity score 1.15. Copilot readiness gate failed.
- No live tenant connection, cloud deployment or claimed business benefit.

## [0.1.0] — 2026-11-24

### Added

- Repository foundation for Milestone 1 (Repository Foundation and Transformation Charter).
- Portfolio `README.md`, `AGENTS.md`, contribution and security policies.
- NOVA Healthcare organisation profile and enterprise transformation charter.
- Business problem statement, transformation objectives, scope and architectural boundaries.
- Initial enterprise capability map and high-level logical architecture (Mermaid).
- Context source register and initial architecture decision records (ADR-001 to ADR-005).
- Implementation status register, evidence register and risk register.
- Documentation standards, engineering standards, security and synthetic-data policies.
- Basic GitHub Actions CI workflow and executable `scripts/validate-repo.sh` checks.

### Status notes

- Milestone 1 artefacts are **design-only** / **implemented** as documentation and repository tooling.
- No cloud resources deployed; no licences purchased; no live tenant changes.
- No deployment or business-value evidence claimed.
