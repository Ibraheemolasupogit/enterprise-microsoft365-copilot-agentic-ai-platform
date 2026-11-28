# CI/CD gap assessment (M21)

**Status:** implemented (local assessment)
**Machine-readable:** `platform_alm/output/ci_cd_gap_assessment.json`

## Baseline (pre-M21)

- One workflow job executed `validate-repo.sh`, full `unittest`, and every milestone `python -m` module sequentially.
- Duplicate `pip install` for the A2A SDK.
- Conflicting `NOVA_A2A_DELEGATION_SIGNING_KEY` values in one job.
- No M20 strict gate step distinct from diagnostic output.
- No release manifest, promotion policy or environment contract validation in CI.

## M21 remediations

- Split jobs: repository integrity (structure), software quality (regression + compile), delivery gates (M19, M20, M21).
- pip cache on Python jobs.
- `validate-repo.sh` supports skip flags for CI job splitting (`NOVA_VALIDATE_SKIP_UNITTEST`, `NOVA_VALIDATE_SKIP_MILESTONE_MODULE_EXEC`, `NOVA_VALIDATE_SKIP_DELIVERY_GATES`).
- `platform_alm` publishes gate results and release evidence.

## Honesty

- Workflow YAML exists locally; **no GitHub-hosted run is claimed** unless evidenced in the evidence register after authorised remote push.
- Dependency vulnerability scanning is **not available** in local toolchain — limitation recorded, not fabricated.