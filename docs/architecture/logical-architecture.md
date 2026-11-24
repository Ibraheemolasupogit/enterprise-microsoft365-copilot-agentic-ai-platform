# High-Level Logical Architecture

**Status:** reference architecture (design-only)  
**Last updated:** 2026-11-24  
**Organisation:** NOVA Healthcare Services (fictional)

This document describes the target logical architecture for the programme. It is **not** a deployed topology. No cloud resources are provisioned by Milestone 1.

---

## 1. Architecture narrative

NOVA’s digital workplace is centred on **Microsoft 365** and **Microsoft Entra ID**. Collaboration content in Teams, SharePoint, Exchange and OneDrive is governed by **Microsoft Purview**. Devices are brought under **Intune** compliance; threats are investigated with **Defender XDR** (and Security Copilot-assisted workflows later).

**Microsoft 365 Copilot** and **Copilot Chat** consume governed enterprise knowledge. Operational assistance extends through **declarative agents**, **Copilot Studio**, and **Microsoft 365 Agents SDK** components. These agents call tools via **Microsoft Graph**, connectors, **MCP** servers and approved REST APIs.

**Power Platform** and **Dataverse** host operational workflows; **Dynamics 365** provides healthcare operations patterns for service and field coordination. **Salesforce** remains an external system integrated for specific partnership processes. **Microsoft Foundry** and **Fabric Data Agent** extend analytical and custom AI scenarios without displacing Microsoft 365 as the employee experience hub.

Cross-cutting **governance** covers identity, data loss prevention, agent evaluation, human approval, observability, ALM and cost control.

---

## 2. Context diagram

```mermaid
C4Context
title NOVA Healthcare — Programme Context (logical)

Person(staff, "NOVA Staff", "Clinical, operational and corporate users (synthetic personas)")
Person(ig, "IG & Security", "Approvers and control owners")

System_Boundary(nova, "NOVA Digital Workplace Programme") {
  System(m365, "Microsoft 365", "Collaboration, Copilot, Graph")
  System(agents, "Agent Plane", "Declarative, Studio, SDK, Orchestration")
  System(bap, "Business Apps", "Power Platform, Dataverse, Dynamics 365 patterns")
}

System_Ext(salesforce, "Salesforce", "Partner / commercial CRM")
System_Ext(clinical, "Clinical EPR", "System of clinical record — out of build scope")
System_Ext(foundry, "Microsoft Foundry / Fabric", "Extended AI and data agents")

Rel(staff, m365, "Works in Teams, Outlook, SharePoint")
Rel(staff, agents, "Uses approved agents")
Rel(ig, agents, "Approves high-impact actions")
Rel(m365, agents, "Grounding and Graph")
Rel(agents, bap, "Tools and workflows")
Rel(bap, salesforce, "Governed interoperability")
Rel(agents, foundry, "Optional specialised AI")
Rel(bap, clinical, "No direct write of clinical record in this programme")
```

> Note: If a renderer does not support C4Context, use the layered flowchart in section 3.

---

## 3. Layered logical view

```mermaid
flowchart TB
  subgraph Experience["Experience layer"]
    Teams[Microsoft Teams]
    Outlook[Outlook / Exchange]
    SPO[SharePoint / OneDrive]
    Copilot[M365 Copilot / Copilot Chat]
    AgentUX[Agent experiences]
  end

  subgraph Intelligence["Intelligence and agent layer"]
    Decl[Declarative agents]
    Studio[Copilot Studio]
    SDK[M365 Agents SDK]
    Orch[Multi-agent orchestration]
    Eval[Evaluation and guardrails]
  end

  subgraph Platform["Platform layer — Microsoft 365 centre"]
    Graph[Microsoft Graph]
    Entra[Microsoft Entra ID]
    Intune[Microsoft Intune]
    Purview[Microsoft Purview]
    Defender[Microsoft Defender XDR]
  end

  subgraph Apps["Business application layer"]
    PP[Power Platform]
    DV[Dataverse]
    D365[Dynamics 365 HC operations patterns]
    SF[Salesforce interoperability]
  end

  subgraph Extend["Extension layer"]
    MCP[MCP tools]
    REST[REST APIs]
    Foundry[Microsoft Foundry]
    Fabric[Fabric Data Agent]
  end

  subgraph Govern["Governance and delivery"]
    ADR[ADRs and standards]
    ALM[GitHub CI/CD and PP ALM]
    Obs[Observability]
    Human[Human approval]
  end

  Experience --> Intelligence
  Intelligence --> Platform
  Intelligence --> Apps
  Intelligence --> Extend
  Apps --> Platform
  Extend --> Platform
  Govern -.-> Intelligence
  Govern -.-> Platform
  Govern -.-> Apps
```

---

## 4. Identity and Zero Trust logical flow

```mermaid
sequenceDiagram
  participant User as Synthetic user
  participant Device as Managed device
  participant Entra as Entra ID
  participant CA as Conditional Access
  participant M365 as Microsoft 365 app
  participant Copilot as Copilot / Agent

  User->>Device: Sign in
  Device->>Entra: Auth request + device signals
  Entra->>CA: Evaluate policy
  CA-->>Entra: Grant / MFA / block
  Entra-->>User: Token (least privilege)
  User->>M365: Access collaboration workload
  User->>Copilot: Prompt
  Copilot->>M365: Grounding via Graph under user/app permissions
  Note over Copilot,M365: Purview DLP and labelling constraints apply
```

---

## 5. Agent tool mediation (target pattern)

```mermaid
flowchart LR
  U[User] --> A[Agent runtime]
  A --> G[Policy and approval gateway]
  G -->|allowed read| Graph[Microsoft Graph]
  G -->|allowed tool| MCP[MCP server]
  G -->|allowed API| API[REST API]
  G -->|high impact| HITL[Human approval]
  HITL -->|approved| Write[Mutating tool]
  A --> L[Audit / observability sink]
```

This pattern is **design-only** until Milestones 16–20 implement and test it.

---

## 6. Environment strategy (logical)

| Environment | Purpose | Milestone 1 state |
| --- | --- | --- |
| Design / docs | This repository | **implemented** |
| Synthetic data workspace | Non-production datasets | planned (M4) |
| Dev tenant | Safe experimentation | planned — not provisioned |
| Test tenant | Integration and evaluation | planned — not provisioned |
| Prod tenant | Controlled rollout | planned — not provisioned |

---

## 7. Key quality attributes

| Attribute | Architectural response |
| --- | --- |
| Security | Zero Trust, least privilege, Purview, Defender |
| Safety | Human approval for high-impact agent actions |
| Privacy | Synthetic data policy; minimisation; no real PHI |
| Operability | Observability, ALM, runbooks (later milestones) |
| Cost efficiency | Licence and capacity awareness; no unapproved spend |
| Evolvedability | ADRs, capability map, modular agent tools |

---

## 8. Related artefacts

- [Capability map](capability-map.md)
- [Scope and boundaries](../charter/scope-and-boundaries.md)
- [ADR-001 Microsoft 365 architectural centre](decisions/ADR-001-microsoft-365-architectural-centre.md)
- [ADR-002 Status honesty model](decisions/ADR-002-status-honesty-and-evidence-model.md)
