# Project Scope and Architectural Boundaries

**Status:** design-only  
**Last updated:** 2026-11-24  
**Related ADR:** [ADR-001](../architecture/decisions/ADR-001-microsoft-365-architectural-centre.md)

---

## 1. In scope

### 1.1 Microsoft 365 centre

- Tenant administration patterns and documentation
- Microsoft Graph and PowerShell automation (safe, preferably what-if first)
- Exchange Online, SharePoint Online, OneDrive, Microsoft Teams collaboration patterns
- Microsoft 365 Copilot and Copilot Chat readiness, pilots and productivity scenarios
- Declarative agents and custom-engine agents on Microsoft 365
- Microsoft Copilot Studio agents for operational scenarios
- Microsoft 365 Agents SDK-based extensions (later milestones)

### 1.2 Security, compliance and management

- Microsoft Entra ID, Conditional Access concepts, Privileged Identity Management patterns
- Zero Trust design aligned to identity, device, application, data and infrastructure pillars (as applicable)
- Microsoft Intune endpoint management patterns
- Microsoft Defender XDR and Security Copilot readiness
- Microsoft Purview information protection, DLP and audit readiness

### 1.3 Business applications and data

- Power Platform (Power Automate, Power Apps) and Dataverse governance/ALM
- Dynamics 365 Customer Service, Field Service, Finance, Supply Chain Management and Business Central — healthcare operations-aligned **patterns** (not full ERP replacement)
- Salesforce interoperability for defined use cases only
- Microsoft Fabric Data Agent and Microsoft Foundry extensions where they serve Microsoft 365-centred processes

### 1.4 Agentic integration and governance

- MCP (Model Context Protocol) tools and REST integration patterns
- A2A (agent-to-agent) integration concepts
- Multi-agent orchestration designs
- Agent evaluation, security, observability and human approval
- Adoption, licensing awareness, cost management and business-value measurement frameworks
- GitHub CI/CD and Power Platform ALM

### 1.5 Repository and assurance

- Documentation, ADRs, status/evidence honesty, validation tooling, security and synthetic-data policies

---

## 2. Out of scope

| Item | Rationale |
| --- | --- |
| Real patient / real employee confidential data | Legal and ethical boundary; synthetic data only |
| Unapproved cloud deployment or licence purchase | Cost and change-control boundary |
| Clinical EPR replacement | Clinical systems remain systems of record outside this programme’s build scope |
| Autonomous clinical decision-making without clinician accountability | Safety boundary |
| Full Salesforce platform rebuild | Interoperability only |
| Reproducing proprietary MCT/exam content | IP and professional integrity boundary |
| Creating empty directory trees for all future milestones | Engineering hygiene |

---

## 3. Architectural boundaries

```text
                     ┌─────────────────────────────────────┐
                     │     Governance & Assurance Layer    │
                     │  Purview · IG · Eval · Human Approve │
                     └─────────────────────────────────────┘
                                       │
     ┌─────────────────────────────────┼─────────────────────────────────┐
     │                                 │                                 │
     ▼                                 ▼                                 ▼
┌─────────────┐               ┌─────────────────┐               ┌─────────────────┐
│  Identity & │               │  Microsoft 365  │               │  Security Ops   │
│  Devices   │◄─────────────►│  Collaboration  │◄─────────────►│  Defender XDR   │
│ Entra+Intune│               │ Teams/SPO/EXO   │               │  Sec Copilot    │
└─────────────┘               └────────┬────────┘               └─────────────────┘
                                       │
                                       │ Graph / connectors / MCP
                                       ▼
                          ┌────────────────────────┐
                          │  Copilot & Agent Plane │
                          │ M365 Copilot · Studio  │
                          │ Agents SDK · Orchestr. │
                          └────────────┬───────────┘
                                       │
                 ┌─────────────────────┼─────────────────────┐
                 ▼                     ▼                     ▼
        ┌────────────────┐   ┌────────────────┐   ┌────────────────┐
        │ Power Platform │   │  Dynamics 365  │   │  Ext. systems  │
        │ & Dataverse    │   │  HC Operations │   │ Salesforce etc │
        └────────────────┘   └────────────────┘   └────────────────┘
                 │                     │                     │
                 └─────────────────────┼─────────────────────┘
                                       ▼
                          ┌────────────────────────┐
                          │ Foundry / Fabric (ext) │
                          └────────────────────────┘
```

**Boundary rules**

1. **Identity boundary** — Entra ID is the primary IdP for Microsoft 365, Power Platform, Dynamics 365 and agent runtimes in scope. External IdPs only via governed federation patterns.
2. **Data boundary** — Authoritative clinical records remain outside; agents may use approved operational/knowledge sources and synthetic datasets in this portfolio.
3. **Control boundary** — High-impact write actions require human approval design (Milestone 19).
4. **Integration boundary** — Prefer Graph, official connectors, MCP tools and documented APIs over brittle UI automation.
5. **Environment boundary** — Design for discrete dev/test/prod; Milestone 1 does not create cloud environments.

---

## 4. Milestone scope control

| Rule | Application |
| --- | --- |
| Only implement the authorised milestone | Prevents roadmap collapse |
| Later milestone references allowed as design links | Encouraged in capability map |
| Code/infra for later milestones | Forbidden until that milestone starts |
| Charter change required | For permanent scope additions/removals |

---

## 5. Acceptance boundary for artefacts

An artefact is accepted into the portfolio when:

- It uses correct status labels.
- It links to charter/ADR where architectural.
- It contains no secrets or real sensitive data.
- It passes repository validation checks applicable to its type.
