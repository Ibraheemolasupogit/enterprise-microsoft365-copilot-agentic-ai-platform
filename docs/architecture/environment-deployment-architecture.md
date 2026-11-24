# Environment and Deployment Architecture

**Status:** reference architecture (design-only)
**Milestone:** M3
**Last updated:** 2026-11-24

This defines **boundaries** between environments. M3 does not deploy cloud resources. Prefer local implementation (this repository) and selective sandbox validation when explicitly authorised (ADR-013).

---

## Environment matrix

| Environment | Purpose | M365 tenant | Power Platform | Dynamics 365 | Azure/Foundry | Fabric | Salesforce |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Local / repo** | Docs, engines, tests, synthetic data | None | None | None | None | None | None |
| **Dev (synthetic)** | Safe design and scripts | Dev tenant when authorised | Dev sandbox | Dev | Dev subscription when authorised | Trial workspace | Dev org |
| **Test** | Integration & evaluation | Test tenant | Test environment | Test | Test | Test workspace | Partial mirror |
| **Production-reference** | Target patterns for rollout | Prod tenant (read-first, change-controlled) | Managed prod | Prod | Prod | Prod | Prod |

**Current programme state:** only **Local / repo** is active.

---

## Trust and authentication boundaries

```mermaid
flowchart LR
  subgraph Human["Human access"]
    HC[Corp device / compliant]
    CA[Conditional Access]
  end
  subgraph Id["Identity"]
    ENTRA[Entra ID]
    PIM[Privileged Identity Management]
  end
  subgraph Auto["Automation"]
    DELEG[Delegated Graph — user context]
    APP[Application identity — least scope]
  end
  HC --> CA --> ENTRA
  PIM --> ENTRA
  ENTRA --> DELEG
  ENTRA --> APP
```

- **Delegated permissions:** admin automation and Copilot operate in user context with user-attributable audit.
- **Application permissions:** reserved for approved background agents and integrations; no standing over-privileged Graph app (ADR-011).

---

## Licensing and capacity prerequisites

Loaded from M2 fixtures at validation time — not hard-coded here:

- Copilot requires eligible base licence **and** funded Copilot seats (GAP-08 / CTL-CR-01).
- Power Platform premium capacity for production ALM (future M13).
- Dynamics 365 licences per app (M14).
- Security Copilot and advanced Purview features require appropriate SKUs (validate against current Microsoft licensing documentation).

**Cost control:** no seat assignment or SKU purchase without recorded approval; pilot cohorts only.

---

## Data residency and cross-region processing

Target: complete Copilot DPIA (REM-GAP-12); document UK/EU processing positions and subprocessors. Multi-geo not assumed. Agents must not process real PHI; synthetic data only in repo.

---

## Deployment approval gates

| Gate | Requirement |
| --- | --- |
| **G0 — Design** | ADR and M3 traceability pass |
| **G1 — Foundation** | WAVE-0 remediations evidenced |
| **G2 — Copilot** | M2 readiness gate re-run passes (engine) |
| **G3 — Agent write** | Human approval matrix + evaluation harness |
| **G4 — Production ALM** | Solution pipelines for Power Platform/Dynamics |

Copilot deployment **must not bypass G2** (enforced in `adoption_waves.json` validation).

---

## Local simulation versus live integration

Repository engines simulate assessment and traceability. Live tenant mutation requires explicit approval and evidence (ADR-013). Scripts default to what-if patterns in later milestones.

---

## Related artefacts

- [Target enterprise architecture](target-enterprise-architecture.md)
- `assessment/data/m3/adoption_waves.json`
- `assessment/data/m3/remediation_plan.json`