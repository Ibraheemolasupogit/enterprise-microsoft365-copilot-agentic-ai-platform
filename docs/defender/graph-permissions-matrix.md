# Defender Graph Permissions Matrix (M8)

**Status:** design-only · mock-backed

| Operation | API version | Permission | Mutation |
| --- | --- | --- | --- |
| GET /security/alerts | v1.0 | SecurityEvents.Read.All | No |
| GET /security/incidents | v1.0 | SecurityIncident.Read.All | No |
| PATCH /security/incidents/{id} | v1.0 | SecurityIncident.ReadWrite.All | Yes |
| POST /security/incidents/{id}/assign | beta | SecurityIncident.ReadWrite.All | Yes |

Mock provider: `defender/graph/mock_provider.py`.