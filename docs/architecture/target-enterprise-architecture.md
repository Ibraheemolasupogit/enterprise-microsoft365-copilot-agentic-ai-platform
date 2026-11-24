# Target Enterprise Architecture

**Status:** reference architecture (design-only)
**Milestone:** M3
**Last updated:** 2026-11-24
**Baseline:** M2 report (`assessment/output/current_state_assessment.json`) — maturity **1.15**, Copilot gate **failed**

Microsoft 365 remains the architectural centre (ADR-001). This document defines the **target** logical architecture. Validated native integrations are distinguished from design intent; product behaviour must be confirmed against official Microsoft documentation at implementation time.

---

## Current-to-target transformation

```mermaid
flowchart LR
  subgraph Current["Current state (M2)"]
    C1[Oversharing & weak labels]
    C2[Partial Zero Trust]
    C3[No Copilot licences]
    C4[No agent governance]
  end
  subgraph Target["Target state (programme)"]
    T1[Governed collaboration & Purview]
    T2[Zero Trust baseline]
    T3[Gated Copilot pilot]
    T4[Owned agents + human approval]
  end
  C1 --> T1
  C2 --> T2
  C3 --> T3
  C4 --> T4
```

Transformation is **not** greenfield: Entra hybrid identity, departmental Dynamics 365 and Power Platform artefacts persist while controls mature. M3 does not claim gaps are remediated.

---

## Target logical architecture

```mermaid
flowchart TB
  subgraph Trust["Trust boundaries"]
    U[Users & personas]
    EXT[External partners / Salesforce]
    CLIN[Clinical EPR — system of record]
  end

  subgraph M365["Microsoft 365 centre"]
    EXO[Exchange Online]
    SPO[SharePoint / OneDrive]
    TEAMS[Microsoft Teams]
    COPILOT[M365 Copilot / Chat]
    GRAPH[Microsoft Graph]
  end

  subgraph Sec["Security & compliance plane"]
    ENTRA[Microsoft Entra ID]
    INTUNE[Microsoft Intune]
    DEF[Defender XDR]
    PUR[Microsoft Purview]
  end

  subgraph Agents["Agent plane"]
    DECL[Declarative agents]
    STUDIO[Copilot Studio]
    SDK[Agents SDK]
    ORCH[Multi-agent orchestration]
    GATE[Human approval gateway]
  end

  subgraph Apps["Business applications"]
    PP[Power Platform / Dataverse]
    D365[Dynamics 365]
    SF[Salesforce interoperability]
  end

  subgraph Extend["Extension plane (validated at build)"]
    MCP[MCP tool servers]
    REST[REST APIs]
    FOUNDRY[Microsoft Foundry]
    FABRIC[Fabric Data Agent]
  end

  U --> TEAMS
  U --> COPILOT
  U --> Agents
  U -.->|federated access| ENTRA
  ENTRA --> M365
  INTUNE --> U
  PUR --> SPO
  PUR --> TEAMS
  DEF --> M365
  COPILOT --> GRAPH
  Agents --> GATE
  GATE --> GRAPH
  GATE --> MCP
  GATE --> REST
  PP --> D365
  D365 <--> SF
  GRAPH --> Apps
  Agents --> PP
  CLIN -.->|read-only / no write from programme| SPO
  EXT --> SF
```

---

## Domain summaries

### Microsoft 365 digital workplace

Teams, SharePoint, Exchange and OneDrive remain the employee experience hub. Target state: governed sharing defaults, lifecycle for Teams and sites, authoritative knowledge libraries for Copilot grounding (not the entire tenant).

**System of record:** collaboration content in SharePoint/Exchange for operational knowledge; **not** clinical record.

### Entra ID and Zero Trust

Target: MFA for all users with documented exceptions, Conditional Access requiring compliant devices for Copilot pilot cohort, PIM for privileged roles, workload identities with no long-lived secrets where avoidable (ADR-011).

**Trust boundary:** identity tokens are the primary control at the M365 and Graph perimeter.

### Intune endpoint management

Target: shared clinical and BYOD postures defined; compliance threshold enforced for pilot users; Defender for Endpoint correlation for AI workload devices.

### Defender XDR and Purview

Target: expanded Defender onboarding, unified incident response, sensitivity labels with auto-labelling pilots, DLP across Exchange/SharePoint/Teams and Copilot-aware policies, Copilot DPIA completed (GAP-12).

### Microsoft 365 Copilot and declarative agents

Copilot is enabled only after **REM-GATE-COPILOT** (ADR-006). Declarative knowledge agents serve governed libraries (ADR-008, ADR-014).

### Copilot Studio and Operations Concierge

Studio hosts operational topics with connector boundaries; must pass agent ownership and human approval gates (ADR-007, ADR-014).

### Power Platform and Dataverse

Managed environments, DLP, and ALM separate dev/test/prod (Well-Architected themes). Default environment use reduced.

### Dynamics 365 and Salesforce

Dynamics 365 is the **system of record** for NOVA operational cases and field workflows in scope. Salesforce remains partner CRM with governed API sync—not the workplace hub (ADR-012).

### Graph and enterprise knowledge

Graph is the default read/write automation plane for M365 artefacts. Indexed knowledge in SharePoint is primary grounding; real-time retrieval supplements where freshness demands (ADR-008).

### MCP, A2A, Foundry, Fabric, Agents SDK

MCP tools sit behind approval gateway. A2A is limited to orchestrated agent domains. Foundry/Fabric for specialised workloads not replacing M365 hub (ADR-007, ADR-010). Custom SDK agents for complex orchestration after evaluation harness exists (ADR-009).

### Cross-cutting governance

Human approval, evaluation, observability and audit (M19–M22). All components have declared implementation status in `assessment/data/m3/architecture_components.json`.

---

## Data flows and responsibilities

| Data domain | System of record | Integration responsibility |
| --- | --- | --- |
| Employee identity | Entra ID (+ hybrid AD) | M365 admin / M6 |
| Operational policies | Governed SharePoint libraries | IG / Content owners |
| Contact centre cases | Dynamics 365 Customer Service | M14 |
| Field scheduling | Dynamics 365 Field Service | M14 |
| Partner opportunities | Salesforce | M15 sync to Dynamics |
| Clinical records | Clinical EPR (external) | Read-only link; no agent write |
| Agent audit logs | M365 audit + platform telemetry | M22 |

---

## Related artefacts

- [Environment and deployment architecture](environment-deployment-architecture.md)
- [Transformation and remediation plan](transformation-remediation-plan.md)
- [Adoption strategy](../adoption/adoption-strategy.md)
- M2 current-state assessment: `docs/assessment/current-state-assessment.md`
- Traceability: `assessment/output/m3_traceability_report.json`