# CI execution strategy

## Jobs

1. **repository-integrity** — `validate-repo.sh` with skip flags for unittest, milestone modules and delivery gates.
2. **software-quality** — `compileall`, cached pip dependencies, single `unittest discover`.
3. **delivery-gates** — `python3 -m security_assurance`, `python3 -m agent_evaluation` (strict), `python3 -m platform_alm`.

## Remote execution observations

GitHub Actions run `46180846380` (2026-11-28, repository public, `HEAD` `8219590`):

| Job | Outcome | Notes |
| --- | --- | --- |
| repository-integrity | passed | — |
| software-quality | failed | `actions/setup-python` pip cache could not resolve default `requirements.txt` / `pyproject.toml` |
| delivery-gates | skipped | `needs` on failed upstream job |

During that run, hosted runners emitted a **Node.js 20 deprecation warning** (GitHub’s runner Node runtime used by composite JavaScript actions such as `checkout` and `setup-python`). This programme records the warning for traceability only; **no action commit SHA migration** is in scope for the pip-cache correction.

## Pip cache dependency paths

Python dependencies are declared in two manifests only (no repository-root `requirements.txt`):

- `integration/requirements-mcp.txt`
- `multi_agent/requirements-a2a.txt`

When `cache: pip` is enabled on `setup-python`, both paths must appear under `cache-dependency-path` so the cache key matches the installed lockfiles.

## Action pinning

Actions are pinned to immutable commits verified via the GitHub API on 2026-11-28:

- `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683` (v4.2.2)
- `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065` (v5)

`actionlint` is **not** installed locally; structure is validated by parsing workflow markers in `tests/test_m21_completion_audit.py` and manual review.

## Local parity

```bash
./scripts/validate-repo.sh
PYTHONPATH=. python3 -m security_assurance
PYTHONPATH=. python3 -m agent_evaluation
PYTHONPATH=. python3 -m platform_alm
```

## Regression order

Expensive double full-suite order audits are replaced by `tests/test_m21_regression_order.py` (security assurance then focused reliability/isolation tests). Opt-in full order audit remains in `tests/test_m19_targeted_audit.py` with `NOVA_M19_ORDER_AUDIT=1`.