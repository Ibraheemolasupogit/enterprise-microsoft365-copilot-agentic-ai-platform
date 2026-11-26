# Conditional Access Policy Catalogue (Simulated)

**Source file:** `entra/data/conditional_access_policies.json`
**Evaluator:** `entra/conditional_access/engine.py`

## Evaluation rules

1. Policies sorted by ascending `priority` (lower number wins earlier).
2. `report_only` policies contribute to `report_only_hits` but do not enforce deny/allow.
3. Missing `account_enabled` or `mfa_satisfied` after catalogue enrichment → **deny** (`MISSING_CONTEXT_FAIL_CLOSED`).
4. Missing device compliance when required → **deny** or additional controls per grant block.
5. No matching enforceable grant → **deny** (`IMPLICIT_DENY_FAIL_CLOSED`).

## Policy summary

| Policy ID | Intent | Mode |
| --- | --- | --- |
| CA-EMERG-001 | Emergency break-glass exclusion | Enforce allow |
| CA-BLOCK-LEGACY-001 | Block legacy authentication | Enforce deny |
| CA-BLOCK-RISK-001 | Deny high sign-in risk | Enforce deny |
| CA-BLOCK-DISABLED-001 | Block disabled accounts | Enforce deny |
| CA-GUEST-SENSITIVE-001 | Restrict guest access to sensitive apps | Enforce deny |
| CA-ADMIN-PRIV-001 | Privileged admin session controls | Additional controls |
| CA-REQ-MFA-001 | Require MFA for staff applications | Additional controls |
| CA-REQ-COMPLIANT-M365-001 | Require compliant device for Microsoft 365 | Additional controls |
| CA-ALLOW-BASELINE-001 | Baseline allow when controls satisfied | Enforce allow |
| CA-REPORT-BYOD-001 | Report-only BYOD observation | Report only |

## Reason codes (sample)

`LEGACY_AUTH_BLOCKED`, `GUEST_SENSITIVE_DENY`, `HIGH_SIGN_IN_RISK_DENY`, `MFA_REQUIRED`, `DEVICE_NON_COMPLIANT`, `MISSING_CONTEXT_FAIL_CLOSED`, `PIM_ACTIVATION_EXPIRED`.

Full scenario expectations: `entra/data/security_scenarios.json`.