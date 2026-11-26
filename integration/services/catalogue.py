"""Enterprise MCP tool catalogue loader."""

from __future__ import annotations

import json
from typing import Any

from integration.paths import DATA_DIR


class EnterpriseToolCatalogue:
    def __init__(self) -> None:
        self._raw = json.loads((DATA_DIR / "enterprise_tool_catalogue.json").read_text(encoding="utf-8"))
        self._by_mcp = {t["mcp_name"]: t for t in self._raw["tools"]}
        self._by_internal = {t["internal_tool_id"]: t for t in self._raw["tools"]}

    @property
    def catalogue_id(self) -> str:
        return str(self._raw["catalogue_id"])

    def list_tools(self) -> list[dict[str, Any]]:
        return list(self._raw["tools"])

    def get_by_mcp_name(self, name: str) -> dict[str, Any] | None:
        return self._by_mcp.get(name)

    def get_by_internal_id(self, internal_id: str) -> dict[str, Any] | None:
        return self._by_internal.get(internal_id)

    def internal_id_for_mcp(self, mcp_name: str) -> str | None:
        tool = self._by_mcp.get(mcp_name)
        return str(tool["internal_tool_id"]) if tool else None