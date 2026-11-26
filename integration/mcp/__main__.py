"""Run NOVA enterprise MCP server on stdio."""

from __future__ import annotations

import anyio

from integration.mcp.server import run_stdio_server


def main() -> int:
    anyio.run(run_stdio_server)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())