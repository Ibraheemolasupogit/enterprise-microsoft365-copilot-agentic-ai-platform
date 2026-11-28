# Delivery pipeline security assessment

| Control | M21 status |
| --- | --- |
| Workflow `permissions: contents: read` | implemented in `ci.yml` |
| No `pull_request_target` for untrusted code | verified absent |
| Secret handling | no secrets committed; synthetic signing keys in CI env only |
| Untrusted PR execution | standard `pull_request` workflow only |
| Dependency caching | pip cache via `setup-python` |
| Action pinning | version tags; SHA pinning planned |
| Artefact tampering | release manifest checksum validation |
| GitHub OIDC / federation | planned, not configured |
| Vulnerability scanning | not available locally — limitation recorded |

Future: signed release manifests and SBOM attestation when toolchain is authorised.