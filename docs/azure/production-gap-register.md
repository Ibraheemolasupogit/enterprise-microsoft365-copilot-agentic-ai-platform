# Production deployment gap register

**Source:** repository inspection (M25)

- Deploy unchanged: **1**
- Adaptation required: **7**
- Reference only: **3**

| Component | Classification | Gap | Target milestone |
| --- | --- | --- | --- |
| extensions.custom_app.NovaCustomExtensionApp | adapt_required | Binds 127.0.0.1 by default; uses fixture Bearer tokens, not Entra JWT validation | M26 |
| integration.rest.NovaRestApplication | adapt_required | Loopback REST on 127.0.0.1 with fixture TransportAuthenticator; must not face public internet without Entra and rate limits | M26 |
| integration.mcp stdio transport | deploy_unchanged | MCP stdio remains subprocess inside application boundary; no public MCP HTTP endpoint required | M27 |
| multi_agent.a2a.SpecialistServerPool | adapt_required | Spawns ephemeral 127.0.0.1 uvicorn servers; needs in-container supervisor and no cross-replica dynamic ports | M26 |
| SQLite stores (power_platform, dynamics365, salesforce) | adapt_required | File-backed SQLite is not replica-safe; use single replica, read-only demo mode, or Azure Files with exclusive writer | M26 |
| extensions.custom_app.CustomAppAuthenticator | reference_only | Local fixture authentication simulates Entra; native Conditional Access not enforced | M26 |
| security_assurance.delegation signing | adapt_required | Ephemeral signing key script exists; cloud requires Key Vault-backed rotation and audit | M26 |
| enterprise_operations observability | adapt_required | Local JSON dashboards; Application Insights wiring not implemented | M27 |
| Docker / Container image | adapt_required | No Dockerfile in repository; image build pipeline planned M26 | M26 |
| platform_alm Gate G | reference_only | Native production deployment remains blocked by design until authorised evidence | M28 |
| copilot / Graph mock providers | reference_only | Must not be deployed as live Microsoft 365 integration in Azure demo | M25 |
