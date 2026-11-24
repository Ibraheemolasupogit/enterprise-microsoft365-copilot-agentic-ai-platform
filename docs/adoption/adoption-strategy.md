# Adoption Strategy

**Status:** design-only
**Milestone:** M3
**Last updated:** 2026-11-24
**Machine-readable waves:** `assessment/data/m3/adoption_waves.json`

Adoption follows **gated waves**. No Copilot rollout may bypass the M2 readiness gate (validated by traceability tooling). Framework themes draw on Microsoft Cloud Adoption Framework, Power Platform Well-Architected, Dynamics Success by Design, and AB-100 adoption governance — **methods only**, no fabricated ROAI.

---

## Wave summary

| Wave | Name | Copilot enabled | Primary milestones |
| --- | --- | --- | --- |
| WAVE-0 | Security and governance remediation | No | M6–M8 |
| WAVE-1 | M365 platform readiness | No | M5 |
| WAVE-2 | Controlled Copilot pilot | Yes (gated) | M9–M10 |
| WAVE-3 | Knowledge agents | Yes (gated) | M11 |
| WAVE-4 | Governed transactional agents | No | M12, M19 |
| WAVE-5 | Connected business applications | No | M13–M15 |
| WAVE-6 | Multi-agent operations | No | M16–M18 |
| WAVE-7 | Broader adoption and optimisation | Yes (gated) | M22–M23 |

WAVE-2 entry requires `m2_copilot_readiness_gate_passed` and **REM-GATE-COPILOT** evidence.

---

## Flagship NOVA scenarios

| Process | Wave | Personas | Objectives |
| --- | --- | --- | --- |
| Employee onboarding | WAVE-4 | P-ADM-01, P-OPS-01 | O1, O3 |
| Clinical laptop failure | WAVE-4 | P-ADM-01, P-NUR-01 | O1, O3 |
| Healthcare policy discovery | WAVE-3 | P-IG-01, P-NUR-01 | O2 |
| Executive productivity | WAVE-2 | P-OPS-01 | O2 |
| Security incident investigation | WAVE-6 | P-SEC-01 | O1, O3 |
| Procurement and finance approvals | WAVE-5 | P-OPS-01 | O4 |
| Salesforce–Dynamics partner coordination | WAVE-5 | P-SVC-01, P-ARC-01 | O4 |

Process definitions remain in M2 fixtures (`assessment/data/processes/business_processes.json`).

---

## Stakeholder accountability (AB-100 theme)

| Role | Accountability |
| --- | --- |
| P-IG-01 | Purview, DPIA, human approval, sharing |
| P-SEC-01 | Zero Trust, SOC monitoring |
| P-ADM-01 | Tenant, endpoint, access reviews |
| P-ARC-01 | Architecture, licensing, agent ownership |
| P-OPS-01 | Knowledge curation, operational scenarios |
| Business process owners | Each flagship scenario acceptance |

---

## Value and cost governance

- **TCO:** illustrative elements in M2 baseline — funding approval required before Copilot seats.
- **ROAI:** formula defined; `claimed_realised_roai` remains null until M23 measurement evidence exists.
- **Horizons:** H1 foundation (WAVE-0/1), H2 Copilot (WAVE-2/3), H3 agents and apps (WAVE-4–7).

---

## Change management

Training and adoption readiness remain low in M2 (`DIM-ADOPTION` 1.5). Target: formal curriculum before WAVE-2, champion network per wave, and feedback loops into agent evaluation (M20).

---

## Related artefacts

- [Target enterprise architecture](../architecture/target-enterprise-architecture.md)
- [Transformation remediation plan](../architecture/transformation-remediation-plan.md)
- `assessment/output/m3_traceability_report.json`