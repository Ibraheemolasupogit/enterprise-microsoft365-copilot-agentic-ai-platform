# ADR-033: Enterprise adoption, business value and governed rollout

**Status:** Accepted (M23)
**Date:** 2026-11-28
**Related:** ADR-002, ADR-006, ADR-019, ADR-032

## Context

NOVA requires an evidence-driven adoption and business-value framework that supports executive investment decisions without fabricating realised returns, licensing prices or pilot outcomes. Microsoft 365 remains the architectural centre. M2 preserved maturity **1.15/5** and a failed Copilot gate with **26 blockers**. Independent M19–M22 gates must remain intact.

## Decision

1. Introduce **`business_transformation`** as the local adoption, financial modelling and rollout planning package, reusing M2 baselines, M3 adoption waves, M9 pilot design, M20 evaluation evidence and M22 operating posture.
2. Publish a **versioned business baseline catalogue** that distinguishes synthetic organisational baselines from local engineering measurements.
3. Implement **executable** prioritisation, TCO, benefit, ROI and ROAI models in GBP pence with explicit estimation labels; realised ROI/ROAI remain null.
4. Maintain **separate decision outcomes** for business case completeness, investment attractiveness, pilot preparation, pilot authorisation and enterprise rollout authorisation.
5. Extend the **M18 custom application** with a bounded business-value dashboard view — not a second enterprise application.
6. Preserve **failed Copilot rollout readiness** and **zero authorised pilot participants** until native remediation and human authorisation exist.

## Consequences

- A complete local business case does not authorise Copilot seats or production rollout.
- Forecast benefits must never be presented as realised savings.
- Licensing references cite official Microsoft documentation where prices are unverified.

## Alternatives considered

- Standalone BI or ROI spreadsheet — rejected (breaks reproducibility and gate integration).
- Single unconditional approval flag — rejected (hides blocked pilot despite complete design).