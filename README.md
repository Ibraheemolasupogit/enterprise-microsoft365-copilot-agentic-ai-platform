# Enterprise Microsoft 365, Copilot & Agentic AI Transformation Platform

[Repository CI — workflow results](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions)

An enterprise transformation case study for NOVA Healthcare Services, a fictional UK healthcare organisation with 48 synthetic employees. The platform models the modernisation of an existing Microsoft 365 estate, integrating governed AI agents, business applications, security, operational assurance and adoption planning.

**Programme status:** 24/24 milestones completed locally. Native tenant deployment and Copilot rollout remain unauthorised.

## Architecture

Microsoft 365 is the architectural centre for identity, collaboration, knowledge and Copilot readiness. Business applications and specialist agents operate through governed integration boundaries.

```mermaid
flowchart TB
  subgraph M365["Microsoft 365"]
    ID["Entra ID / Zero Trust"]
    SP["SharePoint / Teams / Exchange"]
    EP["Intune"]
    SEC["Defender / Purview"]
    CP["Copilot / Knowledge agent"]
  end
  AG["Operations concierge / Specialist agents"]
  INT["MCP / REST / A2A"]
  BUS["Power Platform / Dataverse / Dynamics 365"]
  CRM["Salesforce partner CRM"]
  EXT["Foundry / Fabric / Custom application"]
  GOV["Security / Evaluation / ALM / Observability"]
  M365 --> AG
  AG --> INT
  INT --> BUS
  BUS --> CRM
  INT --> EXT
  GOV -. assurance .-> AG
  GOV -. assurance .-> INT
  GOV -. assurance .-> BUS
```

[Architecture diagrams](docs/portfolio/architecture-diagrams.md) · [Logical architecture](docs/architecture/logical-architecture.md) · [Architecture decisions](docs/architecture/decisions/README.md) · [Trade-offs](docs/portfolio/architecture-trade-offs.md)

## Capabilities

| Domain | Implementation | Evidence classification |
| --- | --- | --- |
| Enterprise assessment and adoption | [assessment](assessment/), [business transformation](business_transformation/) | Tested assessment and financial models |
| Microsoft 365 administration and Graph | [m365](m365/) | Mock-backed automation |
| Identity and endpoint management | [Entra](entra/), [Intune](intune/) | Deterministic simulation |
| Security and information governance | [Defender](defender/), [Purview](purview/) | Deterministic simulation |
| Copilot and knowledge grounding | [copilot](copilot/) | Simulated workplace scenarios and local permission-aware retrieval |
| Business applications | [Power Platform](power_platform/), [Dynamics 365](dynamics365/), [Salesforce](salesforce/) | Local SQLite workflows and integration simulation |
| Agent integration | [integration](integration/), [multi_agent](multi_agent/) | SDK-based MCP stdio, A2A HTTP JSON-RPC and loopback REST |
| Specialist intelligence and dashboards | [extensions](extensions/) | Local application and deterministic providers; native Foundry/Fabric reference designs |
| Security and human approval | [security_assurance](security_assurance/) | Tested authorisation, approval and adversarial controls |
| Evaluation and reliability | [agent_evaluation](agent_evaluation/) | Local evaluation and reliability gates |
| CI/CD and ALM | [platform_alm](platform_alm/), [.github/workflows](.github/workflows/) | Local delivery gates and GitHub Actions |
| Operational assurance | [enterprise_operations](enterprise_operations/) | Local telemetry, incident recovery and dashboards |
| Portfolio assurance | [portfolio_assurance](portfolio_assurance/) | Evidence catalogue and final acceptance gate |

See the [capability map](docs/architecture/capability-map.md) and [implementation classification](docs/portfolio/implementation-classification.md) for detailed boundaries. Copilot Studio and native Power Platform solution deployment remain reference designs.

## Enterprise scenarios

| ID | Scenario | Evidence |
| --- | --- | --- |
| A | Employee onboarding | [Onboarding plan](m365/output/onboarding_plan_example.json) |
| B | Clinical laptop failure and service lifecycle | [End-to-end walkthrough](docs/portfolio/scenario-b-walkthrough.md) |
| C | Permission-aware policy knowledge | [Knowledge scenario](copilot/output/scenario_c_policy_knowledge.json) |
| D | Executive productivity | [Productivity scenario](copilot/output/scenario_d_executive_productivity.json) |
| E | Security incident | [Incident scenario](defender/output/scenario_e_security_incident.json) |
| F | Multi-agent operations | [Protocol walkthrough](docs/portfolio/scenario-f-walkthrough.md) |
| G | External partner coordination | [Partner scenario](salesforce/output/scenario_g_partner_coordination.json) |

[Complete scenario guide](docs/portfolio/scenario-guide.md)

## Quick start

Use Python 3.12 (the CI target), Git and a local virtual environment. No live tenant credentials or paid cloud resources are required.

```bash
git clone https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform.git
cd enterprise-microsoft365-copilot-agentic-ai-platform

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r integration/requirements-mcp.txt -r multi_agent/requirements-a2a.txt
export PYTHONPATH=.

./scripts/portfolio-demo.sh quick
./scripts/validate-repo.sh
```

The protocol dependencies include MCP 1.30.0 and A2A SDK 1.3.1. See the [fresh-environment guide](docs/portfolio/fresh-environment-quickstart.md) for configuration and troubleshooting.

## Demonstrations

| Demonstration | Command or guide |
| --- | --- |
| Portfolio overview | `./scripts/portfolio-demo.sh quick` |
| Evidence generation | `./scripts/portfolio-demo.sh evidence` |
| Governed service workflow | [Scenario B walkthrough](docs/portfolio/scenario-b-walkthrough.md) |
| Multi-agent interoperability | `python -m multi_agent` |
| Security and approval denials | `python -m security_assurance` |
| Executive and operational dashboards | [Application guide](docs/portfolio/application-guide.md) |
| Final portfolio assurance | `python -m portfolio_assurance` |

Demonstrations use synthetic identities and local services. Some commands regenerate tracked evidence snapshots; review changes before committing.

## Engineering assurance

The post-publication security remediation checkpoint reported 566 passing tests, two optional skips and 341 passing local validation checks. One earlier regression run experienced an intermittent subprocess failure before a successful rerun. The CI badge and [workflow runs](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions) provide the current remote execution status.

| Gate | Evidence |
| --- | --- |
| Security and human approval | [M19 security readiness](security_assurance/output/local_security_readiness_assessment.json) |
| Agent evaluation | [M20 evaluation gate](agent_evaluation/output/evaluation_readiness_gate.json) |
| CI/CD and ALM | [M21 release readiness](platform_alm/output/release_readiness_assessment.json) |
| Observability and operations | [M22 operational readiness](enterprise_operations/output/operational_readiness_assessment.json) |
| Adoption and business value | [M23 transformation gate](business_transformation/output/business_transformation_gate.json) |
| Portfolio acceptance | [M24 portfolio gate](portfolio_assurance/output/portfolio_assurance_gate.json) |

[Security demonstration](docs/portfolio/security-demonstration.md) · [Threat model](docs/security/enterprise-threat-model.md) · [Reliability demonstration](docs/portfolio/reliability-demonstration.md) · [Publication security audit](docs/portfolio/publication-security-audit.md)

Local secret scans passed with reviewed fingerprint exceptions. The MCP and A2A dependency manifests reported no known vulnerabilities in the 28 November 2026 audit after upgrading MCP. These are scoped results, not guarantees of production security.

## Business value and adoption

The synthetic current-state assessment identifies a maturity score of **1.15/5**, 13 organisational gaps and 26 Copilot readiness blockers.

| Three-year investment appraisal | Modelled value |
| --- | ---: |
| Incremental total cost of ownership | £1,255,180 |
| Annual cashable benefit | £4,665.60 |
| Annual non-cashable capacity released | 1,281.84 hours |
| Undiscounted ROI | −98.88% |
| Bounded alternative TCO | £379,820 |
| Proposed pilot seats | 12 |
| Actual Copilot licence assignments | 0 |
| Realised ROI / ROAI | Not measured |

The appraisal recommends readiness remediation before investment or rollout approval. Neither the flagship investment nor actual pilot deployment is authorised.

[Executive case study](docs/portfolio/executive-case-study.md) · [Financial model](business_transformation/output/financial_model.json) · [Business baseline](business_transformation/output/business_baseline_catalogue.json)

## Programme roadmap

| Phase | Milestones | Scope |
| --- | --- | --- |
| A | M1, M2, M3, M4 | Enterprise foundation, assessment, architecture and synthetic data |
| B | M5, M6, M7, M8 | Microsoft 365 administration, identity, endpoints and security |
| C | M9, M10, M11 | Copilot readiness, productivity and declarative knowledge agent |
| D | M12, M13, M14, M15 | Operations concierge, workflows, Dynamics 365 and Salesforce |
| E | M16, M17, M18 | MCP, REST, A2A and specialist intelligence |
| F | M19, M20, M21, M22, M23, M24 | Governance, evaluation, ALM, operations, value and final assurance |

All 24 local milestones are complete. The [milestone inventory](docs/portfolio/milestone-inventory.md) contains individual implementation records.

## Documentation

| Resource | Purpose |
| --- | --- |
| [Technical case study](docs/portfolio/technical-case-study.md) | Architecture and engineering decisions |
| [Evidence index](docs/portfolio/evidence-index.md) | Navigation to implementation evidence |
| [Evidence catalogue](portfolio_assurance/output/evidence_catalogue.json) | Machine-readable representative evidence |
| [Claims-to-evidence matrix](docs/portfolio/claims-to-evidence-matrix.md) | Traceability of portfolio claims |
| [Implementation status](docs/governance/implementation-status.md) | Capability-level delivery status |
| [Career alignment](docs/portfolio/career-alignment-matrix.md) | Role-specific technical capabilities |
| [Interview guide](docs/portfolio/interview-guide.md) | Demonstration and discussion guidance |
| [Final readiness matrix](docs/portfolio/final-readiness-matrix.md) | Acceptance boundaries |
| [Residual limitations](docs/portfolio/residual-limitations.md) | Verification debt and deployment constraints |

## Scope and licence

This repository is an independent educational and engineering portfolio using fictional organisational data. It is not affiliated with or endorsed by Microsoft or the NHS. Native Microsoft tenant deployment, live Copilot adoption, production promotion and realised financial benefits have not been demonstrated.

No open-source licence has been granted. All rights are reserved, subject to applicable law and third-party licence terms.

[Security policy](SECURITY.md) · [Publication readiness](docs/portfolio/publication-readiness.md) · [Engineering instructions](AGENTS.md)
