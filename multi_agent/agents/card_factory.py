"""Agent Card construction for registered specialists."""

from __future__ import annotations

import json

from a2a.types.a2a_pb2 import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, AgentProvider

from multi_agent.paths import DATA_DIR


def build_agent_card(agent_id: str, base_url: str) -> AgentCard:
    registry = json.loads((DATA_DIR / "agent_registry.json").read_text(encoding="utf-8"))
    agent = next(a for a in registry["agents"] if a["agent_id"] == agent_id)
    rpc_url = f"{base_url.rstrip('/')}/rpc"
    skills = [
        AgentSkill(
            id=skill_id,
            name=skill_id.replace("_", " ").title(),
            description=f"Approved {skill_id} capability for {agent_id}",
            tags=["synthetic", "m17"],
        )
        for skill_id in agent.get("skills", [])
    ]
    return AgentCard(
        name=agent_id,
        description=f"NOVA synthetic specialist {agent_id}",
        version="1.0.0",
        provider=AgentProvider(organization="NOVA Healthcare Services (synthetic)", url="https://example.invalid/nova"),
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(url=rpc_url, protocol_binding="JSONRPC", protocol_version="1.0"),
        ],
        default_input_modes=["application/json", "text/plain"],
        default_output_modes=["application/json", "text/plain"],
        skills=skills,
    )