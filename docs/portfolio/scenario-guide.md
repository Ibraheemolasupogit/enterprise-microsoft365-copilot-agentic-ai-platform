# Enterprise scenario guide — scenarios A–G

**Status:** implemented (navigation)
**Traceability:** [enterprise/output/scenario_traceability.json](../../enterprise/output/scenario_traceability.json)

This guide preserves all seven NOVA scenarios. It distinguishes **one continuous native workflow** from **linked local milestone executions** and **reconstructed architectural evidence**.

| Scenario | Process | Primary demo? |
| --- | --- | --- |
| A | PROC-ONBOARD | Foundation |
| B | PROC-LAPTOP | **Primary business** |
| C | PROC-POLICY | Knowledge governance |
| D | PROC-EXEC | Executive productivity |
| E | PROC-SECINC | Security incident |
| F | Multi-agent operations | **Primary agentic** |
| G | PROC-PARTNER | Partner coordination |

---

## Scenario A — Employee onboarding

| Attribute | Detail |
| --- | --- |
| Problem | Slow onboarding (baseline **12 days**) |
| Objective | Automate joiner steps with least privilege |
| Persona | HR administrator, new employee |
| Preconditions | Synthetic staff record in M4 dataset |
| Components | `m365/`, `entra/` (simulated Graph) |
| Workflow | Licence plan → groups → mailbox → access packages (dry-run) |
| Security | RBAC separation; no live Graph writes |
| Approval | Design reference for manager attestation |
| Execution | **Deterministic simulation** |
| Command | `python3 -m m365` |
| Evidence | `m365/output/onboarding_plan_example.json` |
| Limitations | Mock Graph only |

---

## Scenario B — Clinical laptop failure and service operations

| Attribute | Detail |
| --- | --- |
| Problem | Clinical device failure disrupting care administration |
| Objective | Restore compliant device via governed service operations |
| Persona | Clinical support officer (`STAFF-SYN-00007` pattern) |
| Preconditions | Device `DEV-SYN-00007`, failed compliance context |
| Components | M6–M7, M11–M16, M12–M15 SQLite/REST/MCP chain |
| Workflow | Identity → endpoint → knowledge → concierge → approval → D365 path A or B → optional Salesforce |
| Security | CA, device compliance gate, approval binding |
| Approval | Required for mutations (M13/M16) |
| Execution | **Multiple linked milestone runs** — not a single native Studio/Dataverse pipeline |
| Evidence | See [scenario-b-walkthrough.md](scenario-b-walkthrough.md) |
| Limitations | No live Dynamics, Dataverse, or Copilot Studio |

---

## Scenario C — Permission-aware policy knowledge assistant

| Attribute | Detail |
| --- | --- |
| Problem | Policy discovery takes **22 minutes** on average |
| Objective | Answer HR/IG policy questions with permission-aware grounding |
| Persona | Employee, HR, IT support, IG reviewer |
| Components | `copilot/knowledge_agent/`, M4 knowledge corpus |
| Workflow | Retrieve → filter by persona → answer or abstain |
| Security | Unauthorized document isolated from grounded set |
| Approval | Not required for read-only Q&A |
| Execution | Local retrieval + declarative package validation |
| Command | `python3 -m copilot` (knowledge path) |
| Evidence | `copilot/output/scenario_c_policy_knowledge.json` |
| Limitations | `official_json_schema_validated: false`; not native Copilot |

---

## Scenario D — Executive productivity

| Attribute | Detail |
| --- | --- |
| Problem | Executive reporting latency and administrative load (**6.5 h/FTE/week**) |
| Objective | PROC-EXEC briefing with deterministic KPIs |
| Persona | Operations executive |
| Components | `copilot/workplace/`, M18 analytical extension |
| Workflow | Grounded briefing pack; KPIs from canonical data |
| Security | Role-restricted metrics |
| Execution | Simulated Copilot drafts; M18 extends with Fabric-style analytics |
| Evidence | `copilot/output/scenario_d_executive_productivity.json`, `extensions/output/scenario_d_executive_operational_intelligence.json` |
| Limitations | Not live Copilot; missing measurements remain absent |

---

## Scenario E — Security incident response

| Attribute | Detail |
| --- | --- |
| Problem | High incident handling effort (**18.5 h/incident**) |
| Objective | Correlate signals and govern containment |
| Persona | SOC analyst, IG approver |
| Components | `defender/`, M6 RBAC |
| Workflow | Ingest → correlate → simulated AI summary → approval gate |
| Security | `security_copilot_executed: false` |
| Approval | Containment approval required |
| Command | `python3 -m defender` |
| Evidence | [defender/output/scenario_e_security_incident.json](../../defender/output/scenario_e_security_incident.json) |
| Limitations | Mock XDR only |

---

## Scenario F — Multi-agent enterprise operations

| Attribute | Detail |
| --- | --- |
| Problem | Complex clinical laptop failure requiring specialists |
| Objective | Coordinator delegates to specialists with tools |
| Persona | Service coordinator, specialists |
| Components | `multi_agent/`, `integration/` MCP, M18 optional extension |
| Workflow | See [scenario-f-walkthrough.md](scenario-f-walkthrough.md) |
| Security | Delegation depth limits, signed assertions, replay controls |
| Execution | **Actual local A2A HTTP** + **MCP stdio**; deterministic providers |
| Command | `PYTHONPATH=. python3 -m multi_agent` |
| Evidence | `multi_agent/output/scenario_f_multi_agent_operations.json` |
| Limitations | Not a live multi-model LLM mesh |

---

## Scenario G — External partner coordination

| Attribute | Detail |
| --- | --- |
| Problem | Partner data must not leak across accounts |
| Objective | Synchronise partner case with Dynamics SoR |
| Persona | Partner liaison |
| Components | `salesforce/`, `dynamics365/`, M16 REST/MCP |
| Workflow | Outbound sync → duplicate detection → denial paths |
| Security | Field allowlists, cross-partner denial |
| Execution | Local SQLite providers |
| Evidence | `salesforce/output/scenario_g_partner_coordination.json` |
| Limitations | No live Salesforce org |

---

## Demonstration entry points

- Bounded quick demo: `./scripts/portfolio-demo.sh quick`
- Deeper evidence chain: `./scripts/portfolio-demo.sh evidence`
- Full assurance gate: `PYTHONPATH=. python3 -m portfolio_assurance`
