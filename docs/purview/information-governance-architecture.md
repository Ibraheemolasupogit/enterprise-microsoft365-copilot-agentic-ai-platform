# Purview Information Governance Architecture (M8)

**Status:** simulated local engine

## Control planes (independent)

| Plane | Module concern | Auto-enforces others? |
| --- | --- | --- |
| Classification | Metadata and schema alignment | No |
| Sensitivity labels | Encryption and sharing defaults | No |
| Access authorisation | SharePoint permissions | No |
| DLP | Policy match and block/audit | No |
| Retention | Lifecycle and hold conflicts | No |
| Audit | Access events | No |

Engine: `purview/engine.py`. Fixtures: `purview/data/`.

## M4 coupling

Knowledge documents are read from `enterprise/output/canonical_dataset.json` without mutation.