# M26 FinOps deployment profile (estimate)

**Region:** UK South  
**Budget context:** subscription-wide £2 monthly budget preserved; £5 remains a proposed deployment envelope requiring explicit approval.

| Component | Configuration | Estimated incremental cost (temporary demo) |
| --- | --- | --- |
| ACR Basic | Single registry | ~£0.40–£0.70 / day minimum footprint |
| Container Apps Consumption | 0.5 vCPU, 1Gi, scale 0–1 | Usage-based; near zero when scaled to zero |
| Log Analytics | 30-day retention | Ingestion per GB |
| Managed identity | User-assigned | No charge |
| Key Vault | Not provisioned M26 | N/A |

Scale-to-zero reduces compute but **does not eliminate** registry, stored image, or logging charges.

Model-backed inference remains **disabled by default**; deterministic orchestration must demonstrate value without paid tokens.