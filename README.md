# Enterprise Microsoft 365, Copilot & Agentic AI Transformation Platform

**Organisation:** NOVA Healthcare Services (fictional UK healthcare organisation)
**Programme status:** Milestone **24 complete** — final portfolio evidence and local assurance
**Architectural centre:** Microsoft 365
**Git baseline (M24):** `a8def15`

One coherent enterprise transformation programme for a **synthetic** 48-person estate — not disconnected certification labs, not a live NHS production system.

| Execution class | Meaning in this repository |
| --- | --- |
| **Locally implemented** | Python modules you can run on loopback with fixture credentials |
| **Protocol verified** | MCP stdio and A2A HTTP exercised with installed SDKs |
| **Deterministic simulation** | Mock Graph, Intune, Defender, Copilot workplace outputs |
| **Reference only** | Copilot Studio, Power Platform solution, native monitoring designs |
| **Unverified native** | No live tenant mutation evidenced |
| **Blocked** | Copilot rollout, pilot authorisation, production promotion |

---

## Executive overview

NOVA must modernise identity, endpoints, security, collaboration and governed agentic AI while integrating Dynamics 365, Power Platform and selective Salesforce interoperability. This repository implements the **engineering and assurance path** for that transformation using **synthetic data only**.

**Programme completion (24/24 milestones)** does **not** equal native enterprise deployment readiness. M2 maturity remains **1.15/5** with **26** Copilot blockers and **zero** Copilot licence assignments.

---

## Business challenge

- Clinical and corporate staff depend on Microsoft 365, but Copilot readiness is blocked.
- Service operations span concierge agents, Dataverse-style workflows, Dynamics cases and partner CRM sync.
- Agentic capabilities must enforce human approval, evaluation gates and security denials before any production claim.

Canonical organisational baselines (synthetic): [business baseline catalogue](business_transformation/output/business_baseline_catalogue.json). Local engineering milestones **do not** improve these baselines automatically.

---

## Why an integrated Microsoft 365 transformation

Microsoft 365 is the identity, collaboration, knowledge, security policy and Copilot control plane. Parallel “AI application” stacks would duplicate Entra, Purview, SharePoint permissions and audit expectations already modelled here (see [ADR-001](docs/architecture/decisions/ADR-001-microsoft-365-architectural-centre.md)).

---

## Enterprise architecture

Logical architecture and ten portfolio diagrams: [architecture-diagrams.md](docs/portfolio/architecture-diagrams.md), [logical architecture](docs/architecture/logical-architecture.md).

```mermaid
flowchart TB
  subgraph M365["Microsoft 365 centre"]
    SP[SharePoint knowledge]
    TE[Teams / Exchange]
    CP[Copilot readiness]
  end
  ID[Entra ID / Zero Trust]
  EP[Intune endpoints]
  SEC[Defender / Purview]
  AG[Agents: declarative, Studio ref, A2A]
  BUS[Dynamics / Dataverse / Salesforce]
  INT[MCP / REST / A2A]
  OPS[Observability / ALM / Evaluation]
  M365 --- ID
  M365 --- SP
  ID --- SEC
  AG --- INT
  BUS --- INT
  OPS --- AG
```

---

## Principal capabilities

| Domain | Module | Status |
| --- | --- | --- |
| Assessment & charter | `assessment/`, `docs/charter/` | tested / design |
| M365 administration | `m365/` | simulated |
| Entra Zero Trust | `entra/` | simulated |
| Intune | `intune/` | simulated |
| Defender / Purview | `defender/`, `purview/` | simulated |
| Copilot readiness & workplace | `copilot/` | simulated |
| Knowledge agent | `copilot/knowledge_agent/` | local retrieval |
| Business workflows | `power_platform/`, `dynamics365/`, `salesforce/` | local SQLite / simulation |
| MCP & REST | `integration/` | protocol verified locally |
| Multi-agent A2A | `multi_agent/` | protocol verified locally |
| Extensions & custom app | `extensions/` | loopback app |
| Security & approval | `security_assurance/` | assurance gate |
| Agent evaluation | `agent_evaluation/` | strict gate |
| CI/CD & ALM | `platform_alm/`, `.github/workflows/` | local gates (remote CI unverified) |
| Operations | `enterprise_operations/` | local observability |
| Business value | `business_transformation/` | financial design gate |
| Portfolio | `portfolio_assurance/` | final assurance gate |

Capability map: [docs/architecture/capability-map.md](docs/architecture/capability-map.md).

---

## Seven enterprise scenarios

| Scenario | Process | Primary evidence |
| --- | --- | --- |
| **A** Onboarding | PROC-ONBOARD | `m365/output/onboarding_plan_example.json` |
| **B** Laptop lifecycle | PROC-LAPTOP | Linked M7–M16 artefacts — [walkthrough](docs/portfolio/scenario-b-walkthrough.md) |
| **C** Policy knowledge | PROC-POLICY | `copilot/output/scenario_c_policy_knowledge.json` |
| **D** Executive productivity | PROC-EXEC | `copilot/output/scenario_d_executive_productivity.json` |
| **E** Security incident | PROC-SECINC | `defender/output/scenario_e_security_incident.json` |
| **F** Multi-agent ops | SCEN-F | [walkthrough](docs/portfolio/scenario-f-walkthrough.md) |
| **G** Partner coordination | PROC-PARTNER | `salesforce/output/scenario_g_partner_coordination.json` |

Guide: [docs/portfolio/scenario-guide.md](docs/portfolio/scenario-guide.md).

---

## Security and governance

Unified assurance (M19), human approval binding, adversarial denials and STRIDE threat model: [security demonstration](docs/portfolio/security-demonstration.md), [enterprise threat model](docs/security/enterprise-threat-model.md).

---

## Protocol demonstrations

- **MCP:** stdio tool server — `integration/` (Scenario B/G).
- **A2A:** local JSON-RPC HTTP — `multi_agent/` (Scenario F).
- **REST:** OpenAPI loopback — `integration/rest/`.

Classification: [implementation-classification.md](docs/portfolio/implementation-classification.md).

---

## Engineering assurance

| Gate | Evidence | Authorises production? |
| --- | --- | --- |
| M19 Security | `security_assurance/output/local_security_readiness_assessment.json` | No |
| M20 Evaluation | `agent_evaluation/output/evaluation_readiness_gate.json` | No |
| M21 ALM | `platform_alm/output/release_readiness_assessment.json` | No |
| M22 Operations | `enterprise_operations/output/operational_readiness_assessment.json` | No |
| M23 Business design | `business_transformation/output/business_transformation_gate.json` | No |
| M24 Portfolio | `portfolio_assurance/output/portfolio_assurance_gate.json` | No |

Reliability: [reliability-demonstration.md](docs/portfolio/reliability-demonstration.md).

---

## Operational dashboard

M18 custom app exposes M22 operations and M23 business-value views on loopback — [application guide](docs/portfolio/application-guide.md).

```bash
PYTHONPATH=. python3 -m extensions   # generates evidence (ephemeral serve in tests)
# Interactive UI pattern: extensions.custom_app.app.serve on 127.0.0.1:18820 after outputs exist
```

---

## Business value (estimated — not realised)

| Metric | Value | Evidence |
| --- | ---: | --- |
| Three-year TCO | £1,255,180 | `business_transformation/output/tco_model.json` |
| One-time investment | £542,080 | same |
| Annual recurring | £237,700 | same |
| Annual cashable benefit | £4,665.60 | `benefit_model.json` |
| Annual capacity released | 1,281.84 hours | same |
| Three-year ROI (undiscounted) | ≈ −98.88% | `financial_model.json` |
| NPV (@ 6%) | −£1,164,983.74 | `financial_model.json` |
| Estimated ROAI | ≈ −97.3% | `roi_roai_model.json` |
| Bounded 3-year TCO option | £379,820 | `financial_model.json` |
| Pilot seats (proposed) | 12 | `pilot_evaluation_methodology.json` |
| Actual Copilot assignments | **0** | M2/M23 gates |
| Realised ROI / ROAI | **null** | by design |

Executive recommendation (M23/M24): complete readiness remediation first; do **not** approve unconditional flagship investment or enterprise Copilot rollout. See [executive case study](docs/portfolio/executive-case-study.md).

---

## Implementation status and limitations

Honest labels only: `implemented`, `tested`, `simulated`, `reference architecture`, `design-only`, `planned`, `blocked`.

Residual limitations: [docs/portfolio/residual-limitations.md](docs/portfolio/residual-limitations.md). Readiness matrix: [final-readiness-matrix.md](docs/portfolio/final-readiness-matrix.md).

---

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # if present; see fresh-environment guide
export PYTHONPATH=.

./scripts/validate-repo.sh          # full local validation
./scripts/portfolio-demo.sh quick # bounded portfolio demonstration
PYTHONPATH=. python3 -m portfolio_assurance
```

Fresh environment: [docs/portfolio/fresh-environment-quickstart.md](docs/portfolio/fresh-environment-quickstart.md).

---

## Demonstration guide

| Mode | Command | Typical duration |
| --- | --- | --- |
| Quick portfolio | `./scripts/portfolio-demo.sh quick` | ~1–3 min (machine dependent) |
| Evidence modules | `./scripts/portfolio-demo.sh evidence` | ~3–8 min |
| Scenario B chain | See [scenario B walkthrough](docs/portfolio/scenario-b-walkthrough.md) | varies |
| Scenario F | `PYTHONPATH=. python3 -m multi_agent` | seconds |
| Security denials | `PYTHONPATH=. python3 -m security_assurance` | seconds |

---

## Evidence and architecture documentation

- [Evidence index](docs/portfolio/evidence-index.md) and machine-readable `portfolio_assurance/output/evidence_catalogue.json`
- [Claims matrix](docs/portfolio/claims-to-evidence-matrix.md)
- [Milestone inventory](docs/portfolio/milestone-inventory.md)
- [Technical case study](docs/portfolio/technical-case-study.md)
- [Implementation status](docs/governance/implementation-status.md) · [Evidence register](docs/governance/evidence-register.md)
- [34 ADRs](docs/architecture/decisions/README.md)

---

## Repository navigation

```text
portfolio_assurance/   # M24 final gate and catalogue
security_assurance/    # M19
agent_evaluation/      # M20
platform_alm/          # M21
enterprise_operations/ # M22
business_transformation/ # M23
integration/ multi_agent/ extensions/  # M16–M18 agent engineering
copilot/ m365/ entra/ intune/ …        # Microsoft 365 domains
docs/portfolio/        # Case studies, diagrams, interview guide
scripts/validate-repo.sh # Mandatory local validation
```

---

## Technology and skills coverage

Role-aligned evidence matrix: [career-alignment-matrix.md](docs/portfolio/career-alignment-matrix.md). Interview guide: [interview-guide.md](docs/portfolio/interview-guide.md).

---

## Master roadmap (24 milestones)

Full inventory: [docs/portfolio/milestone-inventory.md](docs/portfolio/milestone-inventory.md).

| ID | Milestone | Status |
| --- | --- | --- |
| M1 | Repository Foundation and Transformation Charter | Implemented |
| M2 | Current-State Microsoft 365 Assessment | Implemented |
| M3 | Target Architecture and Adoption Strategy | Implemented |
| M4 | Synthetic Healthcare Enterprise | Implemented |
| M5 | Microsoft 365 Administration and Graph Automation | Implemented |
| M6 | Entra ID and Zero Trust | Implemented |
| M7 | Endpoint Management and Intune | Implemented |
| M8 | Microsoft Defender and Purview Readiness | Implemented |
| M9 | Copilot Readiness and Pilot Design | Implemented |
| M10 | Workplace Copilot Productivity Scenarios | Implemented |
| M11 | Declarative Microsoft 365 Knowledge Agent | Implemented |
| M12 | Copilot Studio Operations Concierge | Implemented |
| M13 | Power Platform and Dataverse Workflows | Implemented |
| M14 | Dynamics 365 Healthcare Operations | Implemented |
| M15 | Salesforce Interoperability | Implemented |
| M16 | MCP Tools and REST Integration | Implemented |
| M17 | Multi-Agent Orchestration | Implemented |
| M18 | Microsoft Foundry, Fabric and Custom App Extensions | Implemented |
| M19 | Security, Governance and Human Approval | Implemented |
| M20 | Agent Testing, Evaluation and Reliability | Implemented |
| M21 | GitHub CI/CD and Platform ALM | Implemented |
| M22 | Observability and Operating Model | Implemented |
| M23 | Adoption, Business Value and Rollout | Implemented |
| M24 | Final Enterprise Case Study and Portfolio Evidence | Implemented |

---

## Licence and disclaimer

Fictional organisation; synthetic data only. No Microsoft endorsement. Remote GitHub Actions execution is **unverified** unless explicitly evidenced. See [SECURITY.md](SECURITY.md) and [publication-readiness](docs/portfolio/publication-readiness.md).

**Persistent engineering rules:** [AGENTS.md](AGENTS.md)