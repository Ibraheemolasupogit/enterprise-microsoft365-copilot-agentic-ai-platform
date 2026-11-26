# Intune Policy Catalogue (simulated)

**Catalogue IDs:** `NOVA-INTUNE-COMPLIANCE-001`, `NOVA-INTUNE-CONFIG-001`, `NOVA-INTUNE-SEC-BASELINE-001`
**Source of truth (fixtures):** `intune/data/`

## Compliance policies

| ID | Name | Intent |
| --- | --- | --- |
| CMP-NOVA-WIN-BASELINE | Windows compliance baseline | Encryption, minimum Windows build, updates, managed device, fresh evidence |
| CMP-NOVA-IOS-CLINICAL | iOS clinical compliance | Encryption, iOS 17+, password, device risk |

## Configuration profiles

| ID | Name | Intent |
| --- | --- | --- |
| CFG-NOVA-WIN-HARDENING | Windows hardening | Endpoint protection, password |
| CFG-NOVA-VPN-CLINICAL | Clinical VPN | Managed device enforcement |

## Endpoint security baselines

| ID | Name | Intent |
| --- | --- | --- |
| SEC-NOVA-DEFENDER-ATP | Defender baseline (design) | ATP posture, elevated risk block |

## Evaluation states

| State | Meaning |
| --- | --- |
| compliant | All evaluated rules satisfied |
| non_compliant | At least one blocking rule failed |
| unknown | Missing or stale evidence; fail-closed for access |

Representative reason codes include `ENCRYPTION_REQUIRED`, `OS_VERSION_BELOW_MINIMUM`, `COMPLIANCE_EVIDENCE_STALE`, and `MISSING_COMPLIANCE_EVIDENCE`.