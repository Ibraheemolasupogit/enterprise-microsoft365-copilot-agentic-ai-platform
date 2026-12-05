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

## M27A.1 refined four-hour envelope (GBP, indicative)

Pricing cross-checked against [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing), [ACR pricing](https://azure.microsoft.com/en-gb/pricing/details/container-registry/), and [Log Analytics](https://azure.microsoft.com/en-gb/pricing/details/monitor/) on **2026-11-29**. Currency: **GBP** (USD meters converted at illustrative 1 USD = 0.79 GBP).

| Charge class | Four-hour active demo | Idle after scale-to-zero (same session) |
| --- | --- | --- |
| ACR Basic minimum | ~£0.11–£0.18 | Continues (~£0.02–£0.03 / hour prorated) |
| Container Apps compute (0.5 vCPU, 1 GiB) | ~£0.02–£0.15 | ~£0 |
| Log Analytics ingestion | ~£0.00–£0.05 | Retention/storage pennies |
| Log Analytics workspace | No separate SKU charge | Commitment-free workspace |
| Managed identity | £0 | £0 |
| Key Vault / secrets (ACA secrets) | £0 (not used in stage 1) | £0 |
| Networking / egress | ~£0.00–£0.03 | ~£0 |
| Image storage in ACR | ~£0.01 | ~£0.01 / GB-month prorated |

**Four-hour total (low – high):** ~**£0.20 – £1.55**
**Conservative contingency (+30% drift):** ~**£2.00** (still within proposed £5 envelope, **not** authorised)

Subscription **£2/month** budget alert remains unchanged and is **not** a hard cap.

Model-backed inference remains **disabled by default**; deterministic orchestration must demonstrate value without paid tokens.