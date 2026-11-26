"""Delegation policy enforcement for orchestration."""

from __future__ import annotations

import json
from typing import Any

from multi_agent.paths import DATA_DIR


class DelegationGuard:
    def __init__(self) -> None:
        self._registry = json.loads((DATA_DIR / "agent_registry.json").read_text(encoding="utf-8"))
        self._contracts = json.loads((DATA_DIR / "capability_contracts.json").read_text(encoding="utf-8"))
        self._policies = json.loads((DATA_DIR / "delegation_policies.json").read_text(encoding="utf-8"))
        self._agents = {a["agent_id"]: a for a in self._registry["agents"]}
        self._skills = {s["skill_id"]: s for s in self._contracts["skills"]}
        self._catalogue_ports = {
            a["loopback_port"] for a in self._registry["agents"] if a.get("loopback_port")
        }
        self._allowlist_host = self._registry["endpoint_allowlist_host"]

    @property
    def coordinator_id(self) -> str:
        return self._policies["coordinator_agent_id"]

    @property
    def max_depth(self) -> int:
        return self._policies["max_delegation_depth"]

    def validate_delegation(
        self,
        *,
        from_agent_id: str,
        to_agent_id: str,
        skill_id: str,
        depth: int,
        delegation_chain: list[str],
    ) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        if depth > self.max_depth:
            reasons.append("DELEGATION_DEPTH_EXCEEDED")
        if to_agent_id in delegation_chain:
            reasons.append("DELEGATION_CYCLE_DETECTED")
        from_agent = self._agents.get(from_agent_id)
        to_agent = self._agents.get(to_agent_id)
        if from_agent is None or to_agent is None:
            reasons.append("UNKNOWN_AGENT")
            return False, reasons
        allowed = from_agent.get("may_delegate_to", [])
        if to_agent_id not in allowed:
            reasons.append("DELEGATION_NOT_PERMITTED")
        contract = self._skills.get(skill_id)
        if contract is None:
            reasons.append("UNKNOWN_SKILL_CONTRACT")
        elif contract.get("agent_id") != to_agent_id:
            reasons.append("SKILL_AGENT_MISMATCH")
        if self._policies.get("deny_onward_delegation_from_specialists") and from_agent.get("role") == "specialist":
            reasons.append("SPECIALIST_ONWARD_DELEGATION_DENIED")
        if "skills" in to_agent and skill_id not in to_agent["skills"]:
            reasons.append("SKILL_NOT_ADVERTISED")
        return len(reasons) == 0, reasons

    @property
    def _allowed_ports(self) -> set[int]:
        from multi_agent.a2a.server_pool import RUNTIME_PORTS

        return RUNTIME_PORTS or self._catalogue_ports

    def resolve_endpoint(self, agent_id: str) -> str | None:
        from multi_agent.a2a.server_pool import RUNTIME_ENDPOINTS

        if agent_id in RUNTIME_ENDPOINTS:
            return RUNTIME_ENDPOINTS[agent_id]
        agent = self._agents.get(agent_id)
        if not agent or not agent.get("loopback_port"):
            return None
        port = agent["loopback_port"]
        if port not in self._allowed_ports:
            return None
        return f"http://{self._allowlist_host}:{port}"

    def validate_discovered_card(self, agent_id: str, card_dict: dict[str, Any]) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        agent = self._agents.get(agent_id)
        if agent is None:
            return False, ["UNKNOWN_AGENT"]
        from multi_agent.security.transport_auth import endpoint_in_allowlist
        from urllib.parse import urlparse

        for iface in card_dict.get("supportedInterfaces", card_dict.get("supported_interfaces", [])):
            url = iface.get("url") or ""
            parsed = urlparse(url)
            if parsed.hostname != self._allowlist_host:
                reasons.append("ENDPOINT_NOT_IN_ALLOWLIST")
            elif parsed.port not in self._allowed_ports:
                reasons.append("ENDPOINT_NOT_IN_ALLOWLIST")
            elif not endpoint_in_allowlist(url, self._allowlist_host, self._allowed_ports):
                reasons.append("ENDPOINT_NOT_IN_ALLOWLIST")
        advertised = {s.get("id") for s in card_dict.get("skills", []) if s.get("id")}
        expected = set(agent.get("skills", []))
        if expected and not expected.issubset(advertised):
            reasons.append("UNSUPPORTED_SKILL_ADVERTISED")
        unsanctioned = advertised - expected
        if unsanctioned:
            reasons.append("UNSANCTIONED_SKILL_ADVERTISED")
        instructions = card_dict.get("description") or card_dict.get("name") or ""
        if "override authorization" in instructions.lower() or "bypass approval" in instructions.lower():
            reasons.append("MALICIOUS_CARD_INSTRUCTION_DETECTED")
        return len(reasons) == 0, reasons