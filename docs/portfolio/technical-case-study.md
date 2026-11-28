# Technical case study — NOVA Healthcare Services

**Status:** implemented (portfolio narrative)
**Scope:** M1–M23 engineering plus M24 consolidation
**Honesty:** Local execution ≠ native Microsoft 365 tenant operation

---

## Architectural principles

1. **Microsoft 365 centre of gravity** — collaboration, identity binding for users, and primary knowledge surfacing remain on M365; Foundry/Fabric and custom apps extend rather than replace the hub (ADR-005, ADR-028).
2. **Least privilege and fail-closed authorisation** — Entra RBAC simulation (M6) gates mock Graph, agents and the custom application.
3. **Separation of concerns** — grounding, tool invocation, orchestration, evaluation, approval and observability are distinct layers.
4. **Evidence discipline** — quantitative claims trace to JSON outputs and tests ([claims-to-evidence-matrix.md](claims-to-evidence-matrix.md)).
5. **Synthetic data only** — canonical dataset checksum guarded by M4 validator.

---

## Domain and system boundaries

| Authority | Native design intent | Portfolio representation |
| --- | --- | --- |
| Clinical EPR | System of clinical record | Out of scope; no writes |
| Microsoft Entra ID | Identity authority | `entra/` simulator |
| SharePoint | Enterprise knowledge | M4 markdown/json canon |
| Intune | Device authority | `intune/` mock Graph |
| Dynamics 365 | Internal service cases | `dynamics365/` SQLite |
| Salesforce | Partner CRM | `salesforce/` local provider |
| Dataverse | Workflow transactions | `power_platform/` SQLite |

See [system of record](../enterprise/system-of-record.md) and [scope and boundaries](../charter/scope-and-boundaries.md).

---

## Identity architecture

Conditional Access policies, RBAC roles and lifecycle transitions are modelled in `entra/` with deterministic outcomes. Agents receive service-style identities with delegation constraints in M17. Human approval identities are distinct from automated executors (ADR-029).

---

## Device management

M7 supplies inventory, compliance scoring (baseline **68%** in M2), and Scenario B endpoint workflows ending in remediation simulation or Dynamics stub escalation.

---

## Information governance

Purview classification references, oversharing assessment (`sharepoint/`, `purview/`) and Copilot IG readiness (M8) feed blockers in M2. Live Purview enforcement is unverified.

---

## Security enforcement

Defender XDR correlation and Scenario E incident flows are simulated. Security Copilot execution flags remain `false`. Unified assurance in M19 runs adversarial cases across knowledge, devices, Salesforce, A2A and model-governance paths.

---

## Knowledge retrieval

M11 declarative package plus local retrieval implements Scenario C (PROC-POLICY) with abstention for unauthorised personas. This is **not** native Copilot grounding.

---

## Agent orchestration

- **M12** — Operations Concierge orchestrates Scenario B business steps locally.
- **M17** — Star-topology A2A coordinator delegates to specialists over **HTTP JSON-RPC**.
- **M18** — Foundry fixture augments Scenario F with specialist synthesis under governance checks.

---

## Business transaction processing

M13 SQLite store is the **transaction authority** for durable workflows, approvals and idempotency keys consumed by M14–M16. Dynamics paths A/B encode stock versus procurement for Scenario B.

---

## Human approval

Approval payloads are hashed and bound to executor context. Denied, expired, replayed or self-approved operations must not persist business records (tests in `tests/test_m19_security_assurance.py`).

---

## Protocol interoperability

| Protocol | Role | Evidence |
| --- | --- | --- |
| MCP | Tool calls (device compliance, etc.) | `integration/mcp_server.py`, stdio |
| REST | Human approve API, Salesforce adapters | `integration/rest/` |
| A2A | Specialist delegation | `multi_agent/a2a_transport.py` |

ADR-026 and ADR-027 govern MCP and A2A respectively.

---

## Analytical intelligence

M18 `extensions/fabric/` provides allowlisted analytical queries with temporal freshness enforcement. Responses are deterministic fixtures, not live Fabric capacity.

---

## Deployment lifecycle

M21 `platform_alm/` models split CI jobs, release manifest integrity and local Gates A–E. Remote GitHub Actions execution is reference-only unless separately authorised.

---

## Evaluation and testing

M20 golden dataset, reliability harness and strict `evaluation_gate_passed` integrate M15–M19 verification debt closures. Failing evaluation blocks release readiness flags locally.

---

## Observability

M22 contracts define span shapes; custom app exposes operations and business-value dashboard JSON routes. Full distributed trace propagation remains partially closed (VD-M19-RUNTIME-ISOLATION).

---

## Operational support

Operating model documents define daily/weekly/quarterly cadences. Service health dashboard JSON aggregates synthetic KPIs including maturity **1.15** and blocker count **26**.

---

## Business-value modelling

M23 financial engine computes TCO, NPV, ROI and ROAI under explicit assumptions. Negative NPV is preserved; realised metrics remain null.

---

## Representative ADR references

| Topic | ADR |
| --- | --- |
| Status honesty | ADR-002 |
| M365 as centre | ADR-005 |
| Synthetic data | ADR-003 |
| Knowledge agent | ADR-021 |
| Studio concierge | ADR-022 |
| MCP | ADR-026 |
| A2A | ADR-027 |
| Security unification | ADR-029 |
| Business value | ADR-033 |
| Portfolio consolidation | ADR-034 |

Full index: [docs/architecture/decisions/](../architecture/decisions/).

---

## Why key authorities remain as designed

- **Entra** — central identity for users, devices and agents in Zero Trust models.
- **SharePoint** — durable knowledge with permission inheritance for Copilot/agents.
- **Intune** — device compliance prerequisite for clinical Scenario B/F.
- **Dynamics 365** — system of record for internal cases/work orders in NOVA’s model.
- **Dataverse concepts** — transaction durability and ALM for low-code automation.
- **Salesforce** — bounded partner mirror; not internal SoR (ADR-025).
- **MCP** — standardised tool surface for agents without bespoke SDK sprawl.
- **A2A** — explicit delegated specialist contracts with auditability.
- **Fabric / Foundry** — governed analytics and specialist models where M365 alone is insufficient.
- **Human approval** — healthcare-style administrative mutations require accountable approvers.

---

## Local implementation versus native reference

Use [implementation-classification.md](implementation-classification.md). In summary: Graph, Entra, Intune, Defender, Purview, Copilot, Studio, live Dataverse/Dynamics/Salesforce, Foundry, Fabric and cloud monitoring are predominantly **simulation or unverified native**; SQLite workflow authority, Dynamics local operations, MCP/A2A SDK execution, custom app, assurance gates and financial models are **locally implemented and tested**.
