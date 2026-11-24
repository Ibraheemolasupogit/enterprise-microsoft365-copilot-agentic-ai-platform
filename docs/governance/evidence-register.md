# Evidence Register

**Last updated:** 2026-11-24 (M3)
**Rule:** Only record evidence that actually exists. Do not invent results.

---

## Evidence entry format

| Field | Description |
| --- | --- |
| Evidence ID | Unique ID (`EV-YYYYMMDD-##`) |
| Milestone | M1–M24 |
| Claim | What assertion the evidence supports |
| Type | doc review · script output · test report · screenshot · config export · other |
| Location | Path or link inside repo |
| Result | Factual outcome |
| Limitations | What it does *not* prove |

---

## Registered evidence

| Evidence ID | Milestone | Claim | Type | Location | Result | Limitations |
| --- | --- | --- | --- | --- | --- | --- |
| EV-20261124-01 | M1 | Repository foundation artefacts exist per charter checklist | doc review | `docs/`, root markdown files | Artefacts created for M1 scope | Does not prove cloud readiness |
| EV-20261124-02 | M1 | Repository validation checks executable | script output | `scripts/validate-repo.sh` | Local run 2026-11-24 after M3: **63 passed, 0 failed**, exit code 0 | Local/CI environment only; no tenant tests; GitHub Actions not yet executed remotely |
| EV-20261124-03 | M1 | Basic CI workflow defined | doc review | `.github/workflows/ci.yml` | Workflow file present | Workflow may not have run on GitHub until remote exists and push occurs |
| EV-20261124-04 | M1 | Foundational ADRs accepted | doc review | `docs/architecture/decisions/` | ADR-001–005 present with Accepted status | Decisions not yet validated by implementation experience |
| EV-20261124-05 | M2 | Synthetic current-state assessment is reproducible | script output | `assessment/output/current_state_assessment.json` | Engine run: overall maturity **1.15**; Copilot readiness gate **failed**; 6 critical / 6 high / 1 medium gaps | Does not prove live-tenant compliance |
| EV-20261124-06 | M2 | Assessment engine unit tests pass | test report | `tests/test_assessment_engine.py` | `python3 -m unittest discover -s tests -v`: **24 tests, OK** (includes M3 traceability) | Local interpreter only |
| EV-20261124-07 | M3 | M3 traceability bundle validates | script output | `assessment/output/m3_traceability_report.json` | Gate still **failed**; 13 gaps mapped; 7 scenarios; blockers=26 from M2 engine | Design-only remediations |
| EV-20261124-08 | M3 | Traceability negative tests pass | test report | `tests/test_traceability.py` | Covered unmapped gaps, cycles, premature Copilot, invalid milestones | Synthetic bundle only |

---

## Pending evidence (not yet claimable)

| Topic | Why pending |
| --- | --- |
| Live tenant assessment findings | M2 fixtures are assumed_synthetic, not Graph exports |
| Copilot pilot outcomes | Milestones 9–10 not started |
| Agent evaluation scores | Milestone 20 not started |
| Business value uplift | Milestone 23 not started; no fabricated percentages |

---

## Evidence hygiene

- Prefer storing evidence under future `evidence/` only when artefacts are non-sensitive.
- Redact secrets from any future exports.
- Mark simulated runs as **simulated** in the Result column.
