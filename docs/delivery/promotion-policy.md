# Promotion policy

Machine-readable policy: `platform_alm/data/promotion_policy.json`. Assessment: `platform_alm/promotion.py`.

Transitions: Local→Development→Test→UAT→Production.

Prerequisites include gates A–E, manifest integrity, environment contract validity and human approval where required. **UAT→Production** fails closed in M21 because `native_platform_ready` is false and production contracts reject fixture credentials.

Local acceptance **does not** grant production deployment permission.