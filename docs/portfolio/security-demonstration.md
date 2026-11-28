# Security and governance demonstration

**Status:** implemented (guidance)
**Assurance gate:** M19 — [security_assurance/output/local_security_readiness_assessment.json](../../security_assurance/output/local_security_readiness_assessment.json)
**Threat model:** [enterprise-threat-model.md](../security/enterprise-threat-model.md)

This document shows how the portfolio **fails closed** on unsafe or unauthorised actions. It reuses M6–M20 enforcement; it does **not** claim attack prevention statistics or live SOC performance.

---

## Representative denial categories

| Category | Example | Evidence / tests |
| --- | --- | --- |
| Unauthorised knowledge retrieval | Restricted HR policy for wrong persona | `copilot/knowledge_agent/scenario_c.py`, M11 output |
| Restricted document access | Unauthorised doc excluded from grounding | M4 corpus + Scenario C |
| Unauthorised device action | Non-compliant remediation denied | `intune/`, M7 Scenario B |
| Approval bypass attempt | Execute without approval record | `tests/test_m19_security_assurance.py` |
| Self-approval attempt | Approver equals requestor | M19 adversarial cases |
| Expired approval | Stale approval token | M13/M16 approval guards |
| Modified approval parameters | Hash mismatch on payload | `integration/` approval API |
| Replay attempt | Reused approval id | M19 tests |
| Cross-user access | Wrong bearer on custom app | `extensions/output/custom_app_governed_access.json` |
| Unauthorised A2A task access | Delegation to non-allowlisted specialist | `multi_agent/security/` |
| Invalid delegation depth | Onward delegation denied | ADR-027, Scenario F output |
| Restricted Salesforce partner info | Cross-partner read denied | Scenario G output |
| Forged model approval | Model governance rejection | `extensions/foundry/governance.py` |
| Stale analytical evidence | Suppressed in UI/analytics | `tests/test_m20_analytical_freshness.py` |
| Unauthorised production promotion | ALM gate denies | `platform_alm/output/release_readiness_assessment.json` |

---

## Persisted effects rule

**Denied actions must not** silently create business records, downstream events or consume approvals. M19 targeted audit and M16 mutation reconciliation tests assert this for representative paths.

Example pattern — custom application:

- Authorised executive bearer → HTTP 200 on allowlisted analytical question.
- Employee bearer on restricted question → HTTP 403 without leaking restricted content.

Evidence: [extensions/output/custom_app_governed_access.json](../../extensions/output/custom_app_governed_access.json).

---

## STRIDE mapping (summary)

| STRIDE | Portfolio control |
| --- | --- |
| Spoofing | Entra RBAC + app bearer fixtures |
| Tampering | Approval hashing, workflow versioning |
| Repudiation | JSON audit trails in scenario outputs |
| Information disclosure | Permission-aware retrieval, redaction |
| Denial of service | Bounded retries (not infinite) |
| Elevation of privilege | Fail closed on CA / role violations |

---

## M19 limitations

Passing the **local** M19 gate does **not**:

- Pass the M2 Copilot readiness gate (**26** blockers remain).
- Authorise native tenant configuration changes.
- Replace organisation DPIA, CAF or clinical safety sign-off.

See [ADR-029](../architecture/decisions/ADR-029-unified-security-governance-human-approval.md).

---

## Demonstration commands

```bash
PYTHONPATH=. python3 -m security_assurance
python3 -m copilot
PYTHONPATH=. python3 -m multi_agent
python3 -m extensions
```

Quick portfolio path: `./scripts/portfolio-demo.sh quick` (includes assurance module invocation).
