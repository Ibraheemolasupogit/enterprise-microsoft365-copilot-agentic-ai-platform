# Evidence Register

**Last updated:** 2026-11-29 (M26)
**Rule:** Only record evidence that actually exists. Do not invent results.

---

## Evidence entry format

| Field | Description |
| --- | --- |
| Evidence ID | Unique ID (`EV-YYYYMMDD-##`) |
| Milestone | M1–M26 |
| Claim | What assertion the evidence supports |
| Type | doc review · script output · test report · screenshot · config export · other |
| Location | Path or link inside repo |
| Result | Factual outcome |
| Limitations | What it does *not* prove |

---

## Registered evidence

| Evidence ID | Milestone | Claim | Type | Location | Result | Limitations |
| --- | --- | --- | --- | --- | --- | --- |
| EV-20261124-01 | M1 | Repository foundation artefacts exist per charter checklist | doc review | `docs/`, root markdown files | Artefacts created for M1 scope | Does not prove cloud readiness |
| EV-20261124-02 | M1 | Repository validation checks executable | script output | `scripts/validate-repo.sh` | Local run 2026-11-26 after M6: **95 passed, 0 failed**, exit code 0 | Local/CI environment only; GitHub Actions not yet executed remotely |
| EV-20261124-03 | M1 | Basic CI workflow defined | doc review | `.github/workflows/ci.yml` | Workflow file present | Workflow may not have run on GitHub until remote exists and push occurs |
| EV-20261124-04 | M1 | Foundational ADRs accepted | doc review | `docs/architecture/decisions/` | ADR-001–005 present with Accepted status | Decisions not yet validated by implementation experience |
| EV-20261124-05 | M2 | Synthetic current-state assessment is reproducible | script output | `assessment/output/current_state_assessment.json` | Engine run: overall maturity **1.15**; Copilot readiness gate **failed**; 6 critical / 6 high / 1 medium gaps | Does not prove live-tenant compliance |
| EV-20261124-06 | M2 | Assessment engine unit tests pass | test report | `tests/test_assessment_engine.py` | `python3 -m unittest discover -s tests -v`: **24 tests, OK** (includes M3 traceability) | Local interpreter only |
| EV-20261124-07 | M3 | M3 traceability bundle validates | script output | `assessment/output/m3_traceability_report.json` | Gate still **failed**; 13 gaps mapped; 7 scenarios; blockers=26 from M2 engine | Design-only remediations |
| EV-20261124-08 | M3 | Traceability negative tests pass | test report | `tests/test_traceability.py` | Covered unmapped gaps, cycles, premature Copilot, invalid milestones | Synthetic bundle only |
| EV-20261124-09 | M4 | Enterprise dataset validates | script output | `enterprise/output/manifest.json` | Seed 42; 7 scenarios; checksum stable across regeneration | Not a live tenant export |
| EV-20261124-10 | M4 | Enterprise dataset tests pass | test report | `tests/test_enterprise_dataset.py` | Part of full unittest suite | Adversarial samples isolated |
| EV-20261124-11 | M5 | Mock Graph inventory generated | script output | `m365/output/m365_inventory_report.json` | `python3 -m m365` | Not live Graph |
| EV-20261124-12 | M5 | Scenario A dry-run plan | script output | `m365/output/onboarding_plan_example.json` | STAFF-SYN-00048; errors empty | Simulation-only execution |
| EV-20261124-13 | M5 | M5 unit tests | test report | `tests/test_m365_graph.py` | Part of full unittest suite | pwsh syntax optional |
| EV-20261126-01 | M6 | Security scenarios executable | script output | `entra/output/security_scenario_results.json` | `python3 -m entra`: **10/10** scenarios passed | Not live Entra enforcement |
| EV-20261126-02 | M6 | M6 unit and regression tests | test report | `tests/test_entra_zero_trust.py` | `python3 -m unittest discover -s tests -q`: **76 tests, OK** (suite includes M2–M6) | Simulated controls only |
| EV-20261126-03 | M6 | M4 checksum regression | test report | `tests/test_entra_zero_trust.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261126-04 | M6 | Gap mapping honest status | doc review | `entra/output/gap_simulation_mapping.json` | `live_remediation_claimed: false` | Does not close Copilot blockers |
| EV-20261126-05 | M7 | Endpoint evidence generation | script output | `intune/output/` | `python3 -m intune` writes inventory, compliance, Scenario B and lifecycle samples | Mock Graph only |
| EV-20261126-06 | M7 | M7 unit and regression tests | test report | `tests/test_intune_endpoint.py` | **16** M7 tests OK; full suite **92** tests OK (local) | Simulated Intune only |
| EV-20261126-07 | M7 | M4 checksum regression (M7) | test report | `tests/test_intune_endpoint.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261126-08 | M7 | Scenario B endpoint trace | script output | `intune/output/scenario_b_endpoint_evidence.json` | Happy path passed; escalation path produces D365 stub | Not live service desk |
| EV-20261126-09 | M8 | Defender and Purview evidence generation | script output | `defender/output/`, `purview/output/` | `python3 -m defender` writes correlation, Scenario E, oversharing and readiness JSON | Mock only |
| EV-20261126-10 | M8 | M8 unit and regression tests | test report | `tests/test_defender_purview.py` | **20** M8 tests; full suite **115** tests OK (local) | Simulated controls |
| EV-20261126-11 | M8 | M4 checksum regression (M8) | test report | `tests/test_defender_purview.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261126-12 | M8 | Copilot gate honesty | script output | `defender/output/copilot_information_security_readiness.json` | `live_copilot_gate_passed: false`; blockers=26; maturity=1.15 | Does not close M2 gate |
| EV-20261126-13 | M9 | Copilot readiness artefacts | script output | `copilot/output/` | `python3 -m copilot` writes readiness, cohort, prioritisation, ROAI JSON | Pilot design only |
| EV-20261126-14 | M9 | M9 unit and regression tests | test report | `tests/test_copilot_readiness.py` | **17** M9 tests; full suite **132** tests OK (local) | No live rollout |
| EV-20261126-15 | M9 | Authorised participants empty | script output | `copilot/output/pilot_cohort_proposal.json` | `authorised_participants: []` while gate failed | Expected |
| EV-20261126-16 | M10 | Workplace scenario artefacts | script output | `copilot/output/workplace_*.json` | `python3 -m copilot` writes six-capability samples, benchmarks, security audit | Simulated only |
| EV-20261126-17 | M10 | Scenario D executive productivity | script output | `copilot/output/scenario_d_executive_productivity.json` | `passed: true`; KPI pending PO **2400.0** GBP | Not live briefing |
| EV-20261126-18 | M10 | M10 unit and regression tests | test report | `tests/test_workplace_copilot.py` | **19** M10 tests; full suite **151** tests OK (local) | No Copilot API |
| EV-20261126-19 | M10 | M4 checksum regression (M10) | test report | `tests/test_workplace_copilot.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261126-20 | M10 | Prompt catalogue coverage | doc review | `copilot/data/prompt_catalogue.json` | **6** versioned templates (all workloads) | Not deployed to tenant |
| EV-20261126-21 | M11 | Declarative agent package structural checks | script output | `copilot/output/declarative_agent_package_validation.json` | `structural_validation_passed: true`; `official_json_schema_validated: false`; **0** actions | Not Microsoft schema validation |
| EV-20261126-22 | M11 | Scenario C policy knowledge | script output | `copilot/output/scenario_c_policy_knowledge.json` | `passed: true`; PROC-POLICY workflow | Local retrieval only |
| EV-20261126-23 | M11 | Knowledge evaluation benchmark | script output | `copilot/output/knowledge_agent_evaluation_report.json` | `all_cases_passed: true` | Not LLM evaluation |
| EV-20261126-24 | M11 | M11 unit and regression tests | test report | `tests/test_knowledge_agent.py` | M11 tests; full suite OK (local) | No Copilot API |
| EV-20261126-25 | M11 | M4 checksum regression (M11) | test report | `tests/test_knowledge_agent.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261126-26 | M11 | Live deployment denied | script output | `copilot/output/knowledge_agent_deployment_readiness.json` | `live_deployment_permitted: false` | M2 gate failed |
| EV-20261126-27 | M12 | Studio reference structural checks | script output | `copilot/output/operations_concierge_studio_validation.json` | `structural_validation_passed: true`; `official_schema_validated: false` | Not import-ready export |
| EV-20261126-28 | M12 | Scenario B operations concierge | script output | `copilot/output/scenario_b_operations_concierge.json` | `passed: true`; M14 stub emitted | Not live Dynamics |
| EV-20261126-29 | M12 | Operations evaluation benchmark | script output | `copilot/output/operations_concierge_evaluation_report.json` | `all_cases_passed: true` | Not LLM evaluation |
| EV-20261126-30 | M12 | M12 unit and regression tests | test report | `tests/test_operations_concierge.py` | Part of full unittest suite (local) | No Copilot Studio API |
| EV-20261126-31 | M12 | M4 checksum regression (M12) | test report | `tests/test_operations_concierge.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261126-32 | M12 | Live Studio publication denied | script output | `copilot/output/operations_concierge_deployment_readiness.json` | `live_copilot_studio_publication_permitted: false` | M2 gate failed |
| EV-20261126-33 | M13 | Scenario B durable workflow | script output | `power_platform/output/scenario_b_power_platform_workflow.json` | `passed: true`; correlation M7/M12/M13 | Not live Dataverse |
| EV-20261126-34 | M13 | Procurement workflow samples | script output | `power_platform/output/procurement_workflow_samples.json` | `approved_path_passed: true` | No Dynamics PO |
| EV-20261126-35 | M13 | M13 unit and persistence tests | test report | `tests/test_power_platform.py` | SQLite restart, authz, approval integrity | No Power Automate API |
| EV-20261126-36 | M13 | Dataverse reference contracts | script output | `power_platform/output/dataverse_table_contracts_manifest.json` | `live_dataverse_tables_created: false` | Reference only |
| EV-20261126-37 | M14 | Scenario B dynamics operations | script output | `dynamics365/output/scenario_b_dynamics365_operations.json` | `passed: true`; paths A/B | Not live Dynamics |
| EV-20261126-38 | M14 | M14 transaction integrity | test report | `tests/test_dynamics365_transaction_integrity.py` | Concurrency, rollback, invoice match | No Dynamics API |
| EV-20261126-39 | M14 | M13 inbox idempotency | code review | `dynamics365/integration/m13_inbox.py` | `mark_integration_event_persisted` paired | Synthetic events only |
| EV-20261126-40 | M15 | Scenario B Salesforce interoperability | script output | `salesforce/output/scenario_b_salesforce_interoperability.json` | `passed: true`; M14 correlation retained | Not live Salesforce |
| EV-20261126-41 | M15 | Scenario G partner coordination | script output | `salesforce/output/scenario_g_partner_coordination.json` | `passed: true`; duplicate and authz paths | Not live Salesforce |
| EV-20261126-42 | M15 | M15 unit and regression tests | test report | `tests/test_salesforce.py` | Scenarios, ack failure drill, M4 checksum | No Salesforce API |
| EV-20261126-43 | M15 | Runtime DB hygiene | validation script | `scripts/validate-repo.sh` | `dynamics_store.db` untracked; `.gitignore` updated | Stores rebuilt locally |
| EV-20261126-44 | M15 | Security and integration-reliability audit | test report | `tests/test_m15_completion_audit.py` | 15 audit tests; mapping allowlist hardening | No live Salesforce |
| EV-20261126-45 | M15 | Retry, quarantine and redrive correction | test report | `tests/test_m15_reliability_correction.py` | 9 reliability tests; bounded backoff | No external scheduler |
| EV-20261126-46 | M16 | MCP protocol execution | test report | `tests/test_m16_integration.py` | initialize, list_tools, call_tool via stdio client | SDK mcp==1.28.1 |
| EV-20261126-47 | M16 | Scenario B MCP integration | script output | `integration/output/scenario_b_mcp_integration.json` | `passed: true`; M13 workflow link | Not cloud MCP host |
| EV-20261126-48 | M16 | Scenario G partner coordination | script output | `integration/output/scenario_g_mcp_integration.json` | `passed: true`; cross-partner denial | Dynamics system of record |
| EV-20261126-49 | M16 | REST and security evaluation | script output | `integration/output/integration_security_evaluation.json` | Adapter control list | Loopback only |
| EV-20261126-50 | M16 | Tool catalogue manifest | script output | `integration/output/enterprise_tool_catalogue_manifest.json` | 12 governed tools | Synthetic data |
| EV-20261126-51 | M16 | Security and protocol completion audit | test report | `tests/test_m16_completion_audit.py` | 22 audit tests; negotiated MCP protocol captured | Stdio approval state isolated per process |
| EV-20261126-52 | M16 | Durable stdio transaction correction | test report | `tests/test_m16_correction.py`; `integration/output/scenario_b_mcp_stdio_transaction_evidence.json` | M13 SQLite approvals; stdio Scenario B; REST human approve | Not production Entra |
| EV-20261126-53 | M17 | A2A protocol execution | test report | `tests/test_m17_a2a_orchestration.py` | Agent Card discovery; JSON-RPC delegation; 11 tests OK | a2a-sdk==1.3.1 |
| EV-20261126-54 | M17 | Scenario F multi-agent operations | script output | `multi_agent/output/scenario_f_multi_agent_operations.json` | `passed: true`; A2A-to-MCP path | Synthetic operators |
| EV-20261126-55 | M17 | Orchestration security evaluation | script output | `multi_agent/output/orchestration_security_evaluation.json` | Delegation denial; envelope controls | Loopback only |
| EV-20261126-56 | M17 | Agent registry manifest | script output | `multi_agent/output/agent_registry_manifest.json` | Seven agents; capability contracts | Not production registry |
| EV-20261126-57 | M18 | Scenario D executive intelligence extension | script output | `extensions/output/scenario_d_executive_operational_intelligence.json` | `passed: true`; analytical + Foundry synthesis | Not live Fabric/Foundry |
| EV-20261126-58 | M18 | Scenario F specialist intelligence extension | script output | `extensions/output/scenario_f_specialist_intelligence_extension.json` | `passed: true`; A2A preserved | Not live Foundry |
| EV-20261126-59 | M18 | Custom application governed access | script output | `extensions/output/custom_app_governed_access.json` | Authorised 200; unauthorised 403 | Loopback HTTP only |
| EV-20261126-60 | M18 | M18 extension test suite | test report | `tests/test_m18_extensions.py` | Model, analytical, scenario tests | No external LLM APIs |
| EV-20261126-61 | M18 | M18 completion audit | test report | `tests/test_m18_completion_audit.py` | Baseline gates; R-27 present | Synthetic fixtures |
| EV-20261127-62 | M18 | M18 targeted completion audit | test report | `tests/test_m18_targeted_audit.py`; `extensions/output/m18_targeted_audit_report.json` | Metric cross-check; grounding; UI; approval bypass; Scenario F path | No native Fabric/Foundry |
| EV-20261127-63 | M19 | Security evaluation suite | test report | `tests/test_m19_security_assurance.py`; `security_assurance/output/security_evaluation_report.json` | Scenarios B,C,E,F,G; delegation; approval; partner correction | Local synthetic assurance |
| EV-20261127-64 | M19 | Local security readiness assessment | script output | `security_assurance/output/local_security_readiness_assessment.json` | Gate criteria; M2 gate unchanged | Not production authorisation |
| EV-20261127-65 | M19 | M19 completion audit | test report | `tests/test_m19_completion_audit.py` | Baseline gates; R-28 present; posture honesty | Synthetic fixtures |
| EV-20261127-66 | M19 | M19 targeted security completion audit | test report | `tests/test_m19_targeted_audit.py` | Intune isolation; gate failure cases; browser CSRF; forged approval counts | Order audit via `NOVA_M19_ORDER_AUDIT=1` |
| EV-20261127-67 | M20 | Golden evaluation dataset and gate | script output | `agent_evaluation/output/evaluation_readiness_gate.json` | 15 synthetic cases; gate `evaluation_gate_passed: true` | Deterministic local only |
| EV-20261127-68 | M20 | Reliability verification probes | script output | `agent_evaluation/output/reliability_fault_matrix.json` | M16 read retry, mutation reconciliation probes | No live MCP tenant |
| EV-20261127-69 | M20 | Verification debt closure register | register | `agent_evaluation/output/verification_debt_closure_register.json` | Closed/partial/retained counts honest | Not all debt closed |
| EV-20261127-70 | M20 | M20 unit and regression tests | test report | `tests/test_m20_*.py` | **427** tests OK (2 skipped) (local) | Superseded count: see M21 regression |
| EV-20261128-72 | M21 | Split GitHub Actions CI workflow | configuration | `.github/workflows/ci.yml` | Three jobs: integrity, regression, delivery gates | Remote run not evidenced |
| EV-20261128-73 | M21 | Platform ALM release readiness | script output | `platform_alm/output/release_readiness_assessment.json` | Gates A–E local; F failed; G blocked | Not production authorisation |
| EV-20261128-74 | M21 | M21 unit and full regression | test report | `tests/test_m21_*.py`, `unittest discover` | **468** tests OK (**2** skipped) (local) | Includes M20/M21 fixes |
| EV-20261128-75 | M21 | Release manifest integrity | script output | `platform_alm/output/release_manifest.json` | Checksums for canonical artefacts | Working-tree dirty flag when applicable |
| EV-20261128-76 | M22 | Distributed trace evidence (Scenarios B & F) | script output | `enterprise_operations/output/distributed_trace_evidence.json` | Correlation IDs; transport vs conceptual spans | Local execution only |
| EV-20261128-77 | M22 | Operational readiness assessment | script output | `enterprise_operations/output/operational_readiness_assessment.json` | Independent M22 gate; M2/M19/M20/M21 preserved | Not Copilot rollout authorisation |
| EV-20261128-78 | M22 | M22 unit and full regression | test report | `tests/test_m22_*.py`, `unittest discover` | **520** tests OK (**2** skipped) (local) | Includes M22 targeted completion audit |
| EV-20261128-79 | M23 | Business transformation gate | script output | `business_transformation/output/business_transformation_gate.json` | Design gate; pilot/rollout **not** authorized | Estimates only |
| EV-20261128-80 | M23 | Financial model bundle | script output | `business_transformation/output/financial_model.json` | TCO/ROI/ROAI; realised null | No fabricated returns |
| EV-20261128-81 | M23 | 26-blocker traceability | script output | `business_transformation/output/blocker_traceability.json` | **26** blockers; **13** gaps | Not native closure |
| EV-20261128-82 | M23 | M23 unit and regression | test report | `tests/test_m23_*.py` | M23 tests; full suite (local) | No live pilot data |
| EV-20261127-71 | M20 | M4 checksum regression (M20) | test report | `tests/test_m20_completion_audit.py` | Body checksum `e3ba589f…662e4c` unchanged | Generator seed 42 |
| EV-20261128-01 | M24 | Final portfolio assurance gate | script output | `portfolio_assurance/output/portfolio_assurance_gate.json` | Local gate outcome with failure reasons | Does not authorise native deployment or publication |
| EV-20261128-02 | M24 | Machine-readable evidence catalogue | script output | `portfolio_assurance/output/evidence_catalogue.json` | Capability-to-evidence index | File presence ≠ live integration proof |
| EV-20261128-03 | M24 | Claims-to-evidence matrix | script output | `portfolio_assurance/output/claims_to_evidence_matrix.json` | Quantitative README/executive claims traced | Estimates remain estimates |
| EV-20261128-M25-01 | M25 | Deployment preflight gate (fail-closed authorisation) | script output | `azure_deployment/output/deployment_preflight_gate.json` | Local M25 assessment gate; cloud provisioning **false** | Does not prove live Azure preflight when CLI/auth blocked |
| EV-20261128-M25-02 | M25 | Sanitised subscription preflight evidence | script output | `azure_deployment/output/sanitised_preflight_evidence.json` | Read-only collector; identifiers sanitised | Offline when `az` unavailable |
| EV-20261128-M25-03 | M25 | M25 unit and authorisation tests | test report | `tests/test_m25_preflight.py`, `tests/test_m25_completion_audit.py` | Preflight read-only and authorisation checks | No cloud resources touched |
| EV-20261128-M25-04 | M25 | Live Azure CLI read-only preflight | script output | `azure_deployment/output/sanitised_preflight_evidence.json` | CLI **2.93.0**; subscription **Enabled**; UK South Container Apps in provider metadata | Does not authorise provisioning; identifiers sanitised |
| EV-20261129-M26-01 | M26 | M26 local implementation assurance gate | script output | `azure_deployment/output/m26_assurance_gate.json` | Bicep compile OK (Bicep **0.49.2**); Python runtime smoke; cloud fixture rejection | No live Entra; no Azure write; Docker build not run (daemon unavailable) |
| EV-20261129-M26-02 | M26 | M26 unit tests | test report | `tests/test_m26_*.py` | M26 tests OK; full suite **591** tests, **OK** (after M18 UI lineage string) | Long-running local suite (~8 min) |
| EV-20261129-M26-03 | M26 | Gitleaks repository scan | script output | local `gitleaks detect` | **Exit 0**; no leaks | Scope: workspace scan |
| EV-20261129-M26-04 | M26 | Trivy Dockerfile misconfiguration scan | script output | `Dockerfile` | **0** HIGH/CRITICAL misconfigurations reported | Not a full image CVE scan (image not built) |
| EV-20261129-M26-05 | M26 | Container build and runtime assurance (linux/amd64) | script output | `azure_deployment/output/m26_container_runtime_evidence.json` | Hardened Trixie image `sha256:7b5c6173…` (local config ID); A2A+MCP; idempotency probe; forged Easy Auth 401 on cloud mode; registry digest pinned separately at ACR push | Local loopback; Easy Auth ingress not verifiable locally (M27E) |
| EV-20261129-M27A1-01 | M27A.1 | Two-stage Bicep and deployment guard implementation | design + tests | `infrastructure/bicep/stage1-foundation.bicep`, `stage2-application.bicep`, `azure_deployment/deploy_guards.py` | Easy Auth, AcrPull, signing secret injection **implemented**; **not** live-provisioned | Expenditure and Entra demonstration identities still required |
| EV-20261205-M27A3-01 | M27A.3 | Native AMD64 container assurance (authoritative CI) | GitHub Actions artefact + curated JSON | Run [47486035909](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/47486035909); `azure_deployment/output/m27a_authoritative_ci_evidence.json`; ZIP digest `ceb4d49d…b2ba5a` (verified off-repo) | Image `sha256:40b05ece…2d120c`; runtime assurance **passed**; Trivy/pip-audit exit **0**; regression **609**/**613** pass (**4** skipped) | Image not retained on registry; not M27B deploy |
| EV-20261205-M27A3-02 | M27A.3 | Failed native AMD64 assurance (historical) | GitHub Actions artefact | Run [47485216614](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/47485216614); `m27a_failed_ci_assurance_summary.json` | Runtime assurance failed after clean scans; fixed in `068408d` | Superseded by EV-20261205-M27A3-01 |
| EV-20261212-M27A5-01 | M27A.5 | Curated CI evidence consolidation | documentation | `docs/azure/m27a-authoritative-ci-evidence.md`; rebound `m26_*` output JSON | Committed mirrors bound to run 47486035909; raw scanner dumps not in Git | Human review before main merge |
| EV-20261212-M28A-01 | M28A | First live foundation session (sanitised) | documentation | `docs/azure/m28a-first-foundation-session-evidence.md` | Foundation-only UK South session; AcrPull recovery; no ACR push; no app ingress | Preliminary spend £0.01; final billing outstanding |
| EV-20261219-M28B-01 | M28B | Second live deployment session S2 (sanitised) | documentation + curated JSON | `docs/azure/m28b-live-deployment-evidence.md`; `azure_deployment/output/m28b_live_deployment_evidence.json` | `DEPLOY-M27-20261218-S2`; ACR manifest `sha256:a626be90…43d813`; teardown verified; **authenticated access not verified** | Open auth defect `CLOUD_AUTHENTICATION_REQUIRED`; not production readiness |
| EV-20261219-M29A-01 | M29A | Cloud authentication root-cause investigation | documentation + synthetic probes | `docs/azure/m29a-cloud-authentication-root-cause-investigation.md`; `azure_deployment/output/m29a_auth_investigation_findings.json`; `tests/test_m29a_cloud_auth_investigation.py` | **F01** header casing defect confirmed locally; **F04** UI fixture gap; eddbc97 parity | Not live Azure evidence; remediation deferred to M29B |
| EV-20261129-M26-06 | M26 | Container security scans and base-image evaluation | script output | `m26_security_scan_summary.json`, `m26_security_remediation_comparison.json`, `m26_vulnerability_triage.json`, `m26_residual_security_risk.json` | Bookworm hardening: 2 unique CRITICAL; **trixie selected**: 0 unique CRITICAL / 13 unique HIGH (0 fixable); `security_deployment_accepted`: true | Debian tracker consulted for CVE-2023-45853 and CVE-2025-7458 |
| EV-20261129-M26-07 | M26 | Gitleaks full history | script output | `gitleaks detect --all` | Exit 0; 22 commits | Not a substitute for secret rotation |

---

## Pending evidence (not yet claimable)

| Topic | Why pending |
| --- | --- |
| Live tenant assessment findings | M2 fixtures are assumed_synthetic, not Graph exports |
| Copilot pilot outcomes (measured) | M10 scenarios simulated; `realised_roai` null; live pilot not started |
| Native Microsoft agent evaluation / LLM-as-judge | M20 local deterministic only; no hosted evaluation |
| Business value uplift (realised) | M23 models estimate only; `realised_roi` and `realised_roai` null |

| EV-20261128-06 | Post-M24 | MCP SDK dependency remediation | audit report | `integration/requirements-mcp.txt`; pip-audit 2.10.1 | Pin `mcp==1.30.0`; five CVEs cleared on audited manifests | M16 execution evidence (EV-20261126-46) remains **1.28.1** at completion |

---

## Evidence hygiene

- Prefer storing evidence under future `evidence/` only when artefacts are non-sensitive.
- Redact secrets from any future exports.
- Mark simulated runs as **simulated** in the Result column.
