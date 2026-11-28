# Enterprise Microsoft 365, Copilot & Agentic AI Transformation Platform

**Organisation:** NOVA Healthcare Services (fictional UK NHS-style healthcare organisation)
**Programme status:** Milestone 20 complete — agent evaluation and reliability (deterministic local execution)
**Architectural centre:** Microsoft 365

This repository is a production-style enterprise portfolio demonstrating how an established Microsoft 365 estate can be modernised into a secure, governed, AI-enabled digital workplace with integrated business applications and agentic AI capabilities.

It is one coherent transformation programme — not a collection of disconnected certification labs.

---

## Strategic intent

NOVA Healthcare Services operates a mature Microsoft 365 tenant supporting clinical operations, corporate services and regional care delivery. The organisation must:

- Harden identity, endpoints, data protection and Zero Trust controls.
- Prepare the workplace for Microsoft 365 Copilot and Copilot Chat.
- Introduce governed agentic AI across operations, customer service and field workflows.
- Integrate Dynamics 365, Power Platform and selected Salesforce interoperability.
- Measure adoption, licensing cost and business value without exposing real patient data.

All implementations in this repository use **synthetic healthcare enterprise data only**.

---

## Capability domains

| Domain | Focus |
| --- | --- |
| Microsoft 365 administration | Tenant configuration, Graph and PowerShell automation |
| Identity and Zero Trust | Microsoft Entra ID, Conditional Access, least privilege |
| Endpoint management | Microsoft Intune device and app compliance |
| Security and compliance | Defender XDR, Security Copilot, Microsoft Purview |
| Collaboration | Teams, SharePoint, Exchange, OneDrive |
| Copilot | Microsoft 365 Copilot, Copilot Chat, readiness and pilots |
| Agents | Declarative agents, Copilot Studio, Agents SDK, multi-agent orchestration |
| Business applications | Power Platform, Dataverse, Dynamics 365 healthcare operations |
| Interoperability | Salesforce, MCP, A2A, REST integrations |
| Platform AI | Microsoft Foundry, Fabric Data Agent |
| Governance | Agent evaluation, security, observability, human approval |
| Value realisation | Adoption, licensing, cost management, business-value measurement |
| Delivery | GitHub CI/CD, Power Platform ALM |

---

## Master roadmap (24 milestones)

| ID | Milestone | Status |
| --- | --- | --- |
| M1 | Repository Foundation and Transformation Charter | **Implemented** (design artefacts) |
| M2 | Current-State Microsoft 365 Assessment | **Implemented** (synthetic assessment and tested engine) |
| M3 | Target Architecture and Adoption Strategy | **Implemented** (reference architecture and tested traceability) |
| M4 | Synthetic Healthcare Enterprise | **Implemented** (deterministic dataset & validation) |
| M5 | Microsoft 365 Administration and Graph Automation | **Implemented** (mock Graph, onboarding plan, licence engine) |
| M6 | Entra ID and Zero Trust | **Implemented** (simulated CA, RBAC, lifecycle; no live Entra) |
| M7 | Endpoint Management and Intune | **Implemented** (mock Intune; simulated lifecycle) |
| M8 | Microsoft Defender and Purview Readiness | **Implemented** (simulated Defender, Purview, Scenario E) |
| M9 | Copilot Readiness and Pilot Design | **Implemented** (readiness engine, pilot design, ROAI illustration) |
| M10 | Workplace Copilot Productivity Scenarios | **Implemented** (workplace engine, Scenario D, prompt catalogue) |
| M11 | Declarative Microsoft 365 Knowledge Agent | **Implemented** (declarative package, Scenario C, local retrieval) |
| M12 | Copilot Studio Operations Concierge | **Implemented** (local orchestration, Scenario B, reference Studio config) |
| M13 | Power Platform and Dataverse Workflows | **Implemented** (SQLite workflow store, reference Automate, Scenario B integration) |
| M14 | Dynamics 365 Healthcare Operations | **Implemented** (local Customer Service, Field Service, SCM/finance simulation) |
| M15 | Salesforce Interoperability | **Implemented** (local sync simulation, Scenario B/G, reference connectors) |
| M16 | MCP Tools and REST Integration | **Implemented** (stdio MCP server, loopback REST, OpenAPI, Scenario B/G) |
| M17 | Multi-Agent Orchestration | **Implemented** (local A2A JSON-RPC, Scenario F) |
| M18 | Microsoft Foundry, Fabric and Custom App Extensions | **Implemented** (Foundry fixture, allowlisted Fabric analytics, custom loopback app) |
| M19 | Security, Governance and Human Approval | **Implemented** (unified assurance, adversarial tests, local gate) |
| M20 | Agent Testing, Evaluation and Reliability | **Implemented** (golden dataset, reliability probes, evaluation gate) |
| M21 | GitHub CI/CD and Platform ALM | **Implemented** (split CI jobs, `platform_alm`, release manifest, ADR-031) |
| M22 | Observability and Operating Model | **Implemented** (`enterprise_operations`, telemetry contract, dashboard extension, ADR-032) |
| M23 | Adoption, Business Value and Rollout | **Implemented** (`business_transformation`, financial models, dashboard extension, ADR-033) |
| M24 | Final Enterprise Case Study and Portfolio Evidence | Planned |

Status vocabulary used throughout this repository: **implemented**, **tested**, **simulated**, **reference architecture**, **design-only**, **planned**, **blocked**.

---

## Repository structure

```text
.
├── README.md                 # Portfolio entry point
├── AGENTS.md                 # Persistent engineering instructions for AI and human agents
├── CONTRIBUTING.md
├── SECURITY.md
├── CHANGELOG.md
├── docs/
│   ├── organisation/         # NOVA Healthcare profile
│   ├── charter/              # Transformation charter, problem, scope
│   ├── architecture/         # Capability map, logical architecture, ADRs
│   ├── governance/           # Status, evidence, risks, policies, context register
│   └── standards/            # Documentation and engineering standards
├── m365/                       # M5 Graph client, inventory, onboarding, licensing
├── entra/                      # M6 identity, CA simulator, RBAC, lifecycle
├── intune/                     # M7 endpoint inventory, compliance, Scenario B
├── defender/                   # M8 Defender XDR, Scenario E, Copilot IG readiness
├── copilot/                    # M9–M11 readiness, workplace scenarios, knowledge agent package
├── purview/                    # M8 information governance engine
├── sharepoint/                 # M8 oversharing assessment
├── enterprise/               # M4 canonical synthetic healthcare enterprise dataset
├── assessment/               # M2 synthetic estate fixtures and assessment engine
├── tests/                    # Automated assessment tests
├── scripts/                  # Executable repository validation checks
└── .github/workflows/        # Continuous integration
```

Subsequent milestones will add `src/`, `infra/`, `agents/`, `evidence/` and related workstreams only when those capabilities are actively implemented.

---

## Quick start

```bash
# Validate repository foundation and assessment tests
./scripts/validate-repo.sh

# Regenerate M2 current-state and M3 traceability reports
python3 -m assessment.engine
python3 -m assessment.engine.traceability
python3 -m enterprise.generator
python3 -m enterprise.validator
python3 -m m365
python3 -m entra
python3 -m intune
python3 -m defender
python3 -m copilot
```

No cloud deployment, licence purchase or live tenant mutation is required for local validation through M11.

---

## Documentation map

| Artefact | Path |
| --- | --- |
| Organisation profile | [docs/organisation/nova-healthcare-profile.md](docs/organisation/nova-healthcare-profile.md) |
| Transformation charter | [docs/charter/transformation-charter.md](docs/charter/transformation-charter.md) |
| Business problem and objectives | [docs/charter/business-problem-and-objectives.md](docs/charter/business-problem-and-objectives.md) |
| Scope and architectural boundaries | [docs/charter/scope-and-boundaries.md](docs/charter/scope-and-boundaries.md) |
| Enterprise capability map | [docs/architecture/capability-map.md](docs/architecture/capability-map.md) |
| Logical architecture | [docs/architecture/logical-architecture.md](docs/architecture/logical-architecture.md) |
| Architecture decision records | [docs/architecture/decisions/](docs/architecture/decisions/) |
| Context source register | [docs/governance/context-source-register.md](docs/governance/context-source-register.md) |
| Implementation status register | [docs/governance/implementation-status.md](docs/governance/implementation-status.md) |
| Evidence register | [docs/governance/evidence-register.md](docs/governance/evidence-register.md) |
| Risk register | [docs/governance/risk-register.md](docs/governance/risk-register.md) |
| Security policy | [docs/governance/security-policy.md](docs/governance/security-policy.md) |
| Synthetic data policy | [docs/governance/synthetic-data-policy.md](docs/governance/synthetic-data-policy.md) |
| Current-state assessment (M2) | [docs/assessment/current-state-assessment.md](docs/assessment/current-state-assessment.md) |
| Target enterprise architecture (M3) | [docs/architecture/target-enterprise-architecture.md](docs/architecture/target-enterprise-architecture.md) |
| Adoption strategy (M3) | [docs/adoption/adoption-strategy.md](docs/adoption/adoption-strategy.md) |
| Synthetic enterprise dataset (M4) | [docs/enterprise/synthetic-dataset.md](docs/enterprise/synthetic-dataset.md) |
| Graph administration (M5) | [docs/m365/graph-administration-architecture.md](docs/m365/graph-administration-architecture.md) |
| Documentation standards | [docs/standards/documentation-standards.md](docs/standards/documentation-standards.md) |
| Engineering standards | [docs/standards/engineering-standards.md](docs/standards/engineering-standards.md) |

---

## Engineering constraints

- Microsoft 365 remains the architectural centre of gravity.
- Do not deploy cloud resources or incur licence costs from this repository without explicit programme approval.
- Do not use real patient, clinician or confidential employee data.
- Do not fabricate deployment evidence, test results or business benefits.
- Distinguish design artefacts from implemented and tested capabilities.
- Use British English in documentation.
- Validate product-specific claims against official Microsoft documentation.
- Do not reproduce proprietary training materials or examination questions.

---

## Authoritative context (independent design)

Programme concepts are informed by Dynamics 365 Healthcare Operations and Agentic AI architecture patterns, AB-620 / AB-100 agentic solution concepts, and Microsoft MCT course themes (MD-102, MD-4011, MS-102, MS-4002, MS-4004, MS-4014, MS-4017, MS-4018, MS-4019, MS-4021, MS-4022, MS-4023). Implementations are independently designed. See the [context source register](docs/governance/context-source-register.md).

---

## Licence and disclaimer

This is a fictional enterprise portfolio for professional demonstration. NOVA Healthcare Services is not a real NHS organisation. References to Microsoft products are trademarks of their respective owners. No warranty is provided for production use without organisation-specific design, security review and operational acceptance.
