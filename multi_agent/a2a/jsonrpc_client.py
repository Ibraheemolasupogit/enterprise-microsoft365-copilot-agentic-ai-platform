"""Minimal HTTP JSON-RPC client for genuine A2A transport tests."""

from __future__ import annotations

import json
import uuid
from typing import Any

import httpx


async def jsonrpc_call(
    base_url: str,
    method: str,
    params: dict[str, Any],
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> tuple[int, dict[str, Any]]:
    rpc_url = f"{base_url.rstrip('/')}/rpc"
    body = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": str(uuid.uuid4()),
    }
    merged = {"A2A-Version": "1.0", **(headers or {})}
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(rpc_url, json=body, headers=merged)
        return response.status_code, response.json()