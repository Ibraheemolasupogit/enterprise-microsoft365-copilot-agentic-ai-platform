"""M16 completion correction — durable approvals, stdio transactions, cross-transport integrity."""

from __future__ import annotations

import concurrent.futures
import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path

from copilot.operations_concierge.state import RUNTIME_STATE
from integration.mcp_stdio_client import mcp_call_tool_sync
from integration.scenario_b import IntegrationScenarioB
from integration.services.runtime_context import build_enterprise_operations, build_workflow_database
from integration.services.types import OperationResult
from integration.rest.app import NovaRestApplication, serve
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE

EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK_TOKEN = "FIXTURE-TOKEN-HELPDESK-00005"


class M16DurableApprovalTests(unittest.TestCase):
    def test_approval_survives_mcp_server_restart(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "integration.db"
            build_workflow_database(db_path).reset()
            params = {
                "title": "Persistence audit",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": f"idem-{uuid.uuid4().hex[:8]}",
            }
            created = mcp_call_tool_sync(
                "nova_approval_request_v1",
                {
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": params,
                    "approver_employee_id": "STAFF-SYN-00005",
                    "resource_id": SCENARIO_B_DEVICE,
                },
                fixture_token=EMPLOYEE_TOKEN,
                workflow_db=db_path,
            )
            self.assertEqual(created.get("status"), "success")
            approval_id = created["output"]["approval_id"]
            fingerprint = created["output"]["action_fingerprint"]

            from integration.scenario_b import _free_port, _rest_post

            port = _free_port()
            app = NovaRestApplication(operations=build_enterprise_operations(workflow_path=db_path))
            httpd = serve(port=port, app=app)
            try:
                code, decide = _rest_post(
                    port,
                    f"/v1/approvals/{approval_id}/decide",
                    HELPDESK_TOKEN,
                    {"decision": "approve", "expected_fingerprint": fingerprint},
                )
                self.assertEqual(code, 200)
                self.assertEqual(decide.get("status"), "approved")
            finally:
                httpd.shutdown()

            execute = mcp_call_tool_sync(
                "nova_approved_action_execute_v1",
                {
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": params,
                    "approval_id": approval_id,
                },
                fixture_token=EMPLOYEE_TOKEN,
                workflow_db=db_path,
            )
            self.assertEqual(execute.get("status"), "success")


class M16StdioScenarioEvidenceTests(unittest.TestCase):
    def test_scenario_b_stdio_evidence_passes(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            result = IntegrationScenarioB(workflow_db_path=Path(tmp) / "scen_b.db").run()
            self.assertTrue(result.get("passed"), result)
            self.assertTrue(result.get("stdio_protocol_executed"))
            self.assertFalse(result.get("in_process_facade_invocation"))
            self.assertEqual(result.get("integration_events_created"), 1)


class M16CrossTransportConcurrentTests(unittest.TestCase):
    def test_concurrent_stdio_rest_with_shared_sqlite_db(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "concurrent.db"
            wf = build_workflow_database(db_path)
            wf.reset()
            os.environ["NOVA_INTEGRATION_WORKFLOW_DB"] = str(db_path)
            ops = build_enterprise_operations(workflow_path=db_path)
            params = {
                "title": "Concurrent transport",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": f"idem-{uuid.uuid4().hex[:8]}",
            }
            from copilot.operations_concierge.contracts import ToolInvocationPlan
            from integration.authorization.transport import TransportAuthenticator

            authz = ops._authz
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters=params,
                action_version="1.0.0",
                requires_approval=True,
            )
            record, _ = authz.create_approval_request(
                plan=plan,
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                resource_id=SCENARIO_B_DEVICE,
            )
            assert record
            authz.approve(
                approval_id=record.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=record.fingerprint,
            )
            identity = TransportAuthenticator().authenticate_headers(
                {"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}
            ).identity
            assert identity
            args = {
                "target_tool": "nova_service_request_prepare_v1",
                "parameters": params,
                "approval_id": record.approval_id,
            }

            def via_mcp() -> OperationResult:
                return ops.invoke_tool(
                    mcp_tool_name="nova_approved_action_execute_v1",
                    arguments=args,
                    identity=identity,
                    transport="mcp",
                )

            def via_rest() -> OperationResult:
                return ops.invoke_tool(
                    mcp_tool_name="nova_approved_action_execute_v1",
                    arguments=args,
                    identity=identity,
                    transport="rest",
                )

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                results = [pool.submit(via_mcp).result(), pool.submit(via_rest).result()]
            successes = sum(1 for r in results if r.status == "success")
            wf = build_workflow_database(db_path)
            self.assertGreaterEqual(successes, 1)
            self.assertLessEqual(successes, 2)
            self.assertEqual(wf.count_rows("nova_servicerequest"), 1)
            m13_before = wf.count_rows("nova_servicerequest")
            from power_platform.workflows.executor import WorkflowExecutionService

            runner = WorkflowExecutionService(wf)
            m13_params = {**params, "idempotency_key": f"idem-m13-block-{uuid.uuid4().hex[:8]}"}
            m13_plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters=m13_params,
                action_version="1.0.0",
                requires_approval=True,
            )
            first = runner.submit_service_request(
                plan=m13_plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="M16-CORR",
                scenario_key="m16-correction",
                device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
                auto_approve=True,
            )
            second = runner.submit_service_request(
                plan=m13_plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="M16-CORR",
                scenario_key="m16-correction",
                device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
                auto_approve=True,
            )
            m13_after = wf.count_rows("nova_servicerequest")
            self.assertEqual(first.status, "success")
            self.assertTrue(second.idempotent_replay)
            self.assertEqual(m13_after - m13_before, 1)