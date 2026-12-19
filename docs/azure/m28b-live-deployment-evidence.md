# M28B — Second live deployment session evidence (sanitised)

**Status:** tested (operational session S2) — operator-verified observations; **not** production readiness.

**Deployment ID:** `DEPLOY-M27-20261218-S2`

**Relationship to prior evidence:** [M28A first foundation session](m28a-first-foundation-session-evidence.md) remains authoritative for the 2026-12-12 foundation-only attempt (including initial AcrPull ordering failure and recovery). This document records the **second** authorised live session with full two-stage deployment, ACR publication and external ingress. Historical CI evidence at run [47486035909](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/47486035909) is **unchanged** and is **not** superseded as the M27A.5 assurance anchor.

## Scope

Second live Azure session (UK South): stage-1 foundation, ACR image publication, stage-2 Container App with Easy Auth, operational checks, then authorised teardown. No authentication remediation was performed in M28B.

## Deployment timeline (UTC)

| Event | Timestamp |
| --- | --- |
| Deployment started | 2026-12-18T23:39:04Z |
| Foundation (stage 1) completed | 2026-12-18T23:41:48Z |
| Stage-2 deployment completed | 2026-12-19T01:17:11Z |
| Teardown initiated | 2026-12-19T01:32:55Z |
| Entra app registrations and service principals at zero (verified) | 2026-12-19T01:33:38Z |
| Resource group deletion verified | 2026-12-19T01:54:08Z |

| Duration metric | Value |
| --- | --- |
| Total deployment window (start → RG deletion verified) | **2h 15m 04s** |
| Teardown duration (initiated → RG deletion verified) | **21m 13s** |
| Four-hour operational window (from deployment start) | **Complied** |

## Provisioning and workload lineage

| Item | Result |
| --- | --- |
| Region | **UK South** |
| Foundation modules | **All succeeded** (including **AcrPull** on first pass — no M28A-style nested ordering failure in this session) |
| ACR SKU | **Basic**; administrator account **disabled** |
| Managed identity AcrPull | **Verified** |
| Repository orchestration baseline | Git ref **`feed409`** (`feed409ad6d82d26040f67e9ededf206e7f8ba3d`) |
| Accepted native AMD64 workload source | Commit short **`eddbc97`** (full SHA per [M28A immutable candidate](m28a-first-foundation-session-evidence.md)) |
| Native AMD64 CI run | [48990577081](https://github.com/Ibraheemolasupogit/enterprise-microsoft365-copilot-agentic-ai-platform/actions/runs/48990577081) |
| Deployment image tag (operator) | `nova-agent-workload:m27-deploy-eddbc97` |
| **ACR registry manifest digest** (immutable pin for stage 2) | `sha256:a626be906194d417aac005081343ae0db924d891d2105c8d141d95119143d813` |

### Digest terminology (repository hygiene)

| Term | Meaning | This session |
| --- | --- | --- |
| **linux/amd64 config digest** / CI `container_image_id` | Docker image configuration hash from `docker inspect` on the build host | Established for run **48990577081** at build time; scanned and assured in CI |
| **ACR registry manifest digest** | Immutable manifest returned by the registry after `docker push` | **`sha256:a626be90…43d813`** — authoritative for Container Apps image reference |
| **Mutable tag** | Human-readable pointer (e.g. `m27-deploy-eddbc97`) | Not sufficient alone for ACA pinning |

Prior documentation sometimes abbreviated “digest” without qualifier. **Do not** label the M27A.5 CI config digest (`sha256:40b05ece…2d120c`, run 47486035909) as the live registry manifest digest. The **eddbc97** CI lineage and the **post-push manifest** above are the deployment chain for S2; byte continuity is operator-verified via import, push and manifest resolution — not assumed equal across rebuilds.

## Security and runtime (verified — partial acceptance)

| Control / observation | Result |
| --- | --- |
| Entra application model | **Single-tenant** application |
| User assignment | **Enterprise application assignment required** |
| Role assignment | **One** authorised **Employee** role assignment |
| Easy Auth | **Verified** before enabling external ingress |
| HTTPS | **Required**; insecure ingress **disabled** |
| Unauthenticated access | **HTTP 401** (expected rejection) |
| Health and readiness endpoints | **Passed** |
| Runtime mode | **Cloud** runtime with **ephemeral** persistence confirmed |
| Scale | Minimum replicas **0**; maximum replicas **1** |

**Not claimed in M28B:** successful **authenticated** interactive application access, governed agent UI sessions under Entra identity, or satisfaction of validation criterion **V-04** / **V-LIVE-02**.

## Outstanding authentication defect (M29 investigation)

| Observation | Status |
| --- | --- |
| Microsoft Entra account selection presented | **Observed** |
| Subsequent application access | **`CLOUD_AUTHENTICATION_REQUIRED`** |
| Protected endpoint browser access | **HTTP 401** |
| Root cause | **Unconfirmed** |

**M29 investigation themes (design-only in M28B):** Easy Auth session establishment, trusted identity header handling (`X-MS-CLIENT-PRINCIPAL`), role-claim normalisation, cloud dashboard integration.

No authentication implementation changes were made in M28B.

## Teardown, preservation and FinOps

| Check | Result |
| --- | --- |
| Remaining active NOVA deployment resources | **Zero** |
| Unrelated existing resource groups | **Preserved** |
| December cumulative reported Azure expenditure | **£0.04 GBP** (preliminary) |
| Configured monthly budget | **£2.00 GBP** |
| Preliminary budget utilisation | **2%** |
| Final billing reconciliation | **Outstanding** |
| Budget enforcement | Azure budget is **not** a hard spending cap |

## Evidence limitations

- No committed Azure portal screenshots or tenant identifiers.
- Azure Monitor query exports and genuine HTTPS screenshots for **V-EV-01** / **V-EV-03** remain **outstanding** unless added under separate authorised capture.
- Authenticated user journeys remain **unverified** due to the defect above.
- Invoice-grade cost reconciliation is **outstanding**.

Machine-readable index: [`azure_deployment/output/m28b_live_deployment_evidence.json`](../../azure_deployment/output/m28b_live_deployment_evidence.json).