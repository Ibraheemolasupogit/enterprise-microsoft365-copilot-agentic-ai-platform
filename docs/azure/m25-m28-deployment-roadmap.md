# M25–M28 Azure deployment roadmap

| Milestone | Scope | M25 status |
| --- | --- | --- |
| M25 | Production readiness and Azure preflight | **complete (assessment)** |
| M26 | Cloud infrastructure and secure delivery | **complete (local implementation)** |
| M27 | Live Azure deployment and operational validation | **tested** (S2 partial — auth defect open) |
| M28 | FinOps, teardown and final cloud assurance | **tested** (M28A foundation + M28B S2 evidence) |
| M29 | Cloud authentication remediation | planned |

## M26 delivered scope

- Dockerfile, container runtime and enterprise agent workspace
- Bicep modules (compile-only until M27)
- Manual Azure deployment workflow scaffold
- Cloud authentication design with Easy Auth principal mapping
- Teardown and smoke script guards

## M27–M28 mandatory evidence

Live HTTPS application, authenticated agent UI, real MCP and A2A execution, dashboards, Azure Monitor telemetry, genuine screenshots, sanitised logs, verified teardown and cost reconciliation.
No fabricated screenshots or simulated cloud evidence.

**M28B checkpoint (S2):** Verified HTTPS ingress, health/readiness, unauthenticated **401**, ACR manifest pin, and **verified teardown** are recorded in [`m28b-live-deployment-evidence.md`](m28b-live-deployment-evidence.md). **Authenticated** agent UI and several M27 live-experience criteria remain **open** pending M29. First foundation-only outcomes remain in [`m28a-first-foundation-session-evidence.md`](m28a-first-foundation-session-evidence.md).
