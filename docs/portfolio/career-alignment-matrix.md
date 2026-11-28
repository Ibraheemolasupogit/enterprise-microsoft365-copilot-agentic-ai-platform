# Microsoft capability and career-alignment matrix

**Status:** implemented (skills mapping)
**Disclaimer:** This matrix maps **portfolio evidence** to role-family competencies. It does **not** claim Microsoft certification, official endorsement or employer experience.

---

## Cloud Solution Architect — Microsoft 365

| Competency | Evidence in portfolio | Demonstrated vs architectural |
| --- | --- | --- |
| Customer discovery | M2 assessment baselines (1.15, 26 blockers, 13 gaps) | Demonstrated (synthetic) |
| Current-state assessment | `assessment/`, executive case study | Demonstrated |
| Target architecture | M3 docs, architecture diagrams | Architectural + partial local |
| Identity and governance | M6, M19 | Simulated + assurance demonstrated |
| Copilot readiness | M9 | Demonstrated engine; native rollout blocked |
| Adoption | M23 adoption strategy outputs | Design demonstrated |
| Operational transformation | M22 operating model | Design demonstrated |

---

## Solution Engineer — Apps and AI

| Competency | Evidence | |
| --- | --- | --- |
| Business requirements | Scenarios A–G, charter | Architectural |
| Demonstration design | Scenario B/F walkthroughs, `portfolio-demo.sh` | Demonstrated |
| Dynamics 365 | M14 local operations | Demonstrated locally |
| Power Platform | M13 SQLite + reference Automate | Mixed |
| Copilot Studio | M12 reference configs | Reference only |
| Integration | M15–M16 | Demonstrated |
| Value articulation | M23 financial model | Demonstrated (forecast) |
| Commercial trade-offs | Negative NPV, bounded TCO option | Demonstrated |

---

## Agentic AI Business Solutions Architect

| Competency | Evidence |
| --- | --- |
| Agent architecture | M11–M12, ADR-021/022 |
| Agent interoperability | M16 MCP, M17 A2A |
| Security / governance | M19, threat model |
| Human approval | M13/M16/M19 |
| Evaluation | M20 golden dataset |
| ALM | M21 |
| ROI / ROAI | M23 with null realised values |

---

## Applied AI Engineer

| Competency | Evidence |
| --- | --- |
| Retrieval | M11 Scenario C |
| Tool invocation | MCP stdio |
| MCP / A2A | M16–M17 tests and outputs |
| Structured outputs | JSON evidence contracts |
| Provider abstractions | Foundry fixture provider |
| Evaluation | `agent_evaluation/` |
| Reliability | Reliability harness, VD register |
| Observability | M22 telemetry contract |

---

## Enterprise Platform Engineer

| Competency | Evidence |
| --- | --- |
| CI/CD | `.github/workflows/`, M21 |
| Secure delivery | M19 gate, SECURITY.md |
| Configuration management | Module data dirs, manifests |
| Runtime isolation | Partial VD-M19 |
| Integration contracts | OpenAPI/MCP schemas |
| Operational readiness | M22 gate JSON |

---

## How to use in interviews

Cite **specific paths** (for example `multi_agent/output/scenario_f_multi_agent_operations.json`) and label **local vs native**. See [interview-guide.md](interview-guide.md).
