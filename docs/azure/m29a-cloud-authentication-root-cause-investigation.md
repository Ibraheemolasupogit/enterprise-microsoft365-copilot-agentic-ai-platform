# M29A — Cloud authentication root-cause investigation

**Status:** tested (local synthetic probes only) — **not** live Azure re-validation.

**Baseline:** `main` @ `5b10b6d` · CI run **50447846434** (successful, not re-run in M29A).

**Symptom (M28B S2):** After Microsoft Entra account selection, application access returned **`CLOUD_AUTHENTICATION_REQUIRED`**; protected browser routes returned **HTTP 401**. Infrastructure, health/readiness, Easy Auth configuration and unauthenticated rejection were verified.

## Architecture trace (browser → application)

```mermaid
sequenceDiagram
    participant Browser
    participant ACA as ACA ingress / Easy Auth sidecar
    participant App as nova-agent-workload (stdlib HTTP)
    participant Auth as RuntimeAuthenticator
    participant UI as UiSessionManager (fixture cookies)

    Browser->>ACA: GET /ui or /v1/... (HTTPS)
    alt Unauthenticated and not excluded
        ACA-->>Browser: 401 Return401 or login redirect
    end
    Browser->>ACA: Authenticated session (platform cookie)
    ACA->>App: Forward with X-MS-CLIENT-PRINCIPAL* headers
    Note over App: dict(self.headers) plain dict keys
    App->>Auth: authenticate(headers)
    alt Principal header missing for dict lookup
        Auth-->>App: CLOUD_AUTHENTICATION_REQUIRED
        App-->>Browser: 401 JSON
    else Principal decoded and role mapped
        Auth-->>App: AppIdentity
        App-->>Browser: 200 JSON
    end
    Browser->>App: GET /ui (may include platform headers)
    App->>UI: _session_context(cookie only)
    Note over UI: Ignores X-MS-CLIENT-PRINCIPAL
    UI-->>App: authenticated=false
    App-->>Browser: HTML shell (fixture login message)
```

### Key modules

| Layer | Location | Role |
| --- | --- | --- |
| HTTP entry | `extensions/custom_app/app.py` (`Handler.do_GET` / `do_POST`) | Converts `self.headers` to **`dict`** (case-sensitive keys) before `handle_request`. |
| Cloud auth | `extensions/custom_app/cloud_auth.py` | Reads **`X-MS-CLIENT-PRINCIPAL`** via exact key; decodes claims; maps Entra app roles to NOVA RBAC. |
| Local fixtures | `extensions/custom_app/auth.py` | Bearer fixture tokens — disabled in cloud mode. |
| UI session | `extensions/custom_app/ui_session.py` + `app._session_context` | **Fixture cookie** sessions only; no Entra principal binding. |
| Ingress auth | `infrastructure/bicep/modules/easy-auth.bicep`, `container-app.bicep` | Easy Auth enabled; `Return401`; excludes `/healthz`, `/readyz`, `/.auth/*`. |
| RBAC mapping | `extensions/data/entra_identity_mapping.json` | Expects role values such as **`Nova.Employee`**. |

### Microsoft Container Apps contract (reference)

Per [Microsoft Learn — access user claims](https://learn.microsoft.com/en-us/azure/app-service/configure-authentication-user-identities) and Container Apps authentication guidance:

- Easy Auth injects **`X-MS-CLIENT-PRINCIPAL`** (Base64 JSON), plus **`X-MS-CLIENT-PRINCIPAL-ID`**, **`-NAME`**, **`-IDP`**.
- External clients must not set these headers; only the platform should.
- **Header names may be presented with different casing** depending on framework/runtime.
- Role assignments commonly appear as **multiple claims** with `"typ": "roles"` (not only the `role_typ` URI).
- Container Apps uses the same header contract as App Service authentication, but **ingress and sidecar behaviour must be validated on ACA**, not assumed from App Service docs alone.

## Security boundary review

| Principle | M29A assessment |
| --- | --- |
| Trust ingress, not client-supplied identity strings | **Correct intent** — application should only honour principals injected by Easy Auth. |
| Base64 JSON is not self-authenticating | Local probes show **forged `X-MS-CLIENT-PRINCIPAL` is accepted** when the request reaches the container **without** ACA stripping — expected fail-open locally; **ACA must strip** external forgeries in production. |
| Do not weaken Easy Auth / HTTPS / assignment | **No weakening proposed** in M29A. |
| Fixture rejection in cloud | **Verified** — `FIXTURE_TOKEN_REJECTED_CLOUD_MODE`. |

Remediation must **normalise header lookup** for platform-injected names only (after ACA has established trust), not accept identity from untrusted clients.

## Synthetic reproduction summary

Probes: `tests/test_m29a_cloud_auth_investigation.py` (**simulated** — not live Azure evidence).

| Probe | Expected secure behaviour | Observed (current code) |
| --- | --- | --- |
| Canonical `X-MS-CLIENT-PRINCIPAL` + `Nova.Employee` | Authenticated | **Pass** |
| Lowercase `x-ms-client-principal` | Authenticated when platform injected | **`CLOUD_AUTHENTICATION_REQUIRED`** |
| `dict(parse_headers)` lowercase path (handler-equivalent) | Authenticated | **`CLOUD_AUTHENTICATION_REQUIRED`** |
| URI `role_typ` claim only | Map role if configured | **`UNKNOWN_OR_UNMAPPED_ENTRA_IDENTITY`** |
| Two `roles` claims (Employee then unmapped) | Employee mapped | **`UNKNOWN_OR_UNMAPPED_ENTRA_IDENTITY`** (last claim wins) |
| Missing principal | Reject | **`CLOUD_AUTHENTICATION_REQUIRED`** |
| Fixture bearer in cloud | Reject | **`FIXTURE_TOKEN_REJECTED_CLOUD_MODE`** |
| Forged principal without ACA | Reject at ingress | **200 locally** (no ACA in probe) |
| API with principal vs `/ui` without cookie | UI reflects Entra | **API 200**, **UI unauthenticated** |

Machine-readable register: [`azure_deployment/output/m29a_auth_investigation_findings.json`](../../azure_deployment/output/m29a_auth_investigation_findings.json).

## Findings register (summary)

| ID | Severity | Confidence | S2 relationship |
| --- | --- | --- | --- |
| **M29A-F01** | **High** | **High** | **Primary candidate** for `CLOUD_AUTHENTICATION_REQUIRED` when ACA forwards lowercase/mixed-case headers. |
| **M29A-F02** | Medium | Medium | Secondary — wrong role retained when multiple `roles` claims. |
| **M29A-F03** | Medium | Low–medium | Would yield **`UNKNOWN_OR_UNMAPPED`**, not observed primary code. |
| **M29A-F04** | High | High | Explains **dashboard / HTML** appearing unauthenticated after Entra sign-in. |
| **M29A-F05** | Low | Low | `Return401` vs browser login UX — does not explain principal injection. |
| **M29A-F06** | Info | High | **eddbc97** workload contains **same** `cloud_auth.py` logic as baseline. |

Full entries (file/line, remediation, tests) are in the JSON register.

## eddbc97 workload parity

`git show eddbc97:extensions/custom_app/cloud_auth.py` matches the investigated principal/header/claims logic on baseline — the accepted S2 image did **not** diverge on these code paths.

## Recommended M29B scope (smallest secure fix)

1. **`cloud_auth.py`:** Case-insensitive lookup for configured platform trust headers (`X-MS-CLIENT-PRINCIPAL`, optional ID/NAME) on the existing header dict; reject duplicate conflicting values if both casings differ in payload.
2. **`cloud_auth.py`:** Collect **all** role claims where `typ` is `roles` **or** matches configured `role_typ` URI; map first matching known Entra role value.
3. **`app.py`:** Cloud UI session binding from `RuntimeAuthenticator.authenticate(request headers)` for `_session_context` / `handle_ui_get` (retain fixture path for local mode only).
4. **Tests:** Extend `test_m29a_*` into regression tests; keep forged-principal local test documenting ACA dependency.
5. **Deferred:** Bearer JWT validation (`CLOUD_BEARER_JWT_NOT_CONFIGURED_M27`), live ACA header capture, Entra app role value drift vs `entra_identity_mapping.json`.

**Out of M29B:** Azure redeploy, Entra mutation, weakening assignment or HTTPS, accepting client-forged principals without ingress trust.

## Honesty

- M29A **does not** confirm ACA’s on-the-wire header casing (teardown complete).
- UI gap and header casing are **confirmed locally**; combined effect **plausibly explains** S2 symptoms.
- **No production authentication code was changed** in M29A.