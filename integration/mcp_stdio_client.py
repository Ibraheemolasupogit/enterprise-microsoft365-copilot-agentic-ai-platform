"""Helpers for genuine MCP stdio client invocation in scenarios and tests."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent


async def mcp_call_tool(
    tool_name: str,
    arguments: dict[str, Any] | None,
    *,
    fixture_token: str,
    workflow_db: Path | None = None,
    durable_ops_db: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> dict[str, Any]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["NOVA_MCP_FIXTURE_TOKEN"] = fixture_token
    if workflow_db is not None:
        env["NOVA_INTEGRATION_WORKFLOW_DB"] = str(workflow_db)
    if durable_ops_db is not None:
        env["NOVA_DURABLE_OPS_DB"] = str(durable_ops_db)
    if extra_env:
        env.update(extra_env)
    params = StdioServerParameters(command=sys.executable, args=["-m", "integration.mcp"], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments or {})
            text = result.content[0].text if result.content else "{}"
            return json.loads(text)


def mcp_call_tool_sync(
    tool_name: str,
    arguments: dict[str, Any] | None,
    *,
    fixture_token: str,
    workflow_db: Path | None = None,
    durable_ops_db: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> dict[str, Any]:
    return asyncio.run(
        mcp_call_tool(
            tool_name,
            arguments,
            fixture_token=fixture_token,
            workflow_db=workflow_db,
            durable_ops_db=durable_ops_db,
            extra_env=extra_env,
        )
    )