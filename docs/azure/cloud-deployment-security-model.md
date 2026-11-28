# Cloud deployment security model

**M25:** design-only — live authentication and identities are not provisioned.

## Controls required before M27

- least_privilege Azure RBAC on dedicated resource group
- GitHub Actions OIDC federated credential for deployment identity
- user-assigned managed identity for runtime secret access
- Azure Key Vault for signing keys and synthetic fixture rotation
- HTTPS ingress on Container Apps with minimum TLS 1.2
- Entra application authentication replacing fixture tokens for external users
- request validation and rate limiting at ingress or application layer
- Container image vulnerability scanning in ACR
- log redaction for correlation identifiers and synthetic employee IDs

## Local simulations (not native Azure)

- fixture Bearer authentication (M16/M18)
- simulated Entra Conditional Access (M6)
- local human approval service without native Power Automate
- loopback-only A2A without mTLS
- SQLite RBAC without native Purview labels

## Threats

| ID | Threat | Impact |
| --- | --- | --- |
| T-CD-01 | Public exposure of fixture-authenticated REST API | high |
| T-CD-02 | SQLite data corruption under multiple replicas | medium |
| T-CD-03 | Over-privileged deployment service principal | high |
| T-CD-04 | Secret leakage via logs or CI artefacts | high |
| T-CD-05 | Residual billable resources after teardown | medium |
