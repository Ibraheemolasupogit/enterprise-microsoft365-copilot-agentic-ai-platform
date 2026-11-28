# Final dashboard and custom application guide

**Status:** implemented (M18 + M22/M23 extensions)
**Nature:** Loopback HTTP custom application — **not** a second standalone frontend product

---

## Purpose

The M18 custom application consolidates navigation to:

- Executive operational intelligence (Scenario D extension).
- Agent and specialist capability manifests.
- Operational service health (M22).
- Security and governance posture summaries.
- Incident and recovery summaries (where surfaced).
- Business-value and adoption assessment (M23).

Implementation: [extensions/custom_app/app.py](../../extensions/custom_app/app.py).

---

## Evidence-first workflow

Most reviewers should start from **generated JSON evidence**, then optional HTTP calls.

```bash
PYTHONPATH=. python3 -m extensions
PYTHONPATH=. python3 -m enterprise_operations
PYTHONPATH=. python3 -m business_transformation
```

Key outputs:

| View | Evidence path |
| --- | --- |
| Governed access | [extensions/output/custom_app_governed_access.json](../../extensions/output/custom_app_governed_access.json) |
| Executive intelligence | [extensions/output/scenario_d_executive_operational_intelligence.json](../../extensions/output/scenario_d_executive_operational_intelligence.json) |
| Operations readiness | [enterprise_operations/output/operational_readiness_assessment.json](../../enterprise_operations/output/operational_readiness_assessment.json) |
| Business value | [business_transformation/output/business_value_dashboard.json](../../business_transformation/output/business_value_dashboard.json) |

---

## Loopback HTTP behaviour

The custom application scenario (`extensions/scenarios/custom_app.py`) starts a ephemeral loopback server, exercises authorised and unauthorised analytical requests, and shuts down. Routes include (non-exhaustive):

- `/v1/analytical/ask`
- `/v1/operations/dashboard` (M22 extension)
- `/v1/business-value/dashboard` (M23 extension)

Refer to `NovaCustomExtensionApp` for the authoritative route list.

---

## Synthetic credentials (local only)

The governed-access scenario uses **fixture bearer tokens** embedded in test code (`FIXTURE-TOKEN-EXEC-00005`, `FIXTURE-TOKEN-EMPLOYEE-00007`). These exist solely for local demonstration.

**Do not** publish tokens in public screenshots or external write-ups. Obtain tokens from:

- `extensions/data/` role fixtures (read locally), or
- Re-run `python3 -m extensions` and inspect `custom_app_governed_access.json` for which identities succeeded/failed — without copying secrets into documentation.

---

## Representative test matrix

| Case | Expected |
| --- | --- |
| Authorised executive access | HTTP 200, grounded analytical payload |
| Restricted employee access | HTTP 403, no sensitive leakage |
| Operational administrator | Role-gated dashboard fields |
| Denied unauthorised roles | Fail closed |
| Unauthenticated access | Rejected |
| Role-specific redaction | Enforced in HTML/JSON views |
| HTML escaping | XSS-safe rendering in `html_ui.py` |
| Missing / stale evidence | Marked absent or stale — not fabricated |
| Forecast vs realised value | Realised ROI/ROAI shown as **null** |

Automated: `tests/test_m18_targeted_audit.py`, M22/M23 dashboard tests.

---

## Screenshots

No fabricated screenshots are included in this repository. If browser capture is unavailable, use JSON evidence and HTTP reproduction via the scenario runner above.

---

## Native deployment

`native_m365_app_published: false` in scenario outputs. Publishing to Microsoft 365 as a native Agents SDK app remains **design reference** ([m18-platform-reference-architecture.md](../extensions/m18-platform-reference-architecture.md)).
