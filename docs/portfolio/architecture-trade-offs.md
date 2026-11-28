# Architecture trade-offs catalogue

**Status:** implemented (summary)
**Full ADR set:** [docs/architecture/decisions/](../architecture/decisions/) (ADR-001 through ADR-034)

This summary supports reviewers who will not read all 34 ADRs. Decisions are **contextual**, not universally optimal.

---

## Microsoft 365 as architectural centre (ADR-005)

| | |
| --- | --- |
| Context | NOVA already collaborates on M365; Copilot grounds in M365 data |
| Chosen | M365 as hub; extensions orbit |
| Alternatives | Standalone AI app, duplicate portal |
| Benefits | Identity, IG and UX coherence |
| Trade-offs | Extension complexity (Fabric/Foundry) |
| Reconsider when | Non-M365 UX becomes majority employee time |

---

## Native versus custom implementation (ADR-002, ADR-022, ADR-027)

| | |
| --- | --- |
| Context | Portfolio must run without tenant spend |
| Chosen | Local Python + protocol-faithful paths where needed |
| Benefits | Reproducible assurance, no licence cost |
| Trade-offs | Native Studio/Dataverse/Dynamics behaviours unverified |
| Reconsider when | Authorised sandbox tenant available |

---

## System-of-record boundaries (ADR-024, ADR-025)

| | |
| --- | --- |
| Chosen | Dynamics internal cases; Salesforce partner-only |
| Trade-offs | Dual CRM patterns increase integration tests |
| Limitation | Live org boundaries may differ |

---

## Permission-aware knowledge (ADR-021)

| | |
| --- | --- |
| Chosen | Local retrieval with persona filters |
| Trade-offs | Not identical to Microsoft 365 Copilot RAG |
| Benefits | Deterministic abstention tests |

---

## Declarative vs custom agents (ADR-021 vs ADR-022/027)

| | |
| --- | --- |
| Chosen | Declarative package for knowledge; custom orchestration for Scenario B/F |
| Rationale | Studio publishing blocked by M2 gate; protocols need code |

---

## Dataverse-style transaction authority (ADR-023)

| | |
| --- | --- |
| Chosen | SQLite workflow store as durable authority |
| Trade-offs | Not Dataverse scalability or ALM |
| Benefits | Idempotency and approval binding tests |

---

## MCP vs REST vs A2A (ADR-026, ADR-027)

| Protocol | Use when |
| --- | --- |
| MCP | Fine-grained tools with schema |
| REST | Human approval APIs, Salesforce HTTP |
| A2A | Delegation between agents with audit |

---

## Retry vs reconciliation (ADR-026, M16/M17)

| | |
| --- | --- |
| Chosen | Bounded retries on reads; reconciliation on ambiguous mutations |
| Trade-offs | Not full saga orchestration |

---

## Human approval vs automation (ADR-029)

| | |
| --- | --- |
| Chosen | Mandatory approval for sensitive mutations |
| Trade-offs | Latency vs safety in healthcare admin context |

---

## Local simulation vs paid native environments (ADR-003, ADR-033)

| | |
| --- | --- |
| Chosen | Synthetic data and local gates |
| Trade-offs | Negative NPV model exposes weak cashable benefits under flagship scope |
| Commercial | Bounded **£379,820** TCO option vs **£1,255,180** flagship |

---

## Agent evaluation and release gates (ADR-029, ADR-031, M20)

| | |
| --- | --- |
| Chosen | Strict local evaluation before release manifest |
| Limitation | Does not replace production chaos testing |

---

## Observability boundaries (ADR-032)

| | |
| --- | --- |
| Chosen | Contract + dashboards on custom app |
| Trade-offs | Native Azure Monitor/Sentinel unverified |

---

## M24 consolidation (ADR-034)

| | |
| --- | --- |
| Chosen | `portfolio_assurance` package + `docs/portfolio/` |
| Trade-offs | Documentation volume vs single PDF |
| Gate | Local portfolio acceptance only |
