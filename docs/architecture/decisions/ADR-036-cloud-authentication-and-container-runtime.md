# ADR-036: Cloud authentication and monolithic container runtime

**Status:** Accepted (M26)  
**Date:** 2026-11-29  
**Related:** ADR-035, ADR-013, ADR-026, ADR-027

## Context

M25 established a minimal Azure Container Apps footprint and read-only preflight. M26 must deliver a **production-oriented container image**, **Bicep modules**, **deployment automation** and a **browser agent workspace** without provisioning Azure resources or weakening M24/M25 assurance semantics.

Constraints include single-replica SQLite, internal MCP stdio and A2A loopback, fixture authentication restricted to local mode, and fail-closed cloud ingress.

## Decision

1. Package the portfolio runtime as a **monolithic linux/amd64 image** with entry point `python -m container.runtime`, binding public HTTP on port 8080 while keeping **integration REST**, **MCP stdio** and **A2A specialists** on **loopback-only** addresses inside the container.
2. Use **Azure Container Apps built-in authentication (Easy Auth)** as the primary M27 ingress trust boundary, surfacing identity to the application via `X-MS-CLIENT-PRINCIPAL`. Application code maps Entra application roles to existing NOVA RBAC through `extensions/data/entra_identity_mapping.json` and **rejects fixture bearer tokens** when `NOVA_RUNTIME_MODE=cloud`.
3. Maintain **fixture authentication** only when `NOVA_RUNTIME_MODE=local` for developer workflows; cloud mode **fails closed** if platform principal headers are absent.
4. Treat container-local SQLite under `/var/nova/data` as **ephemeral** for the temporary deployment; document scale-to-zero and revision replacement behaviour (see `docs/azure/m26-persistence-assessment.md`).
5. Use **user-assigned managed identity** for ACR pull at runtime; **GitHub OIDC** federated credentials for deployment identity in M27 — no subscription Owner as the permanent runtime identity.
6. Defer **Key Vault** secret references for delegation signing material to M27 unless live Entra authorisation requires them; M26 defines configuration contracts only.

## Consequences

- M27 can deploy without re-architecting agents into microservices.
- Easy Auth simplifies HTTPS ingress trust compared with application-managed OIDC in Python stdlib HTTP.
- Single-replica limits durability; business mutations are not claimed durable across teardown.
- Bicep compilation and Docker build are validated locally; they do not prove successful cloud deployment.

## Alternatives considered

| Option | Reason rejected |
| --- | --- |
| Application-managed OIDC in stdlib HTTP | Higher complexity; duplicate of Easy Auth at ingress |
| Separate MCP/A2A public services | Violates ADR-035 minimal footprint and security posture |
| Azure Files for SQLite | Uncertain SMB locking semantics; not selected without explicit M27 test |