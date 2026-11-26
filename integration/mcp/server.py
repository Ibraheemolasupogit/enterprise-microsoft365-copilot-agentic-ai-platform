"""Executable MCP server — stdio transport, tools backed by enterprise facade."""

from __future__ import annotations

import json
import os
from contextvars import ContextVar
from typing import Any

from mcp import types
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server

from integration.authorization.transport import TransportAuthenticator
from integration.services.catalogue import EnterpriseToolCatalogue
from integration.services.enterprise_operations import EnterpriseOperationsService
from integration.services.runtime_context import build_enterprise_operations

# Per-invocation transport headers set by tests or host (synthetic fixtures only).
MCP_TRANSPORT_HEADERS: ContextVar[dict[str, str]] = ContextVar("mcp_transport_headers", default={})

SERVER_NAME = "nova-enterprise-mcp"
SERVER_VERSION = "1.0.0"


def build_server(operations: EnterpriseOperationsService | None = None) -> Server:
    server = Server(SERVER_NAME)
    catalogue = EnterpriseToolCatalogue()
    ops = operations or build_enterprise_operations()
    authenticator = TransportAuthenticator()

    @server.list_tools()
    async def list_tools() -> list[types.Tool]:
        tools: list[types.Tool] = []
        for entry in catalogue.list_tools():
            schema = entry.get("input_schema") or {"type": "object", "properties": {}}
            hints = types.ToolAnnotations(
                title=entry["mcp_name"],
                readOnlyHint=not bool(entry.get("mutation")),
                destructiveHint=bool(entry.get("mutation")),
                idempotentHint=entry.get("idempotency") == "safe_read_retry",
            )
            tools.append(
                types.Tool(
                    name=entry["mcp_name"],
                    description=entry.get("business_purpose", ""),
                    inputSchema=schema,
                    annotations=hints,
                )
            )
        return tools

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any] | None) -> list[types.TextContent]:
        headers = dict(MCP_TRANSPORT_HEADERS.get())
        env_token = os.environ.get("NOVA_MCP_FIXTURE_TOKEN")
        if env_token and "Authorization" not in headers:
            headers["Authorization"] = f"Bearer {env_token}"
        return [types.TextContent(type="text", text=json.dumps(await invoke_mcp_tool(name, arguments, headers, ops, authenticator), sort_keys=True))]

    return server


async def invoke_mcp_tool(
    name: str,
    arguments: dict[str, Any] | None,
    headers: dict[str, str],
    operations: EnterpriseOperationsService | None = None,
    authenticator: TransportAuthenticator | None = None,
) -> dict[str, Any]:
    """Shared MCP tool invocation path (stdio handler and in-process audit probes)."""
    ops = operations or build_enterprise_operations()
    auth_engine = authenticator or TransportAuthenticator()
    auth = auth_engine.authenticate_headers(headers)
    if not auth.ok or not auth.identity:
        return {"status": "denied", "reason_codes": auth.reason_codes, "execution_id": None}
    result = ops.invoke_tool(
        mcp_tool_name=name,
        arguments=arguments,
        identity=auth.identity,
        transport="mcp",
        correlation_id=auth.correlation_id,
    )
    return result.to_dict()


async def run_stdio_server() -> None:
    server = build_server()
    init_options = InitializationOptions(
        server_name=SERVER_NAME,
        server_version=SERVER_VERSION,
        capabilities=server.get_capabilities(
            notification_options=NotificationOptions(),
            experimental_capabilities={},
        ),
    )
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, init_options)