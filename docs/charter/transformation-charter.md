# Enterprise Transformation Charter

**Programme:** Enterprise Microsoft 365, Copilot & Agentic AI Transformation Platform  
**Organisation:** NOVA Healthcare Services (fictional)  
**Charter status:** Approved for portfolio design (Milestone 1)  
**Document status:** design-only  
**Effective date:** 2026-11-24

---

## 1. Purpose

This charter authorises a coherent enterprise transformation programme that modernises NOVA Healthcare Services’ Microsoft 365 estate into a secure, governed, AI-enabled digital workplace with integrated business applications and agentic AI capabilities.

Microsoft 365 is the architectural centre. Adjacent platforms (Power Platform, Dynamics 365, Microsoft Foundry, Fabric, Salesforce interoperability, MCP/A2A) are introduced only where they extend that centre under governance.

---

## 2. Business outcomes

| Outcome ID | Outcome | How we will know (later milestones) |
| --- | --- | --- |
| O1 | Secure digital workplace foundation | Zero Trust and Purview control baselines evidenced |
| O2 | Copilot-ready productivity | Pilot readiness checklist passed; governed grounding sources |
| O3 | Operational agent assistance | Approved agents with evaluation, audit and human approval |
| O4 | Integrated operations applications | Dataverse/Dynamics workflows with ALM and identity alignment |
| O5 | Transparent value and cost | Adoption, licence and benefit measures without fabricated claims |

---

## 3. Programme principles

1. **Security and information governance before scale** — Copilot and agents follow controls, not the reverse.
2. **One programme architecture** — Avoid disconnected demos; every workstream maps to the capability map.
3. **Synthetic data only** in this repository and associated demos.
4. **Honest evidence** — Distinguish design, simulation, implementation and test.
5. **Human accountability** — High-impact agent actions require human approval patterns.
6. **Cost consciousness** — No unapproved cloud spend or licence purchase from repository activity.
7. **British English documentation** and clear ADR trail for material decisions.

---

## 4. Scope summary

**In scope:** Microsoft 365 tenant administration patterns; Entra ID / Zero Trust; Intune; Defender XDR and Security Copilot readiness; Purview; Teams/SharePoint/Exchange/OneDrive; Graph and PowerShell automation; Microsoft 365 Copilot and Copilot Chat readiness; declarative and custom-engine agents; Copilot Studio; Microsoft 365 Agents SDK; Power Platform / Dataverse; Dynamics 365 healthcare-aligned operations; Salesforce interoperability; Microsoft Foundry; Fabric Data Agent; MCP and A2A; multi-agent orchestration; agent governance/evaluation/observability; adoption and value measurement; GitHub CI/CD and Power Platform ALM.

**Out of scope (initial):** Live NHS integrations; real patient data processing; purchasing production licences; replacing clinical EPR as system of record; unrestricted autonomous clinical decision-making agents.

Detailed boundaries: [scope-and-boundaries.md](scope-and-boundaries.md).

---

## 5. Roadmap authority

The master roadmap comprises milestones M1–M24 as published in the repository `README.md`. Milestone sequencing may be adjusted by ADR when dependencies require it; milestone *intent* remains authoritative unless the charter is revised.

| Gate | Criteria |
| --- | --- |
| M1 complete | Foundation artefacts, validation checks, ADR baseline |
| Copilot pilot gate (around M9–M10) | Identity, DLP, grounding and IG readiness accepted |
| Agent production gate (around M19–M20) | Security, evaluation and human approval controls accepted |
| Programme close (M24) | Case study and evidence pack with honest status labels |

---

## 6. Roles and accountability (RACI sketch)

| Function | Accountable (synthetic) |
| --- | --- |
| Executive sponsor | Chief Digital Information Officer (persona) |
| Architecture | Enterprise Architect (P-ARC-01) |
| Identity & security | Security Analyst / Entra owners (P-SEC-01) |
| Information governance | IG Lead (P-IG-01) |
| Microsoft 365 platform | M365 Administrator (P-ADM-01) |
| AI agent product ownership | Digital & Data product owner (to be named in M22 operating model) |
| Delivery engineering | Platform engineering contributors (this repository) |

---

## 7. Constraints and assumptions

**Constraints**

- Portfolio demonstration; no real patient data.
- No cloud deployment or licence purchase without explicit approval.
- Independent designs; no proprietary exam content reproduction.

**Assumptions**

- NOVA can establish a non-production / development Microsoft 365 tenant for later labs when authorised.
- Microsoft product capabilities evolve; designs will be re-validated against official documentation at implementation time.
- Salesforce remains a secondary system for limited interoperability, not a replacement collaboration hub.

---

## 8. Risks (charter-level)

See the [risk register](../governance/risk-register.md). Highest charter-level risks:

- Premature Copilot rollout without Purview/DLP readiness.
- Agent sprawl without evaluation and ownership.
- Scope creep across 24 milestones without status honesty.
- Accidental introduction of real or realistic sensitive data.

---

## 9. Success measures for Milestone 1

Milestone 1 is successful when:

1. Repository foundation artefacts exist and are internally consistent.
2. Validation script passes.
3. Status and evidence registers accurately reflect design-only progress.
4. ADRs record foundational architectural choices.
5. The programme is ready to begin Milestone 2 assessment design without scaffolding debt.

---

## 10. Charter approval (portfolio)

| Role | Decision | Date |
| --- | --- | --- |
| Portfolio engineering owner | Charter accepted for M1 delivery | 2026-11-24 |
| Information governance (design) | Synthetic-data and security policies accepted | 2026-11-24 |

Live organisational approval is not applicable to this fictional portfolio; treat the table as programme governance simulation.
