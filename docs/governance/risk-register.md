# Initial Risk Register

**Last updated:** 2026-11-29 (M26)
**Status:** implemented (register); risk treatments largely design-only
**Scoring:** Impact × Likelihood on a 1–5 scale; Score = Impact × Likelihood

| Rating | Score |
| --- | --- |
| Low | 1–6 |
| Medium | 7–12 |
| High | 13–19 |
| Critical | 20–25 |

---

## Active risks

| ID | Risk | Impact | Likelihood | Score | Rating | Mitigation | Owner (persona) | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-01 | Premature Copilot enablement before Purview/DLP readiness | 5 | 3 | 15 | High | Milestone sequencing M8→M9; IG gate in charter | P-IG-01 | Open |
| R-02 | Agent sprawl without evaluation or ownership | 4 | 4 | 16 | High | Capability map + M19/M20 controls; ADR-005 scope discipline | P-ARC-01 | Open |
| R-03 | Accidental commit of secrets or real PHI/PII | 5 | 2 | 10 | Medium | `.gitignore`, SECURITY.md, synthetic-data policy, validation heuristics | P-ADM-01 | Open |
| R-04 | Fabricated evidence undermining portfolio trust | 4 | 3 | 12 | Medium | ADR-002; AGENTS.md refusal rules; evidence register discipline | P-ARC-01 | Open |
| R-05 | Scope creep across 24 milestones | 3 | 4 | 12 | Medium | Charter boundaries; milestone-only delivery (ADR-005) | P-ARC-01 | Open |
| R-06 | Unapproved cloud spend / licence purchase | 3 | 2 | 6 | Low | Explicit approval constraint in AGENTS.md and charter | P-ADM-01 | Open |
| R-07 | Product capability drift vs documentation assumptions | 3 | 3 | 9 | Medium | Context source register; validate against official docs at build time | P-ARC-01 | Open |
| R-08 | Over-integration with clinical EPR beyond safety boundary | 5 | 2 | 10 | Medium | Scope exclusions; no clinical record write ambition | P-IG-01 | Open |
| R-09 | Salesforce dual-CRM confusion for staff | 3 | 3 | 9 | Medium | Interoperability-only boundary (ADR-001) | P-ARC-01 | Open |
| R-10 | CI not exercised until remote repository exists | 2 | 4 | 8 | Medium | Local `validate-repo.sh` mandatory; document limitation in evidence register | P-ADM-01 | Open |
| R-11 | British English / terminology inconsistency | 1 | 3 | 3 | Low | ADR-004; documentation standards | P-ARC-01 | Open |
| R-12 | Human approval gaps for high-impact agent actions | 5 | 3 | 15 | High | Design pattern in logical architecture; implement in M19 | P-SEC-01 | Open |
| R-13 | Synthetic M2 scores mistaken for a live audit | 4 | 3 | 12 | Medium | Disclaimer on every fixture and report; status labels; gate explicitly failed | P-ARC-01 | Open |
| R-14 | M3 target architecture perceived as implemented controls | 4 | 3 | 12 | Medium | All remediations remediated=false; traceability report states gate failed | P-ARC-01 | Open |
| R-15 | Adoption wave sequencing slips ahead of WAVE-0 evidence | 3 | 3 | 9 | Medium | Engine blocks Copilot waves without gate criteria; REM-GATE-COPILOT dependencies | P-IG-01 | Open |
| R-16 | Synthetic M4 data mistaken for production exports | 3 | 3 | 9 | Medium | Disclaimers, SYN id patterns, separate adversarial file | P-ARC-01 | Open |
| R-17 | Accidental live Graph enablement with synthetic IDs | 5 | 2 | 10 | Medium | NOVA_M365_LIVE_ENABLED gate; assert_no_live_synthetic_identity | P-ADM-01 | Open |
| R-18 | Simulated Intune compliance mistaken for live enforcement | 4 | 3 | 12 | Medium | ADR-017; disclaimers on outputs; stale-evidence fail-closed | P-SEC-01 | Open |
| R-19 | M9 pilot design mistaken for authorised Copilot rollout | 4 | 3 | 12 | Medium | `copilot/authorization.py` gate; empty authorised cohort; ADR-019 | P-ARC-01 | Open |
| R-20 | M10 simulated workplace outputs mistaken for live Copilot execution | 4 | 3 | 12 | Medium | ADR-020; `live_copilot_executed: false` on all outputs; publication gate | P-ARC-01 | Open |
| R-21 | M11 local retrieval mistaken for native Copilot knowledge or live agent | 4 | 3 | 12 | Medium | ADR-021; `local_retrieval_only` flags; deployment denied; abstention controls | P-ARC-01 | Open |
| R-22 | M12 local orchestration mistaken for live Copilot Studio or Dynamics execution | 4 | 3 | 12 | Medium | ADR-022; `copilot_studio_executed: false`; `dynamics_case_persisted: false`; publication denied | P-ARC-01 | Open |
| R-23 | M13 SQLite workflow store mistaken for live Dataverse or Power Automate | 4 | 3 | 12 | Medium | ADR-023; `live_power_platform_executed: false`; reference JSON disclaimers; no solution import claimed | P-ARC-01 | Open |
| R-24 | M15 local Salesforce simulation mistaken for live partner CRM execution | 4 | 3 | 12 | Medium | ADR-025; `live_salesforce_executed: false`; deny-by-default field allowlists; disabled live connector | P-ARC-01 | Open |
| R-25 | M16 local MCP/REST mistaken for live Copilot Studio, Foundry or Entra-integrated production APIs | 4 | 3 | 12 | Medium | ADR-026; `native_*_mcp_verified: false`; fixture authentication; loopback REST bind | P-ARC-01 | Open |
| R-26 | M17 local A2A orchestration mistaken for live Copilot Studio, Foundry or Entra agent mesh | 4 | 3 | 12 | Medium | ADR-027; `native_*_a2a_verified: false`; registry allowlist; coordinator deterministic plans; Scenario F disclaimers | P-ARC-01 | Open |
| R-27 | M18 local Foundry/Fabric/custom app mistaken for live Azure AI, Fabric capacity or Microsoft 365 app publication | 4 | 3 | 12 | Medium | ADR-028; deterministic model fixture; allowlisted analytics; `native_*_verified: false`; custom app loopback only | P-ARC-01 | Open |
| R-28 | M19 local security gate mistaken for production readiness or NHS/regulatory accreditation | 4 | 3 | 12 | Medium | ADR-029; `production_deployment_authorized: false`; M2 gate unchanged; explicit disclaimers on readiness artefact | P-SEC-01 | Open |
| R-29 | M20 local evaluation mistaken for live LLM quality or Microsoft-hosted agent certification | 4 | 3 | 12 | Medium | ADR-030; `generative_model_evaluation: false`; golden dataset disclaimers; separate M2 Copilot gate | P-ARC-01 | Open |
| R-30 | Local software release readiness mistaken for production deployment authorisation or native ALM completion | 4 | 3 | 12 | Medium | ADR-031; independent gates A–G; production environment contract fails closed; `production_deployment_authorized: false` in M21 outputs | P-SEC-01 | Open |
| R-31 | Local operational observability mistaken for native Microsoft 365 or Azure Monitor production operating capability | 4 | 3 | 12 | Medium | ADR-032; `native_monitoring_deployed: false`; separate M22 operational readiness vs Copilot rollout; reference-only native mapping | P-SEC-01 | Open |
| R-32 | M23 forecast ROI, TCO or adoption metrics mistaken for realised financial returns or live Copilot rollout approval | 4 | 3 | 12 | Medium | ADR-033; `realised_roi`/`realised_roai` null; pilot and rollout authorization false; pricing unverified unless cited; separate M2 gate | P-ARC-01 | Open |
| R-33 | Final portfolio consolidation mistaken for native production readiness, accredited NHS operation or authorised public publication | 5 | 3 | 15 | High | ADR-034; M24 gate; claims-to-evidence matrix; publication-readiness assessment; explicit native deployment denial | P-ARC-01 | Open |
| R-34 | M25 Azure readiness assessment mistaken for live deployment or approved cloud spend | 5 | 3 | 15 | High | ADR-035; M25 gate; `cloud_provisioning_authorised: false`; sanitised preflight evidence; FinOps and teardown plans | P-ADM-01 | Open |
| R-35 | Fixture-authenticated APIs exposed publicly during M27 | 5 | 2 | 10 | Medium | Entra authentication in M26; ingress hardening; rate limits; no public MCP HTTP | P-SEC-01 | Open |
| R-36 | Residual Azure charges after incomplete M28 teardown | 4 | 3 | 12 | Medium | M28 verification checklist; ACR and Log Analytics residual checks; budget alerts not treated as caps | P-ADM-01 | Open |
| R-37 | M26 container/Bicep artefacts mistaken for live Azure deployment or Entra integration | 5 | 3 | 15 | High | M26 gate; `human_provisioning_authorisation: false`; ADR-036; screenshot guide forbids placeholder cloud evidence | P-ADM-01 | Open |
| R-38 | Ephemeral SQLite in cloud container mistaken for durable enterprise persistence | 4 | 3 | 12 | Medium | `m26-persistence-assessment.md`; single-replica Bicep; honesty in readiness endpoint | P-ARC-01 | Open |
| R-39 | M28B partial cloud validation mistaken for production-ready authenticated agent workload | 5 | 3 | 15 | High | M28B evidence; `authenticated_application_access_verified: false`; open defect register; V-04 not claimed | P-SEC-01 | Open |
| R-40 | Easy Auth session or role-claim gap leaves cloud UI unusable after Entra sign-in | 4 | 4 | 16 | High | M29 investigation themes in M28B JSON; no silent auth bypass | P-SEC-01 | Open |

---

## Risk review cadence

- Review at each milestone completion.
- Promote new risks when ADRs or assessments surface them.
- Close risks only with evidence of treatment effectiveness (or accepted residual risk recorded).

---

## Accepted residual risks (Milestone 1)

| ID | Residual statement |
| --- | --- |
| R-10 | Until a remote GitHub repository is authorised, Actions runs are not evidenced in GitHub; local validation substitutes for M1. |
