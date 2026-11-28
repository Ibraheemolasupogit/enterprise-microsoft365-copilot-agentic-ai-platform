# Interview and technical presentation guide

**Status:** implemented
**Organisation:** Fictional NOVA Healthcare Services

---

## 60-second project explanation

NOVA Healthcare is a **fictional** 48-person healthcare administration organisation on Microsoft 365 with failed Copilot readiness (**1.15/5** maturity, **26** blockers). This repository is a **24-milestone enterprise portfolio** that shows how to harden identity, devices and IG; design governed agents; connect Dynamics-style service operations and Salesforce partner sync; implement **real local MCP and A2A protocols**; and run assurance, evaluation, ALM, observability and financial gates. It is honest about simulation: **no live NHS**, **zero Copilot assignments**, and **negative NPV** on the flagship reference TCO. M24 consolidates evidence for reviewers without claiming production deployment.

---

## Five-minute architecture walkthrough

1. **Business problem** — slow onboarding, weak endpoint compliance (**68%**), failed Copilot gate.
2. **Microsoft 365 centre** — Teams/SharePoint/Entra as hub ([architecture-diagrams.md](architecture-diagrams.md) Diagram 2).
3. **Security foundation** — simulated Entra/Intune/Defender/Purview feeding blockers.
4. **Knowledge and Copilot prep** — Scenario C abstention; Studio/concierge **local**.
5. **Business operations** — Scenario B linked chain across M7–M16 with SQLite workflow authority.
6. **Agent engineering** — Scenario F: coordinator, A2A HTTP, MCP stdio.
7. **Assurance** — M19–M23 gates; portfolio_assurance final check.
8. **Commercial judgement** — defer flagship rollout; bounded pilot prep only.

---

## Fifteen-minute demonstration narrative

| Minute | Action |
| --- | --- |
| 0–2 | `./scripts/portfolio-demo.sh quick` — maturity, blockers, financial headline |
| 2–5 | `python3 -m assessment.engine` — regenerate M2 snapshot if needed |
| 5–8 | Scenario B evidence tour: intune → copilot → dynamics365 JSON |
| 8–11 | `PYTHONPATH=. python3 -m multi_agent` — Scenario F |
| 11–13 | `PYTHONPATH=. python3 -m security_assurance` — denial posture |
| 13–15 | Open `business_transformation/output/financial_model.json` — NPV and null realised ROI |

---

## Architecture deep-dive talking points

- **Identity** — RBAC + CA simulator; approval identities separate from agents.
- **Security** — Unified M19 gate; STRIDE table in threat model.
- **Business transaction integrity** — M13 approval hashing; Dynamics paths A/B.
- **Agent orchestration** — Star topology; depth limits (ADR-027).
- **MCP and A2A** — Tools vs delegation; loopback evidence files.
- **Evaluation** — M20 strict gate; golden dataset.
- **CI/CD** — M21 manifest; reference GitHub workflows.
- **Observability** — M22 contract; dashboard routes on custom app.
- **Commercial judgement** — £1.255M TCO vs £379k bounded option; pilot **not** authorised.

---

## Representative questions and evidence-grounded answers

**Why Microsoft 365 rather than a standalone AI application?**
Employees already work in M365; Copilot and agents must respect existing identity, IG and collaboration boundaries (ADR-005).

**Why Copilot Studio and custom engineering together?**
Studio represents target operating model; custom code proves MCP/A2A and transaction binding while M2 gate blocks native Studio publish (ADR-022).

**How are unauthorised actions prevented?**
Permission filters, RBAC, approval hashing, M19 adversarial tests — see [security-demonstration.md](security-demonstration.md).

**How is approval bound to the intended operation?**
Payload hashes and correlation IDs in M13/M16; mismatches reject execution.

**How is duplicate execution prevented?**
Idempotency keys in workflow store; tests for duplicate delegation (partially closed VD-M17).

**What happens when a mutation times out?**
Reconciliation path — no false rollback claim (VD-M16-TIMEOUT-NO-ROLLBACK).

**How are agents evaluated?**
M20 golden dataset + reliability harness; gate must pass locally.

**What are the limits of local simulation?**
No live Graph, Dataverse, Dynamics online, Salesforce org, Copilot, or Foundry — [implementation-classification.md](implementation-classification.md).

**How would this deploy natively?**
Import solutions, publish agents, connect real Graph/Purview, run pilot with 12 seats **after** blocker remediation — not evidenced here.

**Why is full enterprise investment not recommended?**
M23 NPV **−£1,164,983.74**, ROI **~−98.88%**, cashable benefits **£4,665.60/year** vs **£237,700/year** recurring.

**How would the architecture scale?**
Replace SQLite authorities with Dataverse/SQL elastic tiers; move MCP to hosted endpoints; add native observability exporters.

**What would differ in a real customer environment?**
Real DPIA, tenancy IDs, licence purchases, production SOCs, and measured adoption — all absent by design.

---

## Certification note

Do **not** treat this repository as official Microsoft courseware or exam preparation material.
