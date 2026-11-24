# Evidence Register

**Last updated:** 2026-11-24  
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
| EV-20261124-02 | M1 | Repository validation checks executable | script output | `scripts/validate-repo.sh` | Local run 2026-11-24: **40 passed, 0 failed**, exit code 0 | Local/CI environment only; no tenant tests; GitHub Actions not yet executed remotely |
| EV-20261124-03 | M1 | Basic CI workflow defined | doc review | `.github/workflows/ci.yml` | Workflow file present | Workflow may not have run on GitHub until remote exists and push occurs |
| EV-20261124-04 | M1 | Foundational ADRs accepted | doc review | `docs/architecture/decisions/` | ADR-001–005 present with Accepted status | Decisions not yet validated by implementation experience |

---

## Pending evidence (not yet claimable)

| Topic | Why pending |
| --- | --- |
| Tenant assessment findings | Milestone 2 not started |
| Copilot pilot outcomes | Milestones 9–10 not started |
| Agent evaluation scores | Milestone 20 not started |
| Business value uplift | Milestone 23 not started; no fabricated percentages |

---

## Evidence hygiene

- Prefer storing evidence under future `evidence/` only when artefacts are non-sensitive.
- Redact secrets from any future exports.
- Mark simulated runs as **simulated** in the Result column.
