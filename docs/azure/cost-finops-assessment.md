# Azure cost and FinOps assessment

**Budget target:** £5.0 (soft ceiling — not enforced in M25)

Azure budget alerts are **not** hard spending caps. Teardown remains mandatory after validation.

## Scenarios (indicative GBP)

| Scenario | Low | High | Within £5 target (high bound) |
| --- | --- | --- | --- |
| one_hour | 0.05 | 0.38 | True |
| four_hours | 0.2 | 1.52 | True |
| twenty_four_hours_accidental | 1.2 | 9.12 | False |
| thirty_days_accidental | 25.6 | 222.5 | False |

## Unknowns

- Actual subscription discount or CSP pricing
- Image storage GB in ACR
- Cross-region egress
- Exact free-grant consumption on this subscription

## Subscription constraints (live preflight)

- Live data: **True**
- Existing budgets queried: **True**

## Model interaction vs budget

- Deterministic agents on Azure within £5 (1h): **True**
- Model-backed inference authorised (M25): **False**
- Model-backed low-volume within £5 (1h): **indeterminate_until_authorised**
