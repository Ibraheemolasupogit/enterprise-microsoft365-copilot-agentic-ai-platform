# Current-State Microsoft 365 Assessment

**Status:** implemented (synthetic assessment) · tested (engine unit tests)
**Milestone:** M2
**Last updated:** 2026-11-24
**Evidence class:** assumed_synthetic — not a live tenant audit

NOVA Healthcare Services is an established Microsoft 365 organisation. This assessment describes the current estate **before** Copilot adoption and agentic transformation. All inventories, scores and baselines are synthetic fixtures. They are internally consistent and reproducible. They are **not** measured customer outcomes.

Machine-readable inputs live under `assessment/data/`. The engine is `python3 -m assessment.engine`. The deterministic report is `assessment/output/current_state_assessment.json`.

---

## Estate inventory (synthetic)

| Area | Assessment ID | Current-state picture |
| --- | --- | --- |
| Tenant | `NOVA-M2-ESTATE-TENANT` | Hybrid tenant since ~2017; Copilot not enabled; shadow Copilot Studio use |
| Licensing | `NOVA-M2-ESTATE-LICENSING` | E3/E5/F3 mix; **0 Copilot seats** |
| Entra ID | `NOVA-M2-ESTATE-ENTRA` | ~9,120 users; standing privileged roles; PIM off; MFA incomplete |
| Intune | `NOVA-M2-ESTATE-INTUNE` | Corporate Windows mostly managed; shared clinical and BYOD largely unmanaged |
| Collaboration | `NOVA-M2-ESTATE-COLLAB` | Broad Teams/SharePoint footprint with oversharing and weak lifecycle |
| Defender & Purview | `NOVA-M2-ESTATE-SEC-COMP` | Partial Defender coverage; labels and DLP thin; Security Copilot off |
| Power Platform | `NOVA-M2-ESTATE-PP` | Default environment sprawl; no managed environments or CoE |
| Dynamics 365 | `NOVA-M2-ESTATE-D365` | Customer Service and Field Service departmental; Finance pilot |
| Integrations | `NOVA-M2-ESTATE-INT` | Salesforce via nightly CSV; HR joiner batch; EPR remains read-only and out of mutation scope |

---

## Maturity methodology

Scale **0–5** (Absent → Optimising).

1. Each control has an integer score 0–5, or `null` when evidence is `unknown` or `unassessed`.
2. `null` scores are excluded from the mean and are **never** treated as compliant.
3. Dimension score = mean of assessed control scores, rounded to 2 decimal places.
4. Coverage = assessed controls / total controls.
5. Overall maturity = unweighted mean of dimensions that have at least one assessed score.
6. The Copilot readiness gate **fails** when any gap is a deployment blocker, or any control flagged `critical_for_copilot` scores ≤ 1 or lacks evidence.

Implementation: `assessment/engine/scoring.py`. Tests: `tests/test_assessment_engine.py`.

### Scores (engine output)

| Dimension | Score | Coverage |
| --- | --- | --- |
| Tenant administration | 1.00 | 1.00 |
| Identity and access management | 1.25 | 0.80 |
| Zero Trust readiness | 1.75 | 1.00 |
| Endpoint management | 1.75 | 1.00 |
| Collaboration governance | 1.50 | 1.00 |
| Information protection | 0.75 | 1.00 |
| Security operations | 1.00 | 1.00 |
| Business application integration | 1.00 | 1.00 |
| Automation maturity | 1.33 | 1.00 |
| Copilot readiness | 1.00 | 1.00 |
| Agent governance | 0.00 | 0.75 |
| Workforce adoption readiness | 1.50 | 1.00 |
| **Overall** | **1.15** | |

Unassessed (not scored as success): `CTL-IAM-05` managed identities; `CTL-AG-04` MCP/A2A controls.

---

## Copilot readiness

**Readiness gate: failed.** Severity counts: 6 critical, 6 high, 1 medium.

Critical deployment blockers (gap register):

| ID | Finding | Owner |
| --- | --- | --- |
| GAP-01 | SharePoint oversharing | P-IG-01 |
| GAP-02 | Excessive permissions | P-ADM-01 |
| GAP-03 | Uncontrolled external sharing | P-IG-01 |
| GAP-04 | Missing sensitivity labels | P-IG-01 |
| GAP-05 | Insufficient DLP coverage | P-IG-01 |
| GAP-08 | No Copilot licences | P-ARC-01 |

Additional high blockers: Conditional Access (GAP-06), endpoint compliance (GAP-07), knowledge quality is high but not a gate blocker (GAP-09), agent ownership (GAP-10), human approval (GAP-11), data residency / cross-region processing (GAP-12). Operational monitoring (GAP-13) is medium and not a gate blocker.

The prioritised remediation register is generated in the JSON report (`remediation_register`).

---

## Business processes

Seven current processes are documented in `assessment/data/processes/business_processes.json`: employee onboarding, clinical laptop failure, healthcare policy discovery, executive productivity, security incident investigation, procurement and finance approvals, and Salesforce–Dynamics partner coordination. Each records manual hand-offs, duplicated work, bottlenecks and automation opportunities. None of these automations are implemented in M2.

---

## Business-value baseline

Synthetic baselines (fixtures only):

| Metric | Synthetic baseline |
| --- | --- |
| Onboarding lead time | 12 calendar days |
| Device compliance | 0.68 |
| Service desk resolution | 36 hours |
| SLA performance | 0.74 within SLA |
| Knowledge discovery | 22 minutes |
| Procurement cycle | 21 calendar days |
| Administrative workload | 6.5 hours per FTE per week |
| Security investigation effort | 18.5 hours per incident |
| Adoption readiness | 1.5 / 5 |

AB-100 themes applied as **methods**, not claimed returns: AI maturity (this model), use-case prioritisation (H2 policy assistant first), illustrative TCO elements, ROAI formula with `claimed_realised_roai: null`, horizons H1–H3, and prebuilt versus Copilot Studio versus custom agent heuristics. Stakeholder owners are persona IDs.

---

## How to reproduce

```bash
python3 -m assessment.engine
python3 -m unittest discover -s tests -v
./scripts/validate-repo.sh
```

---

## Input to Milestone 3

M3 should treat this report as the current-state baseline: overall maturity 1.15, Copilot gate failed, and remediation ordered by the generated register. Target architecture must not assume labels, DLP, PIM, Copilot licences or agent ownership already exist.
