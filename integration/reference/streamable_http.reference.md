# Streamable HTTP MCP — reference architecture (M16)

**Status:** reference architecture · **not** locally executed as an authenticated network endpoint.

The local milestone implements **stdio** MCP only. Streamable HTTP is documented for production deployment behind Entra-protected ingress:

1. Bind to private networking or authenticated API Management.
2. Require `Authorization: Bearer` (Entra-issued) and `mcp-protocol-version` negotiation.
3. Reuse the same `EnterpriseOperationsService` facade — no duplicated business rules.
4. Disable anonymous discovery; tool lists require authenticated sessions.

Official MCP transport guidance should be re-validated before any cloud exposure. M16 completion recorded SDK `mcp==1.28.1`; current repository pin is `mcp==1.30.0` (stdio transport unchanged).