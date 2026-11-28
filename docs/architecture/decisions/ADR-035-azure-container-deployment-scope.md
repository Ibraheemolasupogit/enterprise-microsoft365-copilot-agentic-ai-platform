# ADR-035: Azure Container Apps deployment scope for portfolio cloud validation

**Status:** Accepted (M25)
**Date:** 2026-11-28
**Related:** ADR-013, ADR-026, ADR-027, ADR-031, ADR-034

## Context

After M24, the repository demonstrates local execution of governed agents, MCP stdio, loopback REST, A2A specialists and assurance gates. Stakeholders requested a **production-oriented Azure lifecycle** (M25–M28) without claiming that NOVA Healthcare operates a live NHS platform. The programme must preserve M24 as the historical completion point of the original **24-milestone** engineering track, use synthetic data only, and keep **cloud provisioning** and **native production deployment** unauthorised until explicit human approval.

Constraints include a **£5 soft budget target** for a temporary UK South deployment, **zero to one** Container App replicas, and mandatory same-session teardown after M27 validation.

## Decision

1. Adopt a **minimal viable** Azure footprint for M27: dedicated resource group, **Azure Container Registry (Basic)**, **Container Apps Consumption** environment, and a **single monolithic container** hosting the custom extension HTTP surface, with **MCP stdio as an internal subprocess** and **A2A specialists on in-container loopback** — not separate microservices.
2. Do **not** expose fixture-authenticated loopback servers directly to the public internet; M26 must introduce **Entra-backed authentication**, HTTPS ingress, rate limiting and secret management (**Key Vault**, **managed identities**, **GitHub OIDC** for deployment).
3. Treat **SQLite** stores as **single-replica** unless M26 provisions exclusive shared storage; default demo mode remains read-heavy with optional ephemeral persistence.
4. M25 performs **read-only preflight** only (observe provider registration; never register). Sanitise subscription and tenant identifiers in all repository evidence.
5. M24 portfolio gate semantics remain unchanged: **24/24 local milestones complete ≠ cloud authorisation**.

## Consequences

- Portfolio cloud engineering is demonstrable without rewriting the agent ecosystem into unrelated microservices.
- Cost risk concentrates in **ACR minimum charges** and **accidental retention**; FinOps and M28 teardown are mandatory companions.
- MCP HTTP or public multi-replica agent meshes remain **out of scope** until separately justified.

## Alternatives considered

| Option | Reason rejected |
| --- | --- |
| Azure Kubernetes Service | Higher operational complexity and cost for a temporary £5 portfolio demo |
| Public MCP streamable HTTP endpoint | Expands attack surface; contradicts M16 loopback security posture |
| One microservice per agent | Poor cost/reliability fit; duplicates local A2A registry without portfolio benefit |
| App Service only | Viable but weaker container-native story for MCP subprocess and A2A uvicorn pool |