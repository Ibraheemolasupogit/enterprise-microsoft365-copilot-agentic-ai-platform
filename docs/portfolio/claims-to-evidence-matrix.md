# Claims-to-evidence matrix

**Status:** implemented
**Machine-readable export:** [portfolio_assurance/output/claims_to_evidence_matrix.json](../../portfolio_assurance/output/claims_to_evidence_matrix.json) (produced when `python3 -m portfolio_assurance` runs)
**Seed claims:** [portfolio_assurance/data/claims_matrix.json](../../portfolio_assurance/data/claims_matrix.json)

Every **quantitative** statement in the README and [executive-case-study.md](executive-case-study.md) must appear below or in the generated JSON.

---

## Organisational and readiness claims

| Claim ID | Statement | Milestone | Evidence path | Verified by |
| --- | --- | --- | --- | --- |
| ORG-MATURITY | Organisational maturity **1.15/5** | M2 | `assessment/output/current_state_report.json` | `assessment.engine`, M24 checks |
| ORG-GAPS | **13** organisational gaps | M2 | `assessment/output/current_state_report.json` | assessment engine |
| COPILOT-BLOCKERS | **26** Copilot readiness blockers | M2 | `assessment/output/copilot_readiness_assessment.json` | M2 gate logic |
| EMP-POP | **48** synthetic employees | M4 | `enterprise/output/manifest.json` | enterprise validator |
| ONBOARD-DAYS | Onboarding **12 days** baseline | M2 | `assessment/output/current_state_report.json` | assessment |
| ENDPOINT-COMP | Endpoint compliance **68%** | M2 | `assessment/output/current_state_report.json` | assessment |
| SLA | SLA attainment **74%** | M2 | `assessment/output/current_state_report.json` | assessment |
| KNOWLEDGE-TIME | Knowledge discovery **22 min** | M2 | `assessment/output/current_state_report.json` | assessment |
| PROCUREMENT | Procurement cycle **21 days** | M2 | `assessment/output/current_state_report.json` | assessment |
| ADMIN-EFFORT | Admin effort **6.5 h/FTE/week** | M2 | `assessment/output/current_state_report.json` | assessment |
| SEC-INCIDENT | Security incident effort **18.5 h** | M2 | `assessment/output/current_state_report.json` | assessment |
| ADOPT-MATURITY | Adoption maturity **1.5/5** | M2/M23 | `business_transformation/output/business_baseline_catalogue.json` | M23 models |

---

## Financial claims (forecast)

| Claim ID | Statement | Milestone | Evidence path |
| --- | --- | --- | --- |
| TCO-3Y | Three-year TCO **£1,255,180** | M23 | `business_transformation/output/tco_model.json` |
| CAPEX | One-time **£542,080** | M23 | `business_transformation/output/financial_model.json` |
| OPEX-ANN | Annual recurring **£237,700** | M23 | `business_transformation/output/financial_model.json` |
| BENEFIT-CASH | Annual cashable benefit **£4,665.60** | M23 | `business_transformation/output/financial_model.json` |
| BENEFIT-CAP | Capacity **1,281.84 h/year** | M23 | `business_transformation/output/financial_model.json` |
| ROI | ROI **~−98.88%** (3y undiscounted) | M23 | `business_transformation/output/financial_model.json` |
| ROAI | ROAI **~−97.3%** | M23 | `business_transformation/output/financial_model.json` |
| NPV | NPV **−£1,164,983.74** at 6% | M23 | `business_transformation/output/financial_model.json` |
| PAYBACK | Payback not reached | M23 | `business_transformation/output/financial_model.json` |
| BOUNDED-TCO | Bounded option **£379,820** TCO | M23 | `business_transformation/output/financial_model.json` |
| PILOT-SEATS | Pilot **12 seats** (design) | M9/M23 | `copilot/output/pilot_cohort_proposal.json`, M23 gate |
| COPILOT-SEATS-ACTUAL | Actual Copilot assignments **0** | M2/M23 | readiness + business gate JSON |
| REALISED-ROI | Realised ROI **null** | M23 | `business_transformation/output/financial_model.json` |
| REALISED-ROAI | Realised ROAI **null** | M23 | `business_transformation/output/financial_model.json` |

---

## Integrity claims

| Claim ID | Statement | Evidence |
| --- | --- | --- |
| M4-CHECKSUM | Canonical dataset checksum unchanged | `enterprise/output/manifest.json` |
| M20-GATE | M20 evaluation gate passed; zero unauthorised business effects | `agent_evaluation/output/evaluation_readiness_gate.json` |
| M19-GATE | Local security assurance gate | `security_assurance/output/local_security_readiness_assessment.json` |

---

## Usage

1. Edit narrative docs only after verifying claim IDs in evidence JSON.
2. Re-run `PYTHONPATH=. python3 -m portfolio_assurance` to refresh the machine-readable matrix.
3. Failed `check_financial_claims` or `check_m2_gate_unchanged` indicates narrative drift — fix docs or restore canonical outputs, never invent values.
