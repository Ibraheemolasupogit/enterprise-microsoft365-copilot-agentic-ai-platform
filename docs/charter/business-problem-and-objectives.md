# Business Problem and Transformation Objectives

**Status:** design-only  
**Organisation:** NOVA Healthcare Services (fictional)  
**Last updated:** 2026-11-24

---

## Business problem

NOVA Healthcare Services runs on Microsoft 365 for everyday collaboration, yet the estate is not yet ready for enterprise-scale Copilot and agentic AI. Security, information governance, endpoint compliance and application integration have grown unevenly across departments. Staff lose time to repetitive operational coordination, fragmented knowledge and swivel-chair work between Microsoft 365, Power Platform experiments, Dynamics-style service workflows and partner Salesforce processes.

Without a governed transformation, NOVA faces three failure modes:

1. **Unsafe acceleration** — Copilot or agents introduced on poorly classified content and weak identity controls.
2. **Fragmented automation** — Departmental bots and flows that bypass enterprise ALM, audit and cost control.
3. **Value opacity** — Licence spend without measurable adoption or operational benefit.

The programme exists to modernise the Microsoft 365 centre of gravity so AI capabilities are secure, useful and accountable.

---

## Problem statements (prioritised)

| ID | Problem | Business impact | Primary domains |
| --- | --- | --- | --- |
| BP-01 | Inconsistent identity and device posture | Elevated breach and data leakage risk before Copilot | Entra ID, Intune, Zero Trust |
| BP-02 | Incomplete information governance for AI grounding | Sensitive content may be over-exposed to Copilot/agents | Purview, SharePoint, Exchange |
| BP-03 | Manual operational coordination overhead | Delayed bed/flow-style operations and contact handling (synthetic) | Teams, Copilot Studio, Dynamics |
| BP-04 | Shadow Power Platform / agent experiments | Unmanaged connectors, data exfiltration paths, licence sprawl | Power Platform, ALM, FinOps |
| BP-05 | Limited cross-system interoperability | Duplicate case data between M365, Dynamics patterns and Salesforce | Graph, MCP, integration |
| BP-06 | No enterprise agent operating model | No evaluation, observability or human approval standard | Governance, M19–M22 |

---

## Transformation objectives

Objectives are outcome-oriented. Metrics will be defined with measurement methods in Milestone 23; until then targets are directional.

### Objective A — Secure foundations

Establish Zero Trust-aligned identity, endpoint and threat protection baselines that make the tenant suitable for Copilot and agents.

**Related milestones:** M2, M5, M6, M7, M8

### Objective B — Copilot productivity with governance

Enable Microsoft 365 Copilot and Copilot Chat for approved cohorts on governed grounding sources, with Purview controls and adoption support.

**Related milestones:** M9, M10, M23

### Objective C — Agentic operations assistance

Deliver declarative knowledge agents and Copilot Studio / SDK-based agents for operational concierge scenarios under evaluation and human approval controls.

**Related milestones:** M11, M12, M16, M17, M19, M20

### Objective D — Integrated business applications

Connect Power Platform, Dataverse and Dynamics 365 healthcare operations patterns to the Microsoft 365 identity and compliance fabric; add selective Salesforce interoperability.

**Related milestones:** M13, M14, M15, M21

### Objective E — Platform AI and data agents

Extend with Microsoft Foundry and Fabric Data Agent patterns where they complement Microsoft 365-centred workflows.

**Related milestones:** M18

### Objective F — Measurable value and sustainable delivery

Operate CI/CD and ALM, observability, adoption tracking and cost awareness without fabricating benefits.

**Related milestones:** M21, M22, M23, M24

---

## Explicit non-objectives

- Replacing clinical electronic patient record systems as the system of clinical record.
- Fully autonomous clinical diagnosis or prescribing agents.
- Processing or storing real patient identifiable data in this repository.
- Optimising for certification exam passage rather than enterprise architecture quality.

---

## Benefit hypotheses (unproven)

These are hypotheses for later validation — **not claimed results**:

| Hypothesis | Candidate indicator (future) |
| --- | --- |
| Governed Copilot reduces time-to-first-draft for operational documents | Median drafting time in pilot cohort |
| Operations concierge agent reduces repetitive Teams queries | Deflected FAQ volume with CSAT guardrails |
| Unified identity and DLP reduces high-severity data handling incidents | Incident rate trend (synthetic SOC metrics) |
| ALM for Power Platform reduces broken prod flows | Failed flow rate / rollback frequency |

No baseline or uplift percentages are asserted in Milestone 1.
