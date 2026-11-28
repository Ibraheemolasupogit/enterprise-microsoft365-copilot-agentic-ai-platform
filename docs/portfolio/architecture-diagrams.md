# Enterprise architecture diagrams — NOVA Healthcare Services

**Status:** reference architecture (portfolio collection)
**Last updated:** 2026-11-28 (M24)
**Render note:** Mermaid syntax was prepared for GitHub-style renderers; local render was not independently verified in CI.

Dashed edges (`-.->`) indicate **reference / unverified native** pathways. Solid edges indicate **locally evidenced** execution paths where applicable.

---

## Diagram 1 — Enterprise system context

NOVA users, Microsoft 365, business applications, external partners and enterprise governance.

```mermaid
flowchart TB
  subgraph People["People"]
    Staff[NOVA staff 48 FTE synthetic]
    IG[IG and security approvers]
    Partner[External partner users]
  end

  subgraph NOVA["NOVA digital workplace programme"]
    M365[Microsoft 365 centre]
    Agents[Agent plane]
    Biz[Business applications]
    Gov[Programme governance ADRs and gates]
  end

  subgraph External["External systems"]
    SF[Salesforce partner CRM]
    EPR[Clinical EPR out of scope]
  end

  Staff --> M365
  Staff --> Agents
  IG --> Gov
  IG -.-> Agents
  M365 --> Agents
  Agents --> Biz
  Biz -.-> SF
  Partner -.-> SF
  Biz -.-> EPR
  Gov --> M365
```

---

## Diagram 2 — Logical target architecture

Microsoft 365 at the centre, surrounded by identity, security, agents, business applications, intelligence, integration and operations.

```mermaid
flowchart TB
  M365((Microsoft 365))

  subgraph Identity["Identity and access"]
    Entra[Microsoft Entra ID]
  end

  subgraph Security["Security and compliance"]
    Intune[Microsoft Intune]
    Defender[Defender XDR]
    Purview[Microsoft Purview]
  end

  subgraph Agents["Agents and Copilot"]
    Copilot[M365 Copilot design]
    Decl[Declarative agent package]
    Studio[Copilot Studio reference]
    Orch[Multi-agent orchestration M17]
  end

  subgraph Business["Business applications"]
    PP[Power Platform reference]
    D365[Dynamics 365 local patterns]
    DV[Dataverse-style SQLite authority]
  end

  subgraph Intelligence["Intelligence extension"]
    Fabric[Fabric-style analytics fixture]
    Foundry[Foundry specialist fixture]
  end

  subgraph Integration["Integration"]
    MCP[MCP stdio tools]
    REST[Loopback REST]
    A2A[A2A HTTP delegation]
  end

  subgraph Ops["Operations and value"]
    Obs[Observability M22]
    ALM[CI CD and ALM M21]
    Value[Business value M23]
  end

  Entra --> M365
  Intune --> M365
  Defender --> M365
  Purview --> M365
  M365 --> Copilot
  M365 --> Decl
  M365 --> Studio
  Agents --> Orch
  Orch --> MCP
  Orch --> A2A
  Studio --> DV
  DV --> D365
  D365 -.-> SF_ext[Salesforce local provider]
  Fabric --> M365
  Foundry --> Orch
  Obs --> M365
  ALM --> Obs
  Value --> Obs
```

---

## Diagram 3 — Identity and authorisation

User identity, authorisation checks, agent identity, delegation, human approval and system boundaries.

```mermaid
sequenceDiagram
  participant User as Human user
  participant Entra as Entra RBAC simulator
  participant Agent as Agent runtime
  participant Approval as Human approval store
  participant Tx as Transaction authority SQLite

  User->>Entra: Authenticate and obtain roles
  Entra-->>User: Permit or deny
  User->>Agent: Task request with correlation ID
  Agent->>Entra: Authorise action and scope
  alt Mutation required
    Agent->>Approval: Prepare approval payload
    Approval-->>Agent: Pending human decision
    User->>Approval: Approve or deny bound operation
    Agent->>Tx: Execute only if approval matches intent
  else Read only
    Agent-->>User: Grounded response
  end
```

---

## Diagram 4 — Knowledge grounding

SharePoint knowledge, permission-aware retrieval, policy enforcement, agent response and grounding evidence.

```mermaid
flowchart LR
  SPO[SharePoint knowledge M4 canonical docs]
  Perm[Permission filter Entra personas]
  Retrieve[Local retrieval engine M11]
  Policy[Purview policy reference M8]
  Agent[Knowledge agent Scenario C]
  Evidence[Grounding evidence JSON]

  SPO --> Perm
  Perm --> Retrieve
  Policy -.-> Retrieve
  Retrieve --> Agent
  Agent --> Evidence
  Agent --> User[User response abstain if unauthorised]
```

---

## Diagram 5 — Business workflow architecture

Concierge, Dataverse workflow contracts, Dynamics 365 case/work-order operations, procurement and Salesforce synchronisation.

```mermaid
flowchart TB
  Incident[Clinical laptop failure Scenario B]
  Concierge[Operations Concierge M12]
  WF[Workflow store M13 SQLite]
  Approve[Human approval]
  D365[Dynamics 365 operations M14]
  Stock[Stock path A]
  Proc[Procurement path B]
  SF[Salesforce sync M15]

  Incident --> Concierge
  Concierge --> WF
  WF --> Approve
  Approve --> D365
  D365 --> Stock
  D365 --> Proc
  D365 --> SF
```

---

## Diagram 6 — MCP and A2A interoperability

Coordinator, specialists, actual A2A transport, MCP tools, REST interfaces and existing transaction authority.

```mermaid
flowchart TB
  Coord[Coordinator agent]
  A2A[A2A JSON-RPC HTTP local]
  Spec1[Endpoint specialist]
  Spec2[Knowledge specialist]
  MCP[MCP stdio server M16]
  REST[Loopback REST approval API]
  Auth[SQLite transaction authority]

  Coord --> A2A
  A2A --> Spec1
  A2A --> Spec2
  Spec1 --> MCP
  Spec2 --> MCP
  Coord --> REST
  REST --> Auth
```

---

## Diagram 7 — Security and human approval

Prepare, authorise, approve, execute, persist, reconcile and audit.

```mermaid
stateDiagram-v2
  [*] --> Prepare
  Prepare --> Authorise: RBAC and scope check
  Authorise --> Denied: fail closed
  Authorise --> AwaitingApproval: mutation
  AwaitingApproval --> Denied: reject or timeout
  AwaitingApproval --> Execute: bound approval
  Execute --> Persist: SQLite workflow
  Persist --> Reconcile: ambiguous outcomes M16
  Reconcile --> Audit: M19 assurance
  Audit --> [*]
  Denied --> [*]
```

---

## Diagram 8 — CI/CD and ALM

Repository checks, regression, security assurance, strict evaluation, release integrity and environment promotion.

```mermaid
flowchart LR
  Dev[Local commit]
  Val[validate-repo.sh]
  CI[GitHub Actions workflows reference]
  Sec[M19 security assurance]
  Eval[M20 strict evaluation gate]
  Rel[M21 release manifest]
  Prom[Promotion design reference only]

  Dev --> Val
  Val --> CI
  CI -.-> Sec
  Sec --> Eval
  Eval --> Rel
  Rel -.-> Prom
```

---

## Diagram 9 — Observability and operating model

Operational telemetry, alerts, incident management, recovery and continuous improvement.

```mermaid
flowchart TB
  Modules[Python modules emit spans]
  Contract[Telemetry contract M22]
  Dash[Custom app dashboard routes]
  Ops[Operating cadence reviews]
  Improve[Continuous improvement backlog]

  Modules --> Contract
  Contract --> Dash
  Dash --> Ops
  Ops --> Improve
  Ops -.-> NativeMonitor[Azure Monitor reference unverified]
```

---

## Diagram 10 — Business transformation and rollout

Readiness remediation, financial appraisal, pilot preparation, adoption and governed expansion.

```mermaid
flowchart TB
  M2[M2 maturity 1.15 and 26 blockers]
  Remed[Foundation remediation]
  Fin[Financial model negative NPV]
  Pilot[12 seat pilot preparation denied auth]
  Adopt[Adoption design M23]
  Expand[Governed expansion conditional]

  M2 --> Remed
  Remed --> Fin
  Fin --> Pilot
  Pilot --> Adopt
  Adopt --> Expand
  Expand -.-> Native[Native rollout blocked]
```

---

## Related documentation

- [Logical architecture](../architecture/logical-architecture.md)
- [Target enterprise architecture](../architecture/target-enterprise-architecture.md)
- [Implementation classification](implementation-classification.md)
