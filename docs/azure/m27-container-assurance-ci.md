# M27 native AMD64 container assurance (authoritative CI path)

Local `linux/amd64` emulation on Apple Silicon is **closed** for assurance troubleshooting. The authoritative environment is **GitHub Actions `ubuntu-latest`** (native AMD64).

## Workflow

- File: `.github/workflows/container-assurance-amd64.yml`
- Trigger: **`workflow_dispatch`** and **`push`** to `validation/m27-native-amd64` only (no Azure deploy coupling)
- Orchestration: `scripts/ci-native-amd64-container-validation.sh`
- Permissions: `contents: read` only

## Execution sequence

1. Checkout **exact** `github.sha` (pinned `actions/checkout` SHA).
2. Record **pre-build** provenance → `ci-artifacts/native-amd64/image_provenance.json`.
3. Build `nova-agent-workload:m26-hardened` for `linux/amd64` from the checked-out tree.
4. Record **post-build** `container_image_id` (immutable digest for this run).
5. Trivy **v0.77.0** (release tarball + `sha256sum` verify, DB refresh + image + Dockerfile) → `scanner-raw/` (artifact only).
6. Syft **v1.57.2** (release tarball + checksum verify) SBOM → `scanner-raw/syft_sbom.json`.
7. `pip-audit` on MCP/A2A requirements.
8. Curated `m26_security_scan_summary.json` in artifact dir (bound to **CI image ID**), including fail-closed Dockerfile **HIGH/CRITICAL** `Status: FAIL` handling (not exit-code alone).
9. `m26-container-runtime-assurance.sh` with `NOVA_CI_NATIVE_AMD64=1`.
10. Full unit regression (`python3 -m unittest discover -s tests`).
11. `./scripts/validate-repo.sh` with `NOVA_DELIVERY_REGRESSION_VERIFIED=1`.
12. When **all** gates pass: `docker save` → gzip → SHA-256 + `deployment_candidate_provenance.json` under `deployment-candidate/` (exported image only on success).

The job **fails** if any mandatory step fails. Diagnostic evidence uploads **`if: always()`** via `ci-artifacts/native-amd64/` (excluding the deployment image tarball). The accepted deployment image uploads as **`m27-deployment-candidate-image`** (**7-day** retention) **`if: success()`** only. Import design: [m27-deployment-image-import.md](m27-deployment-image-import.md).

## Image provenance

- **Authoritative CI pass (M27A.5):** GitHub Actions run [47486035909](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/47486035909) at commit `068408d04d1a1a3fe792290d3709374055f1f00b` produced `sha256:40b05ece6698fc9e10fbb88234de03373c42796c92495246890a0717502d120c` (linux/amd64 **config digest**). Curated index: [`m27a-authoritative-ci-evidence.md`](m27a-authoritative-ci-evidence.md).
- **Live deployment workload (S2, M28B):** Native AMD64 run [48990577081](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/48990577081) at commit **`eddbc97`** — ACR **registry manifest** after push recorded in [`m28b-live-deployment-evidence.md`](m28b-live-deployment-evidence.md). Do not equate either digest string with the other without push-time verification.
- Local reference (M27A.2): `sha256:82de8cee760872dcbdc634f4ab0cf3b29ca18de2fe6560e41653c592923b99b2` — **superseded**; not assumed equal to CI output.
- CI binds scan, SBOM and runtime evidence to the **actual** `container_image_id` in `image_provenance.json`.
- Fields recorded: Git SHA, Dockerfile base digest, platform, build timestamps, Trivy DB download time.
- After M27C.1c, a **successful** native AMD64 run retains the validated image as a downloadable workflow artifact for Mac import (`docker load`) before authorised ACR push — see [m27-deployment-image-import.md](m27-deployment-image-import.md).

## Committed gate evidence

CI writes **ephemeral** mirrors under `ci-artifacts/` and (during the job only) may copy summaries into `azure_deployment/output/` for in-runner gate evaluation. **Do not** commit CI mirrors to `main` to manufacture a pass; merge only after human review of green artifacts.

## Branch recommendation

Use temporary branch `validation/m27-native-amd64` for the isolated validation commit (handoff only — create via commands in M27A.3 report).

## Operational notes (non-blocking)

GitHub Actions may emit **Node.js 20 deprecation** warnings for older action runtimes. This is recorded for backlog hygiene only; it is **not** treated as a container runtime assurance root cause unless a job step explicitly fails on it.