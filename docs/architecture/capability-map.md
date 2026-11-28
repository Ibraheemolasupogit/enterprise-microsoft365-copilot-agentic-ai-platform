# Initial Enterprise Capability Map

**Status:** design-only
**Last updated:** 2026-11-24
**Purpose:** Map programme capabilities to roadmap milestones and maturity intent.

---

## Capability legend

| Maturity intent | Meaning |
| --- | --- |
| Foundation | Required before Copilot/agent scale |
| Enablement | Unlocks productivity or automation |
| Differentiator | Advanced agentic / integration value |
| Assurance | Cross-cutting control capability |

Current delivery state for all rows below is **planned** unless noted. Milestone 1 delivers the map itself (**implemented** as design artefact).

---

## Capability catalogue

| ID | Capability | Domain | Maturity intent | Primary milestones | Current state |
| --- | --- | --- | --- | --- | --- |
| C01 | Tenant administration & configuration as code patterns | Microsoft 365 | Foundation | M5, M21 | **partial** — mock Graph inventory & onboarding (M5) |
| C02 | Microsoft Graph & PowerShell automation | Microsoft 365 | Foundation | M5 | **partial** — mock client, PS scripts (M5) |
| C03 | Current-state assessment & backlog | Architecture | Foundation | M2 | **simulated** (synthetic assessment; engine tested) |
| C04 | Target architecture & adoption strategy | Architecture | Foundation | M3 | **implemented** (reference architecture & traceability) |
| C05 | Synthetic healthcare enterprise dataset | Data | Foundation | M4 | **implemented** (generator tested) |
| C06 | Entra ID identity lifecycle & RBAC | Identity | Foundation | M6 | implemented (simulated) |
| C07 | Conditional Access & Zero Trust controls | Identity | Foundation | M6 | implemented (simulated) |
| C08 | Intune device compliance & app protection | Endpoint | Foundation | M7 | implemented (simulated) |
| C09 | Defender XDR readiness | Security | Foundation | M8 | simulated |
| C10 | Security Copilot assisted SOC patterns | Security | Enablement | M8 | reference architecture |
| C11 | Purview labelling, DLP & audit readiness | Compliance | Foundation | M8, M9 | simulated |
| C12 | Teams / SharePoint / Exchange / OneDrive governance | Collaboration | Foundation | M5, M9 | planned |
| C13 | Microsoft 365 Copilot readiness | Copilot | Enablement | M9 | implemented (design) |
| C14 | Copilot Chat & workplace productivity scenarios | Copilot | Enablement | M10 | implemented (simulated) |
| C15 | Declarative M365 knowledge agent | Agents | Differentiator | M11 | implemented (simulated) |
| C16 | Copilot Studio operations concierge | Agents | Differentiator | M12 | implemented (local orchestration) |
| C17 | Power Automate / Power Apps business workflows | Power Platform | Enablement | M13 | implemented (reference designs + local execution) |
| C18 | Dataverse data model for operations | Power Platform | Enablement | M13, M14 | implemented (reference contracts + SQLite mirror) |
| C19 | Dynamics 365 healthcare operations patterns | Business apps | Differentiator | M14 | implemented (local simulation + reference designs) |
| C20 | Salesforce interoperability | Integration | Differentiator | M15 | implemented (simulated) |
| C21 | MCP tools & REST integration | Integration | Differentiator | M16 | implemented (local) |
| C22 | Multi-agent orchestration (incl. A2A concepts) | Agents | Differentiator | M17 | implemented (local A2A) |
| C23 | Microsoft Foundry extensions | Platform AI | Differentiator | M18 | implemented (local deterministic provider) |
| C24 | Fabric Data Agent patterns | Data / AI | Differentiator | M18 | implemented (allowlisted local analytics) |
| C25 | Agent security, governance & human approval | Assurance | Assurance | M19 | implemented (tested locally) |
| C26 | Agent testing, evaluation & reliability | Assurance | Assurance | M20 | implemented · tested (local deterministic) |
| C27 | GitHub CI/CD | Delivery | Assurance | M1 (basic), M21 | **implemented** — split workflow jobs; remote execution not claimed without evidence |
| C28 | Power Platform ALM | Delivery | Assurance | M21 | **partial** — reference solution inventory and local validation only |
| C29 | Observability & operating model | Operations | Assurance | M22 | **implemented** — local contract; native monitoring unverified |
| C30 | Adoption, licensing, cost & value measurement | Value | Assurance | M23 | implemented |
| C31 | Enterprise case study & portfolio evidence pack | Assurance | Assurance | M24 | implemented |
| C32 | Repository foundation, charter & standards | Delivery | Foundation | M1 | **implemented** (design) |

---

## Dependency view (simplified)

```mermaid
flowchart LR
  C32[C32 Repo foundation] --> C03[C03 Assessment]
  C03 --> C04[C04 Target architecture]
  C04 --> C05[C05 Synthetic enterprise]
  C05 --> C01[C01 Tenant admin]
  C01 --> C06[C06 Entra]
  C06 --> C07[C07 Zero Trust]
  C07 --> C08[C08 Intune]
  C08 --> C09[C09 Defender]
  C09 --> C11[C11 Purview]
  C11 --> C13[C13 Copilot readiness]
  C13 --> C14[C14 Copilot scenarios]
  C14 --> C15[C15 Declarative agent]
  C15 --> C16[C16 Copilot Studio]
  C04 --> C17[C17 Power Platform]
  C17 --> C19[C19 Dynamics]
  C16 --> C21[C21 MCP]
  C21 --> C22[C22 Orchestration]
  C22 --> C25[C25 Agent governance]
  C25 --> C26[C26 Evaluation]
  C26 --> C29[C29 Operating model]
  C29 --> C30[C30 Value]
  C30 --> C31[C31 Case study]
```

---

## Mapping notes

- **C27** includes Milestone 1 GitHub Actions for documentation/validation only; full platform CI/CD remains Milestone 21.
- Dynamics 365 product families listed in the programme brief are represented under **C19** as patterns; individual product depth will be scoped in Milestone 14 design.
- MCP and A2A are capabilities (**C21**, **C22**), not standalone products replacing Microsoft 365.
