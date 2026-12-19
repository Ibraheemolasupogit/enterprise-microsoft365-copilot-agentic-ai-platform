# Deployment validation and rollback plan (M27)

**Executed in M25:** false
**Partial live validation (S2, M28B):** tested — infrastructure, digest-pinned image, HTTPS, health/readiness and unauthenticated rejection evidenced; **V-04 / V-LIVE-02+** not satisfied (authentication defect). Detail: [`m28b-live-deployment-evidence.md`](m28b-live-deployment-evidence.md).

## Required acceptance criteria

- V-01: Infrastructure provisioned in dedicated resource group
- V-02: Container image built and pushed to ACR with recorded digest
- V-03: Container App revision healthy and reachable via HTTPS
- V-04: Authenticated application access succeeds with Entra test user
- V-05: Unauthenticated or invalid token requests rejected
- V-06: Governed agent workflow with human approval enforced
- V-07: MCP stdio and A2A interaction within single container boundary
- V-08: Idempotent business operation demonstrated
- V-09: Application telemetry emitted to Azure Monitor / Log Analytics
- V-10: Controlled failure handling visible in health/ready endpoints
- V-11: Revision rollback validated where Container Apps supports it
- V-12: Sanitised deployment evidence captured before teardown

## M27 live experience (mandatory)

- V-LIVE-01: Actual Azure-hosted HTTPS application (not localhost port-forward only)
- V-LIVE-02: Authenticated interactive agent interface rendered from cloud endpoint
- V-LIVE-03: Genuine user–agent interactions recorded with correlation identifiers
- V-LIVE-04: Actual MCP tool execution against in-container stdio server
- V-LIVE-05: Actual A2A specialist delegation within container boundary
- V-LIVE-06: Human approval and governed business workflow enforced on mutation
- V-LIVE-07: Operational and executive dashboards served from deployed revision

## M28 evidence (mandatory)

- V-EV-01: Azure Monitor telemetry queries return sanitised results from live deployment
- V-EV-02: Failure handling and rollback evidence (revision change or health degradation drill)
- V-EV-03: Genuine screenshots captured from deployed HTTPS URL (no fabricated UI)
- V-EV-04: Sanitised deployment logs and execution results stored in repository evidence paths
- V-EV-05: Verified infrastructure teardown with deletion confirmation
- V-EV-06: Actual cost reconciliation when billing data becomes available

## Model interaction

- Deterministic cloud execution feasible within budget: **True**
- Model-backed classification: **optional_not_currently_authorised**
- Low-volume model feasibility: **indeterminate_until_authorised**

**Honesty rule:** Do not claim model-backed interaction unless measured inference charges or API logs exist

## Rollback

- Strategy: activate_previous_container_app_revision
- Claimed executed: True
