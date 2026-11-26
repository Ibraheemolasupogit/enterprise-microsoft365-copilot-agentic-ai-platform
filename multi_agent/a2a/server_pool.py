"""Local loopback A2A specialist server pool."""

from __future__ import annotations

import json
import threading
import time
import socket
from dataclasses import dataclass
from typing import Any

RUNTIME_ENDPOINTS: dict[str, str] = {}
RUNTIME_PORTS: set[int] = set()


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

from a2a.server.agent_execution import AgentExecutor
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.routes.common import DefaultServerCallContextBuilder, ServerCallContextBuilder
from a2a.server.tasks import InMemoryTaskStore
from multi_agent.a2a.governed_request_handler import GovernedA2ARequestHandler
from multi_agent.agents.card_factory import build_agent_card
from multi_agent.agents.specialist_executor import SpecialistAgentExecutor
from multi_agent.paths import DATA_DIR
from multi_agent.security.task_access_envelope import TaskAccessEnvelopeAuthority
from multi_agent.store.ownership_runtime import TASK_OWNERSHIP_STORE


@dataclass
class SpecialistServerHandle:
    agent_id: str
    base_url: str
    port: int
    thread: threading.Thread


class SpecialistServerPool:
    """Starts approved specialist agents on registry loopback ports."""

    _active: "SpecialistServerPool | None" = None

    def __init__(self) -> None:
        self._handles: list[SpecialistServerHandle] = []
        self._servers: list[Any] = []

    @classmethod
    def shutdown_active(cls) -> None:
        if cls._active is not None:
            cls._active.shutdown()
            cls._active = None

    def start(self) -> dict[str, str]:
        SpecialistServerPool.shutdown_active()
        global RUNTIME_ENDPOINTS, RUNTIME_PORTS
        RUNTIME_ENDPOINTS = {}
        RUNTIME_PORTS = set()
        registry = json.loads((DATA_DIR / "agent_registry.json").read_text(encoding="utf-8"))
        endpoints: dict[str, str] = {}
        for agent in registry["agents"]:
            if agent.get("role") != "specialist":
                continue
            port = _free_port()
            agent_id = agent["agent_id"]
            base_url = f"http://127.0.0.1:{port}"
            RUNTIME_ENDPOINTS[agent_id] = base_url
            RUNTIME_PORTS.add(port)
            server = self._build_server(agent_id, port)
            thread = threading.Thread(target=server.run, name=f"a2a-{agent_id}", daemon=True)
            thread.start()
            self._servers.append(server)
            self._handles.append(
                SpecialistServerHandle(agent_id=agent_id, base_url=base_url, port=port, thread=thread)
            )
            endpoints[agent_id] = base_url
            time.sleep(0.35)
        SpecialistServerPool._active = self
        return endpoints

    def shutdown(self) -> None:
        for server in self._servers:
            server.should_exit = True

    def _build_server(self, agent_id: str, port: int):
        from starlette.applications import Starlette
        from uvicorn import Config, Server

        base_url = f"http://127.0.0.1:{port}"
        card = build_agent_card(agent_id, base_url)
        executor: AgentExecutor = SpecialistAgentExecutor(agent_id)
        handler = GovernedA2ARequestHandler(
            agent_executor=executor,
            task_store=InMemoryTaskStore(),
            agent_card=card,
            agent_id=agent_id,
            ownership_store=TASK_OWNERSHIP_STORE,
            task_access_authority=TaskAccessEnvelopeAuthority(),
        )
        context_builder: ServerCallContextBuilder = DefaultServerCallContextBuilder()
        routes = create_agent_card_routes(card) + create_jsonrpc_routes(
            handler, "/rpc", context_builder=context_builder
        )
        app = Starlette(routes=routes)
        return Server(Config(app, host="127.0.0.1", port=port, log_level="error"))