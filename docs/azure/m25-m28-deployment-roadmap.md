# M25–M28 Azure deployment roadmap

| Milestone | Scope | M25 status |
| --- | --- | --- |
| M25 | Production readiness and Azure preflight | **complete (assessment)** |
| M26 | Cloud infrastructure and secure delivery | planned |
| M27 | Live Azure deployment and operational validation | blocked (unauthorised) |
| M28 | FinOps, teardown and final cloud assurance | planned |

## M26 recommended scope

- Dockerfile and multi-stage build for monolithic runtime
- Bicep modules for resource group, ACR, Container Apps environment and app
- GitHub Actions OIDC to Azure (federated credential)
- Entra app registration design replacing fixture authentication for ingress
- Key Vault integration for delegation signing material

## M27–M28 mandatory evidence

Live HTTPS application, authenticated agent UI, real MCP and A2A execution, dashboards, Azure Monitor telemetry, genuine screenshots, sanitised logs, verified teardown and cost reconciliation.
No fabricated screenshots or simulated cloud evidence.
