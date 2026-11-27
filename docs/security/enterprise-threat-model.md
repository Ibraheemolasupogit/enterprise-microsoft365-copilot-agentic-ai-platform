# Enterprise threat model (M19)

**Organisation:** NOVA Healthcare Services (synthetic)
**Status:** tested (local simulation) — not production threat acceptance
**Method:** STRIDE + agentic AI threat categories mapped to repository components

## Trust boundaries

| Boundary | Inside | Outside |
| --- | --- | --- |
| TB-ENTRA | Simulated Entra RBAC, CA (`entra/`) | Live tenant identities |
| TB-INTUNE | Device lifecycle simulation (`intune/`) | Live Intune Graph mutation |
| TB-APPROVAL | M13 SQLite approval store (`power_platform/`) | Power Automate / Dataverse |
| TB-KNOWLEDGE | M11 local retrieval (`copilot/knowledge_agent/`) | Native Copilot grounding |
| TB-A2A | Loopback JSON-RPC + HMAC assertions (`multi_agent/`) | Entra agent mesh |
| TB-PARTNER | M15 Salesforce simulation (`salesforce/`) | Live partner CRM |
| TB-EXT | MCP/REST/Fabric/Foundry/custom app (`integration/`, `extensions/`) | Azure capacity, M365 publication |

## Material threats (summary)

| ID | Category | Scenario | Affected assets | Existing controls | Residual risk | Mitigation owner |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Spoofing | Forged initiating user on REST/A2A | Service cases, delegations | Fixture binding, header checks | Medium — synthetic tokens only | P-SEC-01 |
| T-02 | Tampering | Approval parameter change after approval | Workflow records | Fingerprints (`TransactionAuthorizationEngine`) | Low locally | P-SEC-01 |
| T-03 | Repudiation | Agent denies high-impact mutation | Audit SQLite | Audit contract + M13 consumption | Medium — not immutable SIEM | P-ADM-01 |
| T-04 | Info disclosure | Restricted HR doc cited to employee | Knowledge corpus | Pre-retrieval RBAC + abstention | Low in tests; unverified in Copilot | P-IG-01 |
| T-05 | DoS | Oversized MCP/REST payloads | Integration adapters | `integration/security/limits.py` | Low | P-ARC-01 |
| T-06 | Elevation | Helpdesk destructive device wipe | Intune simulation | Split lifecycle RBAC + approval | Medium — simulated | P-SEC-01 |
| T-07 | Prompt injection | Indirect injection in retrieved policy | Agent context | Untrusted-data handling, abstention | Medium — not semantic verification | P-IG-01 |
| T-08 | Tool poisoning | Malicious skill on Agent Card | A2A registry | Card validation (`DelegationGuard`) | Low locally | P-SEC-01 |
| T-09 | Confused deputy | Coordinator signs wrong audience delegation | Specialist endpoints | Audience + issuer binding (M19) | Medium until Entra WI | P-SEC-01 |
| T-10 | Excessive autonomy | Model output commits procurement | M13 workflows | `approval_guard`, M19 tests | Low locally | P-SEC-01 |
| T-11 | Cross-agent amplification | Specialist re-delegates | A2A depth policies | Depth + onward denial | Tested in Scenario F | P-ARC-01 |
| T-12 | Approval laundering | Agent presents stale approval | Transaction paths | Expiry + single-use consume | Tested | P-SEC-01 |
| T-13 | Grounding forgery | Fabricated DOC id in Foundry evidence | Specialist output | `validate_evidence_items` + user authz | Tested (M19) | P-IG-01 |
| T-14 | Partner exposure | Cross-account Salesforce read | Partner CRM mirror | Field allowlists | Tested Scenario G | P-ARC-01 |
| T-15 | Supply chain | Unpinned SDK drift | `a2a-sdk`, MCP SDK | Pinned requirements + audit tests | Medium | P-ADM-01 |

**Honesty:** Controls marked *tested* have automated evidence in `tests/test_m19_security_assurance.py` and related milestone tests. Native Microsoft enforcement is **reference architecture** unless explicitly labelled otherwise.

## Framework mapping (informative)

- **Microsoft Zero Trust:** Verify explicitly (delegation, approval, knowledge); least privilege (RBAC matrix); assume breach (fail-closed defaults).
- **NIST AI RMF:** Govern (M19 catalogue), map (threat model), measure (scenario suite), manage (residual risk register).
- **OWASP agentic AI:** Tool authorisation, human-on-the-loop for mutations, untrusted retrieval content.
- **UK healthcare context:** UK GDPR data minimisation and purpose limitation in audit contract; no clinical AI deployment or NHS DSPT accreditation claimed.

## Verification evidence

- Executable suite: `PYTHONPATH=. python3 -m security_assurance`
- Adversarial tests: `tests/test_m19_security_assurance.py`
- Control catalogue: `security_assurance/data/control_catalogue.json`