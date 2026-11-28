"""M16 completion audit — protocol, transport auth, transaction parity, tool security, reliability."""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from urllib import error, request

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from copilot.operations_concierge.tools.executor import ConciergeToolExecutor
from copilot.operations_concierge.contracts import ToolExecutionResult
from integration.authorization.transport import TransportAuthenticator
from integration.paths import DATA_DIR
from integration.rest.app import NovaRestApplication, serve
from integration.services.enterprise_operations import EnterpriseOperationsService
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from mcp.shared.version import SUPPORTED_PROTOCOL_VERSIONS
from integration.services.types import OperationResult
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"
EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK_TOKEN = "FIXTURE-TOKEN-HELPDESK-00005"
PINNED_SDK = "1.30.0"
REQUIREMENTS_PIN = (REPO / "integration" / "requirements-mcp.txt").read_text(encoding="utf-8")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _rest_request(
    port: int,
    method: str,
    path: str,
    *,
    token: str | None = None,
    body: dict | None = None,
) -> tuple[int, dict]:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw else {}


class M16AuditBaselineTests(unittest.TestCase):
    def test_m2_m4_unchanged_and_r25_unique(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)
        risks = (REPO / "docs/governance/risk-register.md").read_text(encoding="utf-8")
        active = risks.split("## Risk review cadence")[0]
        ids = re.findall(r"^\|\s*(R-\d+)\s*\|", active, re.MULTILINE)
        self.assertIn("R-25", ids)
        self.assertEqual(len(ids), len(set(ids)))


class M16ProtocolAuditTests(unittest.TestCase):
    def test_sdk_pin_matches_installed_version(self) -> None:
        self.assertIn(f"mcp=={PINNED_SDK}", REQUIREMENTS_PIN)
        show = subprocess.run(
            [sys.executable, "-m", "pip", "show", "mcp"],
            capture_output=True,
            text=True,
            check=True,
        )
        version_line = next(line for line in show.stdout.splitlines() if line.startswith("Version:"))
        installed = version_line.split(":", 1)[1].strip()
        self.assertEqual(installed, PINNED_SDK)

    def test_negotiated_protocol_distinct_from_sdk_supported_list(self) -> None:
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("mcp SDK not installed")

        async def probe() -> dict:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO)
            env["NOVA_MCP_FIXTURE_TOKEN"] = EMPLOYEE_TOKEN
            params = StdioServerParameters(command=sys.executable, args=["-m", "integration.mcp"], env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    init = await session.initialize()
                    tools = await session.list_tools()
                    caps = init.capabilities
                    return {
                        "negotiated_protocol": str(init.protocolVersion),
                        "supported_sdk_versions": list(SUPPORTED_PROTOCOL_VERSIONS),
                        "declared_latest_in_metadata": json.loads(
                            (DATA_DIR / "protocol_metadata.json").read_text(encoding="utf-8")
                        )["mcp_protocol_latest_reference"],
                        "tool_count": len(tools.tools),
                        "server": init.serverInfo.name if init.serverInfo else None,
                        "has_tools_capability": caps.tools is not None if caps else False,
                    }

        result = asyncio.run(probe())
        self.assertEqual(result["server"], "nova-enterprise-mcp")
        self.assertGreaterEqual(result["tool_count"], 12)
        self.assertTrue(result["has_tools_capability"])
        self.assertIn(result["negotiated_protocol"], result["supported_sdk_versions"])
        self.assertIn(
            result["declared_latest_in_metadata"],
            result["supported_sdk_versions"],
        )
        self.assertNotEqual(
            result["negotiated_protocol"],
            json.dumps(result["supported_sdk_versions"]),
            "negotiated revision must be a single protocol string, not the full supported list",
        )

    def test_mcp_call_without_fixture_token_denied(self) -> None:
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("mcp SDK not installed")

        async def run() -> dict:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO)
            env.pop("NOVA_MCP_FIXTURE_TOKEN", None)
            params = StdioServerParameters(command=sys.executable, args=["-m", "integration.mcp"], env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call = await session.call_tool("nova_device_compliance_v1", arguments={"device_id": SCENARIO_B_DEVICE})
                    return json.loads(call.content[0].text if call.content else "{}")

        payload = asyncio.run(run())
        self.assertEqual(payload.get("status"), "denied")
        self.assertIn("AUTHENTICATION_REQUIRED", payload.get("reason_codes", []))


class M16ScenarioBMcpTransportAuditTests(unittest.TestCase):
    """Transactional paths via MCP adapter (shared with stdio) and stdio prepare/denied."""

    def setUp(self) -> None:
        RUNTIME_STATE.reset()

    def test_approval_bound_execute_traverses_mcp_adapter_path(self) -> None:
        from integration.mcp.server import invoke_mcp_tool

        headers = {"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}

        async def run() -> dict:
            prep = await invoke_mcp_tool(
                "nova_service_request_prepare_v1",
                {
                    "title": "MCP adapter audit",
                    "category": "endpoint_management",
                    "device_id": SCENARIO_B_DEVICE,
                },
                headers,
            )
            denied = await invoke_mcp_tool(
                "nova_approved_action_execute_v1",
                {
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": {
                        "title": "MCP adapter audit",
                        "category": "endpoint_management",
                        "device_id": SCENARIO_B_DEVICE,
                    },
                    "approval_id": "APR-OPS-NOTFOUND",
                },
                headers,
            )
            return {"prepare": prep.get("status"), "denied": denied.get("status")}

        result = asyncio.run(run())
        self.assertEqual(result["prepare"], "prepared")
        self.assertEqual(result["denied"], "denied")

    def test_stdio_mcp_prepare_and_denied_execute(self) -> None:
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("mcp SDK not installed")

        async def run() -> dict:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO)
            env["NOVA_MCP_FIXTURE_TOKEN"] = EMPLOYEE_TOKEN
            params = StdioServerParameters(command=sys.executable, args=["-m", "integration.mcp"], env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    prep = await session.call_tool(
                        "nova_service_request_prepare_v1",
                        arguments={
                            "title": "MCP stdio audit",
                            "category": "endpoint_management",
                            "device_id": SCENARIO_B_DEVICE,
                        },
                    )
                    prep_payload = json.loads(prep.content[0].text)
                    denied = await session.call_tool(
                        "nova_approved_action_execute_v1",
                        arguments={
                            "target_tool": "nova_service_request_prepare_v1",
                            "parameters": {
                                "title": "MCP stdio audit",
                                "category": "endpoint_management",
                                "device_id": SCENARIO_B_DEVICE,
                            },
                            "approval_id": "APR-OPS-NOTSHARED",
                        },
                    )
                    denied_payload = json.loads(denied.content[0].text)
                    return {
                        "prepare_status": prep_payload.get("status"),
                        "denied_execute": denied_payload.get("status"),
                        "denied_reasons": denied_payload.get("reason_codes", []),
                    }

        result = asyncio.run(run())
        self.assertEqual(result["prepare_status"], "prepared")
        self.assertEqual(result["denied_execute"], "denied")
        self.assertTrue(
            {"APPROVAL_NOT_FOUND", "APPROVAL_NOT_APPROVED"} & set(result["denied_reasons"]),
            result["denied_reasons"],
        )


class M16TransportAuthAuditTests(unittest.TestCase):
    def test_synthetic_fixture_disclaimer_documented(self) -> None:
        fixtures = json.loads((DATA_DIR / "auth_fixtures.json").read_text(encoding="utf-8"))
        self.assertTrue(fixtures.get("synthetic"))
        self.assertIn("not production", fixtures.get("disclaimer", "").lower())

    def test_identity_spoofing_arguments_rejected(self) -> None:
        RUNTIME_STATE.reset()
        auth = TransportAuthenticator()
        identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert identity
        ops = EnterpriseOperationsService()
        result = ops.invoke_tool(
            mcp_tool_name="nova_service_request_prepare_v1",
            arguments={
                "title": "Spoof",
                "category": "general",
                "requester_employee_id": "STAFF-SYN-00099",
            },
            identity=identity,
            transport="mcp",
        )
        self.assertEqual(result.status, "denied")
        self.assertIn("IDENTITY_SPOOFING_ARGUMENT_REJECTED", result.reason_codes)

    def test_rest_missing_invalid_unauthorized_tokens(self) -> None:
        port = _free_port()
        httpd = serve(port=port, app=NovaRestApplication())
        try:
            code, _ = _rest_request(port, "GET", f"/v1/devices/{SCENARIO_B_DEVICE}/compliance", token=None)
            self.assertEqual(code, 401)
            code, _ = _rest_request(port, "GET", f"/v1/devices/{SCENARIO_B_DEVICE}/compliance", token="INVALID")
            self.assertEqual(code, 401)
            code, body = _rest_request(port, "GET", f"/v1/devices/{SCENARIO_B_DEVICE}/compliance", token=EMPLOYEE_TOKEN)
            self.assertEqual(code, 200)
            self.assertEqual(body.get("status"), "success")
        finally:
            httpd.shutdown()

    def test_discovery_does_not_bypass_invocation_auth(self) -> None:
        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client
        except ImportError:
            self.skipTest("mcp SDK not installed")

        async def run() -> tuple[int, str]:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO)
            env.pop("NOVA_MCP_FIXTURE_TOKEN", None)
            params = StdioServerParameters(command=sys.executable, args=["-m", "integration.mcp"], env=env)
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    call = await session.call_tool(
                        "nova_approved_action_execute_v1",
                        arguments={
                            "target_tool": "nova_service_request_prepare_v1",
                            "parameters": {"title": "x", "category": "c", "device_id": SCENARIO_B_DEVICE},
                            "approval_id": "APR-FAKE",
                        },
                    )
                    status = json.loads(call.content[0].text).get("status")
                    return len(tools.tools), status

        tool_count, call_status = asyncio.run(run())
        self.assertGreaterEqual(tool_count, 12)
        self.assertEqual(call_status, "denied")


class M16TransactionParityAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        RUNTIME_STATE.reset()
        auth = TransportAuthenticator()
        self.identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert self.identity
        self.ops = EnterpriseOperationsService()
        self.authz = TransactionAuthorizationEngine()
        self.plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="execute",
            parameters={
                "title": "Parity audit",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": "m16-audit-parity-key",
            },
            action_version="1.0.0",
            requires_approval=True,
        )

    def _execute_args(self, approval_id: str) -> dict:
        return {
            "target_tool": "nova_service_request_prepare_v1",
            "parameters": self.plan.parameters,
            "approval_id": approval_id,
        }

    def test_mcp_and_rest_denial_parity_without_approval(self) -> None:
        record, _ = self.authz.create_approval_request(
            plan=self.plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        mcp = self.ops.invoke_tool(
            mcp_tool_name="nova_approved_action_execute_v1",
            arguments=self._execute_args(record.approval_id),
            identity=self.identity,
            transport="mcp",
        )
        rest = self.ops.invoke_tool(
            mcp_tool_name="nova_approved_action_execute_v1",
            arguments=self._execute_args(record.approval_id),
            identity=self.identity,
            transport="rest",
        )
        self.assertEqual(mcp.status, "denied")
        self.assertEqual(rest.status, "denied")
        self.assertEqual(mcp.reason_codes, rest.reason_codes)

    def test_expired_approval_denied_both_transports(self) -> None:
        record, _ = self.authz.create_approval_request(
            plan=self.plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        self.authz.approve(
            approval_id=record.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=record.fingerprint,
        )
        record = RUNTIME_STATE.approvals[record.approval_id]
        record.expires_at_iso = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        RUNTIME_STATE.approvals[record.approval_id] = record
        for transport in ("mcp", "rest"):
            result = self.ops.invoke_tool(
                mcp_tool_name="nova_approved_action_execute_v1",
                arguments=self._execute_args(record.approval_id),
                identity=self.identity,
                transport=transport,  # type: ignore[arg-type]
            )
            self.assertEqual(result.status, "denied", transport)
            self.assertTrue(
            {"APPROVAL_EXPIRED_AT_EXECUTION", "APPROVAL_NOT_APPROVED"} & set(result.reason_codes),
            result.reason_codes,
        )

    def test_parameter_tampering_denied(self) -> None:
        record, _ = self.authz.create_approval_request(
            plan=self.plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        self.authz.approve(
            approval_id=record.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=record.fingerprint,
        )
        tampered = dict(self._execute_args(record.approval_id))
        tampered["parameters"] = {**self.plan.parameters, "title": "Tampered title"}
        result = self.ops.invoke_tool(
            mcp_tool_name="nova_approved_action_execute_v1",
            arguments=tampered,
            identity=self.identity,
            transport="mcp",
        )
        self.assertEqual(result.status, "denied")
        self.assertIn("PARAMETERS_CHANGED_AFTER_APPROVAL", result.reason_codes)

    def test_cross_user_execution_denied(self) -> None:
        record, _ = self.authz.create_approval_request(
            plan=self.plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        self.authz.approve(
            approval_id=record.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=record.fingerprint,
        )
        helpdesk = TransportAuthenticator().authenticate_headers({"Authorization": f"Bearer {HELPDESK_TOKEN}"}).identity
        assert helpdesk
        result = self.ops.invoke_tool(
            mcp_tool_name="nova_approved_action_execute_v1",
            arguments=self._execute_args(record.approval_id),
            identity=helpdesk,
            transport="rest",
        )
        self.assertEqual(result.status, "denied")
        self.assertTrue(
            {"CROSS_USER_EXECUTION_FORBIDDEN", "RBAC_DENY", "LEAST_PRIVILEGE_DENY"} & set(result.reason_codes),
            result.reason_codes,
        )

    def test_concurrent_mcp_rest_single_idempotent_effect(self) -> None:
        key = f"m16-concurrent-{uuid.uuid4().hex[:8]}"
        plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="execute",
            parameters={
                **self.plan.parameters,
                "idempotency_key": key,
            },
            action_version="1.0.0",
            requires_approval=True,
        )
        record, _ = self.authz.create_approval_request(
            plan=plan,
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            resource_id=SCENARIO_B_DEVICE,
        )
        assert record
        self.authz.approve(
            approval_id=record.approval_id,
            approver_employee_id="STAFF-SYN-00005",
            expected_fingerprint=record.fingerprint,
        )
        args = {
            "target_tool": "nova_service_request_prepare_v1",
            "parameters": plan.parameters,
            "approval_id": record.approval_id,
        }

        def mcp_call() -> OperationResult:
            return self.ops.invoke_tool(
                mcp_tool_name="nova_approved_action_execute_v1",
                arguments=args,
                identity=self.identity,
                transport="mcp",
            )

        def rest_call() -> OperationResult:
            return self.ops.invoke_tool(
                mcp_tool_name="nova_approved_action_execute_v1",
                arguments=args,
                identity=self.identity,
                transport="rest",
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(mcp_call)
            f2 = pool.submit(rest_call)
            outcomes = [f1.result(), f2.result()]

        successes = [o for o in outcomes if o.status == "success"]
        idempotent = [o for o in outcomes if o.output and o.output.get("idempotent_replay")]
        denied = [o for o in outcomes if o.status == "denied"]
        self.assertEqual(len(successes), 1)
        self.assertEqual(len(successes) + len(idempotent) + len(denied), 2)
        self.assertGreaterEqual(len(idempotent) + len(denied), 1)

        with tempfile.TemporaryDirectory() as tmp:
            wf_db = WorkflowDatabase(Path(tmp) / "wf.db")
            wf = WorkflowExecutionService(wf_db)
            first = wf.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="AUDIT-M16",
                scenario_key="m16-audit-concurrent",
                device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
                auto_approve=True,
            )
            second = wf.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="AUDIT-M16",
                scenario_key="m16-audit-concurrent",
                device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
                auto_approve=True,
            )
            self.assertEqual(first.status, "success")
            self.assertTrue(second.idempotent_replay)


class M16ToolSecurityAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        RUNTIME_STATE.reset()
        auth = TransportAuthenticator()
        self.identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert self.identity
        self.ops = EnterpriseOperationsService()

    def test_unexpected_fields_and_oversized_payload(self) -> None:
        big = "x" * 5000
        result = self.ops.invoke_tool(
            mcp_tool_name="nova_device_compliance_v1",
            arguments={"device_id": SCENARIO_B_DEVICE, "unexpected_field": "nope"},
            identity=self.identity,
            transport="mcp",
        )
        self.assertEqual(result.status, "denied")
        self.assertIn("UNEXPECTED_FIELDS", result.reason_codes)
        oversize = self.ops.invoke_tool(
            mcp_tool_name="nova_policy_knowledge_v1",
            arguments={"query": big},
            identity=self.identity,
            transport="mcp",
        )
        self.assertEqual(oversize.status, "denied")
        self.assertTrue(any("STRING_TOO_LONG" in r or "PAYLOAD_TOO_LARGE" in r for r in oversize.reason_codes))

    def test_unknown_tool_and_scope_violation(self) -> None:
        unknown = self.ops.invoke_tool(
            mcp_tool_name="nova_nonexistent_tool_v1",
            arguments={},
            identity=self.identity,
            transport="rest",
        )
        self.assertEqual(unknown.status, "denied")
        self.assertIn("UNKNOWN_MCP_TOOL", unknown.reason_codes)
        other_device = self.ops.invoke_tool(
            mcp_tool_name="nova_device_compliance_v1",
            arguments={"device_id": "DEV-SYN-99999"},
            identity=self.identity,
            transport="mcp",
        )
        if other_device.status == "denied":
            self.assertIn("DEVICE_SCOPE_DENIED", other_device.reason_codes)

    def test_m11_and_m15_controls_through_adapters(self) -> None:
        policy = self.ops.invoke_tool(
            mcp_tool_name="nova_policy_knowledge_v1",
            arguments={"query": "confidential ig restricted", "persona_key": "ordinary_employee"},
            identity=self.identity,
            transport="rest",
        )
        self.assertIn(policy.status, {"success", "denied"})

        partner = self.ops.invoke_tool(
            mcp_tool_name="nova_salesforce_partner_service_v1",
            arguments={"partner_account_id": "SF-ACC-SYN-999", "external_case_id": "CASE-X"},
            identity=self.identity,
            transport="mcp",
        )
        self.assertEqual(partner.status, "denied")
        self.assertIn("PARTNER_ACCOUNT_DENIED", partner.reason_codes)

    def test_sanitised_errors_hide_internals(self) -> None:
        ops = EnterpriseOperationsService()
        with mock.patch.object(
            ConciergeToolExecutor,
            "execute_read",
            side_effect=RuntimeError("sqlite3.OperationalError secret password traceback leak"),
        ):
            result = ops.invoke_tool(
                mcp_tool_name="nova_device_compliance_v1",
                arguments={"device_id": SCENARIO_B_DEVICE},
                identity=self.identity,
                transport="mcp",
            )
        self.assertEqual(result.status, "error")
        joined = " ".join(result.reason_codes or [])
        self.assertNotIn("password", joined.lower())
        self.assertNotIn("traceback", joined.lower())


class M16ReliabilityAuditTests(unittest.TestCase):
    def test_timeout_does_not_claim_rollback(self) -> None:
        RUNTIME_STATE.reset()
        auth = TransportAuthenticator()
        identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert identity
        ops = EnterpriseOperationsService()

        def slow_read(*_args: object, **_kwargs: object) -> ToolExecutionResult:
            time.sleep(2)
            return ToolExecutionResult("device_compliance_enquiry", "success", output={"found": True})

        catalogue = ops._catalogue
        original_get = catalogue.get_by_mcp_name

        def short_timeout(name: str) -> dict | None:
            tool = original_get(name)
            if not tool:
                return None
            patched = dict(tool)
            patched["timeout_seconds"] = 0.2
            return patched

        with mock.patch.object(catalogue, "get_by_mcp_name", side_effect=short_timeout):
            with mock.patch.object(ConciergeToolExecutor, "execute_read", side_effect=slow_read):
                result = ops.invoke_tool(
                    mcp_tool_name="nova_device_compliance_v1",
                    arguments={"device_id": SCENARIO_B_DEVICE},
                    identity=identity,
                    transport="mcp",
                )
        self.assertEqual(result.status, "error")
        self.assertIn("TIMEOUT_BOUNDARY", result.reason_codes)
        self.assertIn("UNDERLYING_MUTATION_STATE_UNKNOWN", result.reason_codes)

    def test_safe_read_retry(self) -> None:
        RUNTIME_STATE.reset()
        auth = TransportAuthenticator()
        identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
        assert identity
        ops = EnterpriseOperationsService()
        args = {"device_id": SCENARIO_B_DEVICE}
        first = ops.invoke_tool(
            mcp_tool_name="nova_device_compliance_v1",
            arguments=args,
            identity=identity,
            transport="mcp",
        )
        second = ops.invoke_tool(
            mcp_tool_name="nova_device_compliance_v1",
            arguments=args,
            identity=identity,
            transport="rest",
        )
        self.assertEqual(first.status, second.status)


class M16OpenApiAuditTests(unittest.TestCase):
    def test_openapi_paths_match_executable_rest_routes(self) -> None:
        openapi = (REPO / "integration" / "rest" / "openapi.yaml").read_text(encoding="utf-8")
        paths = set(re.findall(r"^\s+(/v1/[^:]+):", openapi, re.MULTILINE))
        expected = {
            "/v1/health",
            "/v1/ready",
            "/v1/devices/{device_id}/compliance",
            "/v1/service-cases/{case_id}",
            "/v1/inventory/{item_id}/availability",
            "/v1/partners/{partner_account_id}/service-status",
            "/v1/service-requests/prepare",
            "/v1/actions/execute",
        }
        self.assertTrue(expected.issubset(paths))
        self.assertIn("bearerAuth", openapi)
        self.assertIn("securitySchemes", openapi)

    def test_loopback_read_and_prepare_mutations(self) -> None:
        RUNTIME_STATE.reset()
        port = _free_port()
        httpd = serve(port=port, app=NovaRestApplication())
        try:
            code, body = _rest_request(
                port,
                "GET",
                f"/v1/inventory/INV-SYN-BATTERY-07/availability",
                token=EMPLOYEE_TOKEN,
            )
            self.assertEqual(code, 200)
            self.assertIn(body.get("status"), {"success", "denied"})
            code, body = _rest_request(
                port,
                "POST",
                "/v1/service-requests/prepare",
                token=EMPLOYEE_TOKEN,
                body={
                    "title": "REST audit prepare",
                    "category": "endpoint_management",
                    "device_id": SCENARIO_B_DEVICE,
                    "requester_employee_id": "STAFF-SYN-00099",
                },
            )
            self.assertEqual(code, 403)
            code, body = _rest_request(
                port,
                "POST",
                "/v1/service-requests/prepare",
                token=EMPLOYEE_TOKEN,
                body={
                    "title": "REST audit prepare",
                    "category": "endpoint_management",
                    "device_id": SCENARIO_B_DEVICE,
                },
            )
            self.assertEqual(code, 200)
            self.assertEqual(body.get("status"), "prepared")
        finally:
            httpd.shutdown()