"""Scenario B — clinical laptop failure via genuine MCP stdio and durable M13 approvals."""

from __future__ import annotations

import json
import socket
import uuid
from pathlib import Path
from typing import Any
from urllib import error, request

from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from integration.mcp_stdio_client import mcp_call_tool_sync
from integration.paths import INTEGRATION_WORKFLOW_DB
from integration.services.runtime_context import (
    WORKFLOW_DB_ENV,
    build_enterprise_operations,
    build_workflow_database,
    build_workflow_executor,
    resolve_integration_workflow_db,
)
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE

EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK_TOKEN = "FIXTURE-TOKEN-HELPDESK-00005"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _rest_post(port: int, path: str, token: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=data,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        return exc.code, json.loads(raw) if raw else {}


class IntegrationScenarioB:
    SCENARIO_KEY = "SCEN-B-laptop-lifecycle-m16"

    def __init__(self, workflow_db_path: Path | None = None) -> None:
        self._workflow_path = resolve_integration_workflow_db(workflow_db_path)

    def run(self) -> dict[str, Any]:
        RUNTIME_STATE.reset()
        correlation_id = f"CORR-M16-B-{uuid.uuid4().hex[:8].upper()}"
        db = build_workflow_database(self._workflow_path)
        db.reset()
        idem_key = f"m16-scen-b-stdio-{uuid.uuid4().hex[:8]}"

        steps: list[dict[str, Any]] = []
        exec_params = {
            "title": "Clinical laptop failure — MCP stdio",
            "category": "endpoint_management",
            "device_id": SCENARIO_B_DEVICE,
            "idempotency_key": idem_key,
        }

        compliance = mcp_call_tool_sync(
            "nova_device_compliance_v1",
            {"device_id": SCENARIO_B_DEVICE},
            fixture_token=EMPLOYEE_TOKEN,
            workflow_db=self._workflow_path,
        )
        steps.append({"step": "device_compliance_stdio_mcp", "transport": "mcp_stdio", "result": compliance})

        policy = mcp_call_tool_sync(
            "nova_policy_knowledge_v1",
            {"query": "clinical laptop intune compliance ward", "persona_key": "clinical_employee"},
            fixture_token=EMPLOYEE_TOKEN,
            workflow_db=self._workflow_path,
        )
        steps.append({"step": "policy_knowledge_stdio_mcp", "transport": "mcp_stdio", "result": policy})

        prepare = mcp_call_tool_sync(
            "nova_service_request_prepare_v1",
            {
                "title": exec_params["title"],
                "category": exec_params["category"],
                "device_id": SCENARIO_B_DEVICE,
            },
            fixture_token=EMPLOYEE_TOKEN,
            workflow_db=self._workflow_path,
        )
        steps.append({"step": "service_request_prepare_stdio_mcp", "transport": "mcp_stdio", "result": prepare})

        approval_req = mcp_call_tool_sync(
            "nova_approval_request_v1",
            {
                "target_tool": "nova_service_request_prepare_v1",
                "parameters": exec_params,
                "approver_employee_id": "STAFF-SYN-00005",
                "resource_id": SCENARIO_B_DEVICE,
            },
            fixture_token=EMPLOYEE_TOKEN,
            workflow_db=self._workflow_path,
        )
        steps.append({"step": "approval_request_stdio_mcp", "transport": "mcp_stdio", "result": approval_req})
        approval_id = (approval_req.get("output") or {}).get("approval_id")
        fingerprint = (approval_req.get("output") or {}).get("action_fingerprint")

        denied = mcp_call_tool_sync(
            "nova_approved_action_execute_v1",
            {
                "target_tool": "nova_service_request_prepare_v1",
                "parameters": exec_params,
                "approval_id": approval_id or "APR-MISSING",
            },
            fixture_token=EMPLOYEE_TOKEN,
            workflow_db=self._workflow_path,
        )
        steps.append({"step": "execute_before_human_approval_denied", "transport": "mcp_stdio", "result": denied})

        from integration.rest.app import NovaRestApplication, serve

        port = _free_port()
        app = NovaRestApplication(operations=build_enterprise_operations(workflow_path=self._workflow_path))
        httpd = serve(host="127.0.0.1", port=port, app=app)
        try:
            code, decide = _rest_post(
                port,
                f"/v1/approvals/{approval_id}/decide",
                HELPDESK_TOKEN,
                {"decision": "approve", "expected_fingerprint": fingerprint},
            )
            steps.append(
                {
                    "step": "human_approval_via_rest_service",
                    "transport": "rest_loopback",
                    "http_status": code,
                    "result": decide,
                    "note": "Human approval is not exposed as an unrestricted MCP agent tool",
                }
            )

            execute = mcp_call_tool_sync(
                "nova_approved_action_execute_v1",
                {
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": exec_params,
                    "approval_id": approval_id,
                },
                fixture_token=EMPLOYEE_TOKEN,
                workflow_db=self._workflow_path,
            )
            steps.append({"step": "execute_after_approval_stdio_mcp", "transport": "mcp_stdio", "result": execute})

            restart_execute = mcp_call_tool_sync(
                "nova_approved_action_execute_v1",
                {
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": exec_params,
                    "approval_id": approval_id,
                },
                fixture_token=EMPLOYEE_TOKEN,
                workflow_db=self._workflow_path,
            )
            steps.append(
                {
                    "step": "mcp_server_restart_duplicate_execute",
                    "transport": "mcp_stdio",
                    "new_server_process": True,
                    "result": restart_execute,
                }
            )

            rest_exec_code, rest_exec = _rest_post(
                port,
                "/v1/actions/execute",
                EMPLOYEE_TOKEN,
                {
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": exec_params,
                    "approval_id": approval_id,
                },
            )
            steps.append(
                {
                    "step": "rest_execute_after_mcp_consumed",
                    "transport": "rest_loopback",
                    "http_status": rest_exec_code,
                    "result": rest_exec,
                }
            )
        finally:
            httpd.shutdown()

        m13_contract_params = {
            **exec_params,
            "idempotency_key": f"m13-contract-{uuid.uuid4().hex[:8]}",
        }
        plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="execute",
            parameters=m13_contract_params,
            action_version="1.0.0",
            requires_approval=True,
        )
        workflow = build_workflow_executor(db)
        before_count = db.count_rows("nova_integrationevent")
        m13 = workflow.submit_service_request(
            plan=plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            approval_id=None,
            business_unit_id="BU-SYN-CLINICAL",
            session_id=f"M16-{uuid.uuid4().hex[:8]}",
            scenario_key=self.SCENARIO_KEY,
            device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
            auto_approve=True,
        )
        m13_dup = workflow.submit_service_request(
            plan=plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id=SCENARIO_B_EMPLOYEE,
            approver_employee_id="STAFF-SYN-00005",
            approval_id=None,
            business_unit_id="BU-SYN-CLINICAL",
            session_id=f"M16-{uuid.uuid4().hex[:8]}",
            scenario_key=self.SCENARIO_KEY,
            device_evidence_ref="intune/output/scenario_b_endpoint_evidence.json",
            auto_approve=True,
        )
        after_count = db.count_rows("nova_integrationevent")

        passed = (
            compliance.get("status") == "success"
            and policy.get("status") in {"success", "denied"}
            and prepare.get("status") == "prepared"
            and approval_req.get("status") == "success"
            and denied.get("status") == "denied"
            and code == 200
            and decide.get("status") == "approved"
            and execute.get("status") == "success"
            and restart_execute.get("status") in {"denied", "success"}
            and (
                restart_execute.get("status") == "denied"
                or (restart_execute.get("output") or {}).get("idempotent_replay")
            )
            and rest_exec.get("status") in {"denied", "success"}
            and m13.status == "success"
            and m13_dup.idempotent_replay
            and (after_count - before_count) == 1
        )

        return {
            "scenario_key": self.SCENARIO_KEY,
            "passed": passed,
            "correlation_id": correlation_id,
            "execution_mode": "mcp_stdio_protocol",
            "stdio_protocol_executed": True,
            "in_process_facade_invocation": False,
            "persistent_workflow_db_env": WORKFLOW_DB_ENV,
            "persistent_workflow_db_path": str(self._workflow_path),
            "m13_contract": "implemented_m13_local",
            "integration_events_created": after_count - before_count,
            "steps": steps,
            "live_mcp_cloud_host": False,
        }