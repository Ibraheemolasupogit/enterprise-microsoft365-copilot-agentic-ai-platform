# Publication security audit record

**Status:** implemented (pre-publication hardening)
**Baseline HEAD (pre-hardening reference):** `0283390d00bbe992a033b45dcca301d967db3165`
**Gitleaks version:** 8.30.1
**Original scan scope:** All 15 Git commits at baseline (~3.84 MB)
**Original finding count:** 17 (`generic-api-key`, exit code 1)

---

## Classification totals (baseline scan)

| Classification | Count |
| --- | ---: |
| Confirmed false positive (non-secret identifiers and checksums) | 13 |
| Synthetic test credential (historical, non-production HMAC material) | 2 |
| Historical security configuration weakness (predictable committed CI literals — remediated in active tree) | 2 |

---

## Active signing-key remediation

| Control | Implementation |
| --- | --- |
| CI job boundary | `scripts/provision_ephemeral_delegation_signing_key.py` uses `secrets.token_hex(32)` once per GitHub Actions job (`software-quality`, `delivery-gates`). |
| Masking | Workflow evaluates a shell snippet that calls `::add-mask::` before writing `GITHUB_ENV`. |
| Subprocess sharing | Single `NOVA_A2A_DELEGATION_SIGNING_KEY` per job via `GITHUB_ENV`; all steps in that job inherit the same material (no regeneration between sign and verify). |
| Tests | `tests/test_m21_regression_order.py` uses per-test `secrets.token_hex` and passes one env dict to nested subprocesses. |
| Evidence outputs | Generated keys are never written to JSON artefacts or committed logs by design. |
| Predictable literals | Removed from active `.github/workflows/ci.yml` and M21 regression-order test. |

---

## Runtime signing-key safeguards

- `DelegationEnvelopeAuthority._sign` and `verify` **fail closed** when `NOVA_A2A_DELEGATION_SIGNING_KEY` is unset (`DELEGATION_SIGNING_KEY_REQUIRED`).
- Task-access envelopes follow the same pattern (`task_access_envelope.py`).
- Local bootstrap may supply ephemeral keys via `multi_agent/security/runtime_bootstrap.py` when unset (synthetic simulation only — not Entra trust).
- Documented lifecycle: [delegation-signing-lifecycle.md](../security/delegation-signing-lifecycle.md).

---

## Historical Gitleaks exceptions (`.gitleaksignore`)

Seventeen **exact fingerprints** from the baseline scan are recorded. Rationale by group:

### Incident recovery identifiers (M22 — four fingerprints)

Synthetic incident catalogue keys (`INC-2-ambiguous-mutation`, `INC-6-gate-failure`) in `enterprise_operations/recovery.py` and `enterprise_operations/output/incident_recovery_evidence.json`. Business correlation labels, not authentication material.

### OpenAPI artefact SHA-256 checksums (six fingerprints)

Hex digests of `integration/rest/openapi.yaml` in ALM and operations output JSON. Verified as file integrity hashes via `platform_alm/release_manifest.py`, not API keys.

### Historical A2A signing literals (four fingerprints)

Committed `SYNTHETIC-*` CI and test literals in past commits. Synthetic local HMAC only; no external trust anchor. Active tree no longer uses predictable CI literals; exceptions preserve history without disabling rules.

### Scenario traceability labels (three fingerprints)

Default or fixture `scenario_key` strings (`m17-a2a-delegation`, `SCEN-G-partner-coordination-m16`). Programme scenario identifiers, not secrets.

---

## Dependency vulnerability audit status

| Item | Status |
| --- | --- |
| Audit date (UTC) | 2026-11-28 |
| Scanner | `pip-audit` **2.10.1** (isolated venv `/tmp/nova-security-audit.cAB4eK/`) |
| Scope | `integration/requirements-mcp.txt`, `multi_agent/requirements-a2a.txt` |
| Pre-remediation | `mcp==1.28.1` — **5** CVEs; exit code **1** |
| Post-remediation | `mcp==1.30.0` — **0** reported CVEs on pinned manifests; exit code **0** |
| Transitive dependency lock / SBOM | Still partial — no full lockfile |
| Automated vulnerability scan in CI | **Not in GitHub Actions** — ALM artefact `dependency_vulnerability_scan_performed: false` unchanged until CI authorisation |
| Advisory applicability | Repository uses **stdio MCP** and loopback REST; CVEs for Streamable HTTP sessions, HTTP redirect credential leakage, OAuth client redirection and HTTP bearer audience were **not in active local transport paths**, but pin upgrade closes scanner findings and hardens any future HTTP client use |

---

## Personal Git author metadata

All baseline commits expose author email `ibraheemolasupo@yahoo.com`. **Not altered** in this hardening pass (no history rewrite). Remains a publication privacy consideration.

---

## Remaining limitations

- Gitleaks may still flag new unreviewed patterns; only the 17 verified fingerprints are ignored.
- Personal email in Git history until owner authorises metadata rewrite.
- Licence not selected; no remote publication performed.
- Programme gates unchanged: 26 rollout blockers, 13 organisational gaps, native deployment denial, M19–M24 independent gates, M4 canonical checksum and M2 maturity 1.15 preserved.
- Incident recovery scope is **M22** (not M25).

---

## Verification reference

| Scan mode | Command notes | Result |
| --- | --- | --- |
| Full Git history | `gitleaks detect --source . --redact=100 --exit-code=1` | 17 commit-scoped fingerprints in `.gitleaksignore`; exit **0** when clean |
| Working tree | `gitleaks detect --source . --no-git --redact=100 --exit-code=1` | 13 commit-less fingerprints in `.gitleaksignore`; exit **0** when clean |
| Exit-code capture | Run without shell pipelines; pipelines mask `gitleaks` exit status | With unreviewed leaks, exit **1** (default intent) |

**Ignore register:** 17 historical (commit-scoped) + 13 working-tree (commit-less) verified non-secret fingerprints (**30 total**). No rule or path exclusions.

**Prior exit-code inconsistency:** Running `gitleaks ... | tail` surfaced `tail`’s exit status (0), not Gitleaks’s. Use `--exit-code=1` and capture `$?` directly (no pipelines).

---

## Portfolio evidence tracking (corrective audit)

M24 committed three portfolio JSON snapshots while `validate-repo.sh` rejected tracked `portfolio_assurance/output/*.json`, contradicting M19/M21 committed `*/output/` practice. Policy: track exactly those three curated files; reject other tracked JSON under `portfolio_assurance/output/`. See [curated-evidence-snapshots.md](curated-evidence-snapshots.md).

| Active signing literals | — | No hits in `.github/workflows/ci.yml` or `tests/test_m21_regression_order.py` on working-tree scan |

Re-run Gitleaks after any change; do not extend `.gitleaksignore` without classification. Full regression and `scripts/validate-repo.sh` results are recorded in the hardening completion report (not committed automatically).
