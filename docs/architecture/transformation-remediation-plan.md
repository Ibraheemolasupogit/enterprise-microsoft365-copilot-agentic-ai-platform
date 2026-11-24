# Transformation and Remediation Plan

**Status:** design-only (planned remediations)
**Milestone:** M3
**Last updated:** 2026-11-24
**Machine-readable source:** `assessment/data/m3/remediation_plan.json`

M2 gaps are **not** closed because this milestone designs the response. Every item has `remediated: false`.

---

## Baseline from M2 (engine-derived)

Run `python3 -m assessment.engine` or read `assessment/output/current_state_assessment.json`. At M3 authoring:

- Overall maturity: loaded from report at validation time
- Copilot readiness gate: **failed**
- Unassessed controls remain visible: `CTL-IAM-05`, `CTL-AG-04` (coverage items `REM-COV-*`)

**Assessment coverage metric (IAM dimension example):** IAM controls 4/5 assessed, coverage 0.80 — unassessed control excluded from mean per methodology.

---

## Remediation mapping

All **13** M2 gaps map to `REM-GAP-*` items. Deployment blockers additionally roll up to **REM-GATE-COPILOT**. Coverage items address unassessed controls.

Each remediation item includes:

- Target control
- Remediation action (extends M2 gap text where applicable)
- Accountable owner (persona from M2)
- Dependencies (acyclic — validated by traceability engine)
- Implementation milestone (M4–M24)
- Acceptance criteria and required evidence (placeholders until implementation)
- Residual risk
- `remediated: false`

**Priority order** follows M2 gap severity and engine `remediation_register` ordering for gaps; gate item depends on all blocker remediations.

---

## Traceability validation

```bash
python3 -m assessment.engine.traceability
```

Checks include: unmapped gaps/blockers, invalid milestones, missing owners, dependency cycles, premature Copilot waves, missing acceptance/evidence fields, component status labels.

Output: `assessment/output/m3_traceability_report.json`

---

## Explicit non-claims

- Designing remediation does **not** change M2 scores.
- `readiness_gate_passed` remains false until future milestones attach evidence and re-run the M2 engine against updated fixtures or live exports (synthetic only in repo).

---

## Related artefacts

- M2 gaps: `assessment/data/gaps/copilot_readiness_gaps.json`
- Adoption gating: [Adoption strategy](../adoption/adoption-strategy.md)