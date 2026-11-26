# Copilot Pilot Evaluation Framework

**Status:** design-only
**Milestone:** M9
**Evidence:** `copilot/output/pilot_evaluation_plan.json`, `copilot/output/roai_illustration.json`

---

## Evaluation metrics

| Metric | Purpose |
| --- | --- |
| Task completion time | Efficiency vs baseline |
| Output accuracy | Quality |
| Grounding and attribution | Permission-aware retrieval |
| Correction effort | Human oversight load |
| User satisfaction | Adoption signal |
| Task success | Outcome rate |
| Adoption | Sustained usage |
| Security incidents | Risk |
| Cost per completed task | TCO element |

All metrics default to **measured: false** until a live pilot exists.

## Baseline tasks

1. **TASK-POLICY-FIND** — infection prevention policy discovery (PROC-POLICY).
2. **TASK-EXEC-BRIEF** — operations briefing draft (PROC-EXEC).
3. **TASK-TEAMS-RECAP** — governance meeting recap (PROC-EXEC).

## ROAI and TCO

- `realised_roai` is **null** in all M9 outputs.
- Illustrative estimates require explicit cost inputs; omitting labour rates prevents fabricated savings.
- Sensitivity analysis varies hours-saved assumptions only when TCO is fully specified.

## AB-100 alignment

Horizon tagging (H2 pilot), AI maturity from M2, prebuilt vs custom selection (ADR-006), stakeholder accountability via personas, and benefit double-counting prevention are recorded in `use_case_prioritisation.json`.