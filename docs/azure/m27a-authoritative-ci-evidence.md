# M27A authoritative native AMD64 CI evidence

**Status:** tested (GitHub Actions); **not** live Azure deployment.

## Authoritative successful run

| Field | Value |
| --- | --- |
| Workflow | [`.github/workflows/container-assurance-amd64.yml`](../../.github/workflows/container-assurance-amd64.yml) |
| Run | [47486035909](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/47486035909) |
| Job | 145567779903 |
| Git commit | `068408d04d1a1a3fe792290d3709374055f1f00b` (`validation/m27-native-amd64`) |
| Container image (linux/amd64 **config digest** — not ACR manifest) | `sha256:40b05ece6698fc9e10fbb88234de03373c42796c92495246890a0717502d120c` |
| Evidence artefact | `m27a-native-amd64-evidence` (ID **15919500523**; expires **2027-01-04**) |
| ZIP digest (verified) | `ceb4d49d85fe786d5f8d713d489c68eaa6309897fac2c26e8cf6ac42c7b2ba5a` |

Machine-readable index: [`azure_deployment/output/m27a_authoritative_ci_evidence.json`](../../azure_deployment/output/m27a_authoritative_ci_evidence.json).

## Off-repository archive

The workflow ZIP is preserved **outside** the Git repository (not committed):

`~/Desktop/GitHub_repository/m27a5-ci-evidence-archive/`

Integrity was verified against the ZIP bytes reported by GitHub (`shasum -a 256`). Raw scanner JSON and full `ci-validation.log` remain in that archive only.

## Prior failed CI run (historical)

| Field | Value |
| --- | --- |
| Run | [47485216614](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/47485216614) |
| Git commit | `0c0b2745ffc6906cae47c41910d353d66dd11550` |
| Failure | Container runtime assurance (`AttributeError` parsing agent workflow JSON) after passing Trivy and pip-audit |
| Summary | [`azure_deployment/output/m27a_failed_ci_assurance_summary.json`](../../azure_deployment/output/m27a_failed_ci_assurance_summary.json) |

## Security and regression snapshot (curated)

| Check | Result |
| --- | --- |
| Trivy image (HIGH, CRITICAL) | exit **0**; **0** unique CRITICAL; **11** unique HIGH (no fix version); **47** row count |
| Trivy Dockerfile | exit **0** |
| pip-audit | exit **0**; **0** vulnerabilities on audited manifests |
| Security deployment gate | not breached |
| Container runtime assurance | passed (native AMD64) |
| Unit regression | **613** collected; **609** passed; **4** skipped; exit **0** (executed twice in-job) |
| `validate-repo.sh` | **369** passed; **0** failed; exit **0** (`NOVA_DELIVERY_REGRESSION_VERIFIED=1`) |

### Skipped unit tests (four)

1. **M19 cross-order audit** (two tests) — requires `NOVA_M19_ORDER_AUDIT=1`; optional ordering stress, not a delivery blocker.
2. **M25 live Azure auth** (two tests) — `skipTest` when CI has no authenticated `az`; offline preflight remains evidenced separately.

### Trivy database timing (from CI log)

- Vulnerability DB download completed: **2026-12-05T05:53:46Z** (`mirror.gcr.io/aquasec/trivy-db:2`)
- Checks bundle download: **2026-12-05T05:53:48Z**

## Committed curated mirrors

These files are rebinding snapshots for portfolio review; they must match run **47486035909**:

- `azure_deployment/output/m26_security_scan_summary.json`
- `azure_deployment/output/m26_container_runtime_evidence.json`
- `azure_deployment/output/m26_residual_security_risk.json` (residual HIGH count **11** for CI image)
- `azure_deployment/output/m26_assurance_gate.json` (container and security sections bound to CI image digest)

Local Apple Silicon `linux/amd64` emulation and the M27A.2 local image `sha256:82de8cee…` are **superseded** for assurance purposes.

## Deployment image continuity

The CI-built image was **not** retained after the job (no registry push in M27A). A future authorised stage must:

1. Build and assure on native AMD64 using the same orchestration script.
2. Record `container_image_id` from `image_provenance.json`.
3. Push to ACR only when authorised, then pin Container Apps to the **registry manifest digest**.

Rebuilding without pinning does **not** guarantee an identical digest. See `NOVA_DEPLOY_MODE=publish-image` in [`m27-two-stage-deployment.md`](m27-two-stage-deployment.md).

## Maintenance debt (non-blocking)

GitHub Actions may emit **Node.js 20 deprecation** warnings for older action runtimes. Recorded for backlog hygiene; not treated as an assurance root cause unless a step fails.