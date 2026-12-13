# M28A — First live foundation session evidence (sanitised)

**Status:** tested (operational session) — synthetic narrative from operator-reported outcomes; no fabricated portal screenshots.

## Scope

First authorised Azure **foundation-only** session for environment `m27-demo` (UK South). No container application, no public endpoint, no ACR image push.

## Timeline (UTC)

| Event | Timestamp |
| --- | --- |
| Foundation provisioning initiated | 2026-12-12T16:02:31Z |
| Authorised operational window target | Four hours from initiation (exceeded) |
| Teardown initiated | 2026-12-12T23:14:14Z |
| Resource group deletion verified | 2026-12-12T23:39:36Z |

## Provisioning outcome

| Item | Result |
| --- | --- |
| Initial subscription deployment | **Failed** — nested `acrPullDeploy` referenced registry before ACR was provisioned |
| Recovery | Targeted redeploy of `acr-pull-role.bicep` after ACR available — **succeeded** |
| Registry-scoped AcrPull | **Verified** for user-assigned workload identity |
| ACR admin user | **Disabled** (Basic SKU, admin off) |
| Foundation resources (post-recovery) | Four resources reached successful states |
| Application / ingress | **Not deployed** |
| ACR image publication | **Not performed** |

## Teardown and preservation

| Check | Result |
| --- | --- |
| Tagged NOVA resources remaining | **Zero** reported active |
| Pre-existing resource groups (two) | **Preserved** |
| Deletion confirmation | Resource group **absent** after poll (not CLI wait alone) |

## Cost and budgets (preliminary)

| Item | Value |
| --- | --- |
| Preliminary Cost Management spend | **£0.01 GBP** (reported) |
| Existing monthly budget | **£2** (unchanged by this milestone) |
| Final accrued cost | **Unverified** — requires billing reconciliation |

**Note:** Deployment window and budget alerts are operational guardrails; they are **not** enforceable Azure spending caps.

## Engineering follow-up (M28A.5)

- Bicep module ordering for AcrPull anchored on ACR and identity outputs (`dependsOn` + `containerRegistryResourceId`).
- Deployment script secret redaction and secure parameter files for stage 2.
- Exact-tag ACR manifest resolution (no `[0].digest` selection).
- Native AMD64 CI diagnostic bundle vs deployment image artifact separation.

## Immutable deployment candidate (unchanged)

Accepted candidate from commit `eddbc971` (native CI run **48990577081**):

- Tag: `nova-agent-workload:m27-deploy-eddbc97`
- Archive: `~/Desktop/m27-accepted-deployment-eddbc97/`

M28A.5 changes **infrastructure orchestration and deployment scripts only**; the accepted image bytes remain the authoritative workload artefact until a new native CI build is produced.

## M28A.5 agent execution timestamps (unverified)

An earlier M28A.5 completion report listed start `2026-12-12T00:37:50Z` and finish `2026-12-13T00:40:54Z`. That range **conflicts** with the foundation session chronology above (`2026-12-12T16:02:31Z` initiation). No committed artefact corroborates the earlier start time — treat it as **unverified**. M28A.5a audit work uses the operating-system clock at report time only.

## Evidence limitations

- No independent Azure portal screenshots are committed.
- Final invoice / Cost Management reconciliation is **outstanding**.
- Window exceedance is recorded; root cause for delay is **not** attributed beyond elapsed wall-clock time.
- **No live application deployment** and **no ACR image publication** occurred in the first foundation session.