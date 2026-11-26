# Intune, Windows 365, Azure Virtual Desktop and Intune Suite

**Status:** reference architecture — licensing figures are illustrative only, not quotes.

## Microsoft Intune (included in M365 E3/E5)

| Use case | Fit for NOVA |
| --- | --- |
| Corporate laptop and mobile enrolment | Primary pattern for clinical and corporate estates |
| Compliance and configuration policies | Aligns to M6 device compliance CA policies |
| App deployment rings | Supports phased Copilot pilot (M9) |

**Assumption:** E3/E5 includes core Intune; advanced analytics may need add-ons.

## Intune Suite

Adds endpoint privilege management, advanced endpoint analytics and Microsoft Tunnel for MAM.
**Trade-off:** Higher cost; justify with quantified operational savings — not claimed in M7.

## Windows 365 Cloud PC

| Pros | Cons |
| --- | --- |
| Standardised clinical desktop | Requires network and identity readiness |
| Reduced hardware refresh on wards | Ongoing per-user cloud PC cost |

**Use case:** Clinicians needing burst capacity or strict golden image — evaluate after M7 mock lifecycle proves policy set.

## Azure Virtual Desktop (AVD)

| Pros | Cons |
| --- | --- |
| Full Windows multi-session for shared workstations | Higher operational overhead than Cloud PC |
| Integrates with FSLogix and legacy apps | Not a substitute for mobile compliance |

**Use case:** Shared clinical workstations and legacy LOB — partner with M18 custom apps if required.

## Programme recommendation (M7)

Standardise on **Intune-managed corporate devices** first; treat Cloud PC and AVD as **planned** waves in M3 adoption mapping, not M7 implementation scope.