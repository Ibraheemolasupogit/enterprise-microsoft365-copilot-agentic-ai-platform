# Residual limitations and verification debt

**Status:** implemented
**Registers:** [risk-register.md](../governance/risk-register.md), [verification-debt-register.md](../governance/verification-debt-register.md)

M24 consolidates honest limitations. Closure is **not** forced for partially closed verification debt.

---

## Partially closed verification debt (preserved)

| ID | Topic | Owner |
| --- | --- | --- |
| VD-M17-RETRY-EXHAUSTION-A2A | A2A read retry vs mutation policy | R-02 |
| VD-M17-DUPLICATE-DELEGATION | Duplicate delegation suppression | R-30 |
| VD-M19-RUNTIME-ISOLATION | Concurrent evaluation worker isolation | R-30 |

---

## Native and operational limitations

| Limitation | Notes |
| --- | --- |
| Full distributed correlation propagation | Unverified end-to-end |
| Reconstructed scenario trace relationships | Scenario B is linked milestones |
| Subprocess telemetry export | Partial |
| Native Microsoft 365 integration | Unverified |
| Native Copilot Studio deployment | Unverified |
| Native Power Platform solution import | Unverified |
| Native Dynamics 365 deployment | Unverified |
| Native Salesforce integration | Unverified |
| Native Foundry and Fabric deployment | Unverified |
| Native monitoring (Azure Monitor/Sentinel) | Unverified |
| Remote GitHub Actions execution | Unverified unless fork enabled |
| Full transitive dependency locking | Not complete |
| Dependency vulnerability scanning | Limited |
| Cryptographic release signing | Not implemented |
| GitHub branch protection | Reference-only |
| Actual production SLO attainment | Unverified |
| Actual business adoption | Unverified |
| Actual realised ROI and ROAI | **Unavailable (null)** |

---

## Organisational baseline unchanged

Local engineering does **not** demonstrate improvement to:

- Maturity **1.15/5**
- **26** Copilot blockers / **13** gaps
- Onboarding **12 days**, compliance **68%**, SLA **74%**, etc.

---

## Financial model honesty

- Flagship three-year TCO **£1,255,180** with **negative NPV**
- Payback **not reached**; break-even adoption **infeasible** under assumptions
- Official Microsoft list prices **unverified** unless dated authoritative evidence added later
- **Zero** Copilot assignments; **12-seat** pilot is design only

---

## Historical failure artefacts

Failure diagnostic JSON may remain in the tree for provenance. Read `passed` flags and timestamps — do not assume stale failure reports reflect current release status.

---

## Scenario demonstration boundaries

- **Scenario B** — not one continuous native workflow
- **Scenario F** — deterministic providers; not live LLM mesh
- No fabricated attack-prevention statistics
- No fabricated application screenshots

---

## Next engineering actions (if authorisation granted)

1. Authorised dev tenant with Purview + Intune remediation measurements.
2. Pilot Copilot seats with adoption instrumentation.
3. Close VD items with new automated tests only.
4. Re-run M23 financial model with verified licence pricing.
