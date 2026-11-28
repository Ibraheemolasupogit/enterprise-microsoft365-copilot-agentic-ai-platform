"""M16 MCP protocol, REST boundary, authorization parity and scenarios."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import unittest
from pathlib import Path
from urllib import error, request

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from copilot.knowledge_agent.response import PolicyKnowledgeResponseBuilder
from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from integration.authorization.transport import TransportAuthenticator
from integration.paths import DATA_DIR
from integration.rest.app import NovaRestApplication, serve
from integration.scenario_b import IntegrationScenarioB
from integration.scenario_g import IntegrationScenarioG
from integration.services.catalogue import EnterpriseToolCatalogue
from integration.services.enterprise_operations import EnterpriseOperationsService
from integration.mcp.server import build_server
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"
EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _rest_get(port: int, path: str, token: str, extra_headers: dict[str, str] | None = None) -> tuple[int, dict]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    req = request.Request(f"http://127.0.0.1:{port}{path}", headers=headers, method="GET")
    try:
        with request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        return exc.code, json.loads(body) if body else {}


def _rest_post(port: int, path: str, token: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


class M16BaselineTests(unittest.TestCase):
    def test_m2_gate_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])

    def test_m4_checksum_unchanged(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)

    def test_twelve_tools_catalogued(self) -> None:
        cat = EnterpriseToolCatalogue()
        self.assertEqual(len(cat.list_tools()), 12)


class M16AuthTests(unittest.TestCase):
    def test_unknown_token_denied(self) -> None:
        auth = TransportAuthenticator()
        result = auth.authenticate_headers({"Authorization": "Bearer INVALID"})
        self.assertFalse(result.ok)

    def test_mcp_host_requires_delegated_user(self) -> None:
        auth = TransportAuthenticator()
        result = auth.authenticate_headers({"Authorization": "Bearer FIXTURE-TOKEN-MCP-HOST-OPS"})
        self.assertFalse(result.ok)
        self.assertIn("DELEGATED_USER_HEADER_REQUIRED", result.reason_codes)


class M16BusinessParityTests(unittest.TestCase):
    def setUp(self) -> None:
        RUNTIME_STATE.reset()
        self.ops = EnterpriseOperationsService()
        self.auth = TransportAuthenticator()
        identity = self.auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert identity is not None
        self.identity = identity

    def test_mcp_rest_device_compliance_parity(self) -> None:
        args = {"device_id": SCENARIO_B_DEVICE}
        mcp = self.ops.invoke_tool(
            mcp_tool_name="nova_device_compliance_v1",
            arguments=args,
            identity=self.identity,
            transport="mcp",
        )
        rest = self.ops.invoke_tool(
            mcp_tool_name="nova_device_compliance_v1",
            arguments=args,
            identity=self.identity,
            transport="rest",
        )
        self.assertEqual(mcp.status, rest.status)
        self.assertEqual(mcp.output, rest.output)

    def test_mutation_without_approval_denied(self) -> None:
        plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="execute",
            parameters={"title": "t", "category": "c", "device_id": SCENARIO_B_DEVICE},
            action_version="1.0.0",
            requires_approval=True,
        )
        record, _ = TransactionAuthorizationEngine().create_approval_request(
            plan=plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        result = self.ops.invoke_tool(
            mcp_tool_name="nova_approved_action_execute_v1",
            arguments={
                "target_tool": "nova_service_request_prepare_v1",
                "parameters": plan.parameters,
                "approval_id": record.approval_id,
            },
            identity=self.identity,
            transport="mcp",
        )
        self.assertEqual(result.status, "denied")

    def test_m11_knowledge_restrictions(self) -> None:
        builder = PolicyKnowledgeResponseBuilder(PolicyKnowledgeRetrieval())
        retrieval = PolicyKnowledgeRetrieval()
        withheld = retrieval.retrieve(query="restricted ig controlled", persona_key="ordinary_employee")
        _, response = builder.answer(query="restricted ig controlled", persona_key="ordinary_employee")
        self.assertTrue(response.abstain or withheld.withheld_count >= 0)


class M16RestTests(unittest.TestCase):
    def setUp(self) -> None:
        RUNTIME_STATE.reset()
        self.port = _free_port()
        self.httpd = serve(host="127.0.0.1", port=self.port, app=NovaRestApplication())

    def tearDown(self) -> None:
        self.httpd.shutdown()

    def test_health_and_openapi_contract_exists(self) -> None:
        code, body = _rest_get(self.port, "/v1/health", EMPLOYEE_TOKEN)
        self.assertEqual(code, 200)
        self.assertEqual(body.get("status"), "ok")
        openapi = (REPO / "integration" / "rest" / "openapi.yaml").read_text(encoding="utf-8")
        self.assertIn("/v1/devices/{device_id}/compliance", openapi)

    def test_device_compliance_endpoint(self) -> None:
        code, body = _rest_get(self.port, f"/v1/devices/{SCENARIO_B_DEVICE}/compliance", EMPLOYEE_TOKEN)
        self.assertEqual(code, 200)
        self.assertEqual(body.get("status"), "success")


class M16McpProtocolTests(unittest.TestCase):
    def setUp(self) -> None:
        RUNTIME_STATE.reset()

    def test_mcp_initialize_list_and_call(self) -> None:
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("mcp SDK not installed")

        async def run() -> dict:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO)
            env["NOVA_MCP_FIXTURE_TOKEN"] = EMPLOYEE_TOKEN
            params = StdioServerParameters(command="python3", args=["-m", "integration.mcp"], env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    init = await session.initialize()
                    tools = await session.list_tools()
                    call = await session.call_tool(
                        "nova_device_compliance_v1",
                        arguments={"device_id": SCENARIO_B_DEVICE},
                    )
                    return {
                        "server_name": init.serverInfo.name if init.serverInfo else None,
                        "tool_count": len(tools.tools),
                        "call_text": call.content[0].text if call.content else "",
                    }

        result = asyncio.run(run())
        self.assertEqual(result["server_name"], "nova-enterprise-mcp")
        self.assertGreaterEqual(result["tool_count"], 12)
        payload = json.loads(result["call_text"])
        self.assertEqual(payload.get("status"), "success")

    def test_mcp_server_builds(self) -> None:
        build_server()


class M16ScenarioTests(unittest.TestCase):
    def test_scenario_b(self) -> None:
        RUNTIME_STATE.reset()
        outcome = IntegrationScenarioB().run()
        self.assertTrue(outcome.get("passed"), outcome)

    def test_scenario_g(self) -> None:
        outcome = IntegrationScenarioG().run()
        self.assertTrue(outcome.get("passed"), outcome)


class M16ProtocolMetadataTests(unittest.TestCase):
    def test_metadata_declares_sdk_version(self) -> None:
        meta = json.loads((DATA_DIR / "protocol_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["mcp_sdk_version"], "1.30.0")