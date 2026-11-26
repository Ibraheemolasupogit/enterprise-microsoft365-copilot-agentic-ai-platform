"""Governed agent registry and capability discovery."""

from __future__ import annotations

import json
from typing import Any

from google.protobuf.json_format import MessageToDict

from a2a.client.card_resolver import A2ACardResolver
from a2a.types.a2a_pb2 import AgentCard

from multi_agent.paths import DATA_DIR
from multi_agent.security.delegation_guard import DelegationGuard


class GovernedAgentRegistry:
    """Approved Agent Cards, skills and endpoints — discovery must match local contracts."""

    def __init__(self) -> None:
        self._raw = json.loads((DATA_DIR / "agent_registry.json").read_text(encoding="utf-8"))
        self._contracts = json.loads((DATA_DIR / "capability_contracts.json").read_text(encoding="utf-8"))
        self._guard = DelegationGuard()

    def list_agents(self) -> list[dict[str, Any]]:
        return list(self._raw["agents"])

    def get_agent(self, agent_id: str) -> dict[str, Any] | None:
        for agent in self._raw["agents"]:
            if agent["agent_id"] == agent_id:
                return agent
        return None

    def approved_skills(self, agent_id: str) -> list[dict[str, Any]]:
        return [s for s in self._contracts["skills"] if s["agent_id"] == agent_id]

    def health_snapshot(self) -> dict[str, Any]:
        return {
            "registry_id": self._raw["registry_id"],
            "synthetic": True,
            "agents": [
                {
                    "agent_id": a["agent_id"],
                    "role": a["role"],
                    "loopback_port": a.get("loopback_port"),
                    "availability": "local_runtime_managed",
                }
                for a in self._raw["agents"]
            ],
        }

    async def discover_and_validate(self, agent_id: str) -> dict[str, Any]:
        base_url = self._guard.resolve_endpoint(agent_id)
        if not base_url:
            return {"agent_id": agent_id, "ok": False, "reason_codes": ["NO_APPROVED_ENDPOINT"]}
        import asyncio

        import httpx

        last_exc: Exception | None = None
        for _ in range(5):
            try:
                async with httpx.AsyncClient(timeout=10.0) as httpx_client:
                    resolver = A2ACardResolver(httpx_client=httpx_client, base_url=base_url)
                    card = await resolver.get_agent_card()
                    last_exc = None
                    break
            except Exception as exc:  # noqa: BLE001 — protocol boundary
                last_exc = exc
                await asyncio.sleep(0.1)
        if last_exc is not None:
            return {
                "agent_id": agent_id,
                "ok": False,
                "reason_codes": ["CARD_RESOLUTION_FAILED"],
                "detail": type(last_exc).__name__,
            }
        card_dict = MessageToDict(card, preserving_proto_field_name=False)
        ok, reasons = self._guard.validate_discovered_card(agent_id, card_dict)
        return {
            "agent_id": agent_id,
            "ok": ok,
            "reason_codes": reasons,
            "agent_card": card_dict,
            "protocol_executed": True,
        }

    @staticmethod
    def card_summary(card: AgentCard) -> dict[str, Any]:
        return {
            "name": card.name,
            "version": card.version,
            "skill_ids": [s.id for s in card.skills],
            "interfaces": [
                {
                    "url": iface.url,
                    "protocol_binding": iface.protocol_binding,
                    "protocol_version": iface.protocol_version,
                }
                for iface in card.supported_interfaces
            ],
        }