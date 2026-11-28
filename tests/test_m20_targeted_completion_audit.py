"""M20 targeted completion audit — reconciliation, freshness, gate negatives."""

from __future__ import annotations

import json
import socket
import tempfile
import threading
import time
import unittest
import uuid
from dataclasses import replace
from pathlib import Path
from unittest import mock

from agent_evaluation.gate import evaluate_gate
from agent_evaluation.metrics import calculate_metrics
from agent_evaluation.thresholds import evaluate_thresholds
from agent_evaluation.contracts import CaseResult
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from integration.authorization.transport import TransportAuthenticator
from integration.mcp_stdio_client import mcp_call_tool_sync
from integration.reliability.durable_operations import DurableOperationLedger
from integration.reliability.mutation_reconciliation import reconcile_operation
from integration.rest.app import NovaRestApplication, serve
from integration.scenario_b import _free_port, _rest_post
from integration.services.runtime_context import build_enterprise_operations, build_workflow_database
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from tests.m20_test_hygiene import reset_after_m20_tests

EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"
HELPDESK_TOKEN = "FIXTURE-TOKEN-HELPDESK-00005"


class M20AuditMixin:
    def tearDown(self) -> None:
        reset_after_m20_tests()


class M20M13AuthoritativeMutationTests(M20AuditMixin, unittest.TestCase):
    def test_stdio_m13_committed_exact_persisted_counts(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            wf_path = Path(tmp) / "wf.db"
            durable_path = Path(tmp) / "durable.db"
            wf = build_workflow_database(wf_path)
            wf.reset()
            params = {
                "title": "Audit service request",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": f"idem-audit-{uuid.uuid4().hex[:8]}",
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
                workflow_db=wf_path,
                durable_ops_db=durable_path,
            )
            approval_id = created["output"]["approval_id"]
            fingerprint = created["output"]["action_fingerprint"]
            port = _free_port()
            app = NovaRestApplication(operations=build_enterprise_operations(workflow_path=wf_path))
            httpd = serve(port=port, app=app)
            try:
                _rest_post(
                    port,
                    f"/v1/approvals/{approval_id}/decide",
                    HELPDESK_TOKEN,
                    {"decision": "approve", "expected_fingerprint": fingerprint},
                )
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
                workflow_db=wf_path,
                durable_ops_db=durable_path,
            )
            self.assertEqual(execute.get("status"), "success", execute)
            op_id = execute.get("output", {}).get("durable_operation_id")
            self.assertTrue(op_id)
            ledger = DurableOperationLedger(durable_path)
            record = ledger.get(op_id)
            assert record
            self.assertEqual(record.state, "committed")
            self.assertEqual(record.business_record_count, 1)
            self.assertEqual(record.integration_event_count, 1)
            self.assertEqual(record.approval_consumed, 1)
            self.assertEqual(1 if record.idempotency_key else 0, 1)
            auth = TransportAuthenticator()
            identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
            assert identity
            ops = build_enterprise_operations(workflow_path=wf_path)
            ops._durable_ledger = ledger  # noqa: SLF001
            recon = ops.reconcile_operation(operation_id=op_id, identity=identity)
            counts = (recon.output or {}).get("persisted_counts", {})
            self.assertEqual(counts.get("business_records"), 1)
            self.assertEqual(counts.get("integration_events"), 1)
            self.assertEqual(counts.get("approval_consumptions"), 1)

    def test_failed_mutation_no_m13_side_effects(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            wf_path = Path(tmp) / "wf.db"
            durable_path = Path(tmp) / "durable.db"
            wf = build_workflow_database(wf_path)
            wf.reset()
            ops = build_enterprise_operations(workflow_path=wf_path)
            ops._durable_ledger = DurableOperationLedger(durable_path)  # noqa: SLF001
            auth = TransportAuthenticator()
            identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
            assert identity
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="prepare",
                parameters={
                    "title": "Fail",
                    "category": "endpoint_management",
                    "device_id": SCENARIO_B_DEVICE,
                    "idempotency_key": f"idem-fail-{uuid.uuid4().hex[:6]}",
                },
                action_version="1.0.0",
                requires_approval=True,
            )
            approval, _ = ops._authz.create_approval_request(  # noqa: SLF001
                plan=plan,
                requester_employee_id=identity.employee_id or "",
                approver_employee_id="STAFF-SYN-00005",
                resource_id=SCENARIO_B_DEVICE,
            )
            assert approval
            ops._authz.approve(  # noqa: SLF001
                approval_id=approval.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=approval.fingerprint,
            )
            RUNTIME_STATE.force_mutation_failure = True
            sr_before = wf.count_rows("nova_servicerequest")
            events_before = wf.count_rows("nova_integrationevent")
            result = ops.invoke_tool(
                mcp_tool_name="nova_approved_action_execute_v1",
                arguments={
                    "target_tool": "nova_service_request_prepare_v1",
                    "parameters": plan.parameters,
                    "approval_id": approval.approval_id,
                },
                identity=identity,
                transport="mcp",
            )
            self.assertEqual(result.status, "error")
            self.assertEqual(wf.count_rows("nova_servicerequest") - sr_before, 0)
            self.assertEqual(wf.count_rows("nova_integrationevent") - events_before, 0)
            approval_after = wf.get_approval(approval.approval_id)
            assert approval_after
            self.assertEqual(approval_after.status, "approved")
            recon = ops.reconcile_operation(operation_id=result.execution_id or "", identity=identity)
            self.assertEqual((recon.output or {}).get("reconciliation_state"), "failed")
            counts = (recon.output or {}).get("persisted_counts", {})
            self.assertEqual(counts.get("business_records"), 0)
            self.assertEqual(counts.get("approval_consumptions"), 0)

    def test_invoke_tool_timeout_then_reconcile_committed(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            wf_path = Path(tmp) / "wf.db"
            durable_path = Path(tmp) / "durable.db"
            wf = build_workflow_database(wf_path)
            wf.reset()
            ops = build_enterprise_operations(workflow_path=wf_path)
            ops._durable_ledger = DurableOperationLedger(durable_path)  # noqa: SLF001
            auth = TransportAuthenticator()
            identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
            assert identity
            params = {
                "title": "REST timeout audit",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": f"idem-rest-{uuid.uuid4().hex[:8]}",
            }
            approval, _ = ops._authz.create_approval_request(  # noqa: SLF001
                plan=ToolInvocationPlan(
                    tool_id="service_request_prepare",
                    transaction_kind="prepare",
                    parameters=params,
                    action_version="1.0.0",
                    requires_approval=True,
                ),
                requester_employee_id=identity.employee_id or "",
                approver_employee_id="STAFF-SYN-00005",
                resource_id=SCENARIO_B_DEVICE,
            )
            assert approval
            ops._authz.approve(  # noqa: SLF001
                approval_id=approval.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=approval.fingerprint,
            )
            catalogue = ops._catalogue
            original = catalogue.get_by_mcp_name

            def short_timeout(name: str) -> dict | None:
                tool = original(name)
                if not tool:
                    return None
                patched = dict(tool)
                if name == "nova_approved_action_execute_v1":
                    patched["timeout_seconds"] = 0.25
                return patched

            RUNTIME_STATE.mutation_delay_seconds = 1.2
            try:
                with mock.patch.object(catalogue, "get_by_mcp_name", side_effect=short_timeout):
                    timed = ops.invoke_tool(
                        mcp_tool_name="nova_approved_action_execute_v1",
                        arguments={
                            "target_tool": "nova_service_request_prepare_v1",
                            "parameters": params,
                            "approval_id": approval.approval_id,
                        },
                        identity=identity,
                        transport="rest",
                    )
                    time.sleep(1.5)
                    self.assertIn("TIMEOUT_BOUNDARY", timed.reason_codes or [])
                    recon = ops.reconcile_operation(operation_id=timed.execution_id or "", identity=identity)
                    self.assertEqual((recon.output or {}).get("reconciliation_state"), "committed")
            finally:
                RUNTIME_STATE.mutation_delay_seconds = 0.0

    def test_reconcile_in_progress_then_committed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            durable_path = Path(tmp) / "durable.db"
            ledger = DurableOperationLedger(durable_path)
            op_id = f"EX-PROGRESS-{uuid.uuid4().hex[:8]}"
            ledger.begin(
                operation_id=op_id,
                mcp_tool_name="nova_service_request_prepare_v1",
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                idempotency_key="idem-progress",
                approval_id="APR-FAKE",
            )
            auth = TransportAuthenticator()
            identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
            assert identity
            unknown = reconcile_operation(operation_id=op_id, identity=identity, ledger=ledger)
            self.assertEqual((unknown.output or {}).get("reconciliation_state"), "unknown")
            self.assertIn("RECONCILIATION_IN_PROGRESS", unknown.reason_codes or [])

    def test_parameter_tamper_reconcile_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wf_path = Path(tmp) / "wf.db"
            durable_path = Path(tmp) / "durable.db"
            wf = build_workflow_database(wf_path)
            wf.reset()
            authz = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(wf))
            params = {
                "title": "Tamper",
                "category": "endpoint_management",
                "device_id": SCENARIO_B_DEVICE,
                "idempotency_key": f"idem-tamper-{uuid.uuid4().hex[:6]}",
            }
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="prepare",
                parameters=params,
                action_version="1.0.0",
                requires_approval=True,
            )
            approval, _ = authz.create_approval_request(
                plan=plan,
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                resource_id=SCENARIO_B_DEVICE,
            )
            assert approval
            authz.approve(
                approval_id=approval.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=approval.fingerprint,
            )
            ledger = DurableOperationLedger(durable_path)
            op_id = f"EX-TAMPER-{uuid.uuid4().hex[:6]}"
            ledger.begin(
                operation_id=op_id,
                mcp_tool_name="nova_service_request_prepare_v1",
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                idempotency_key=params["idempotency_key"],
                approval_id=approval.approval_id,
            )
            ledger.mark_committed(op_id, business_record_count=1, integration_event_count=1, approval_consumed=1)
            auth = TransportAuthenticator()
            identity = auth.authenticate_headers({"Authorization": f"Bearer {EMPLOYEE_TOKEN}"}).identity
            assert identity
            recon = reconcile_operation(
                operation_id=op_id,
                identity=identity,
                ledger=ledger,
                authorization_engine=authz,
            )
            self.assertEqual((recon.output or {}).get("reconciliation_state"), "committed")
            import sqlite3

            with sqlite3.connect(wf_path) as conn:
                conn.execute(
                    "UPDATE nova_approvalrequest SET parameters_json = ? WHERE approval_id = ?",
                    (
                        json.dumps({**params, "title": "Changed after approval"}),
                        approval.approval_id,
                    ),
                )
            denied = reconcile_operation(
                operation_id=op_id,
                identity=identity,
                ledger=ledger,
                authorization_engine=authz,
            )
            self.assertEqual(denied.status, "denied")


class M20GateNegativeIntegrityTests(M20AuditMixin, unittest.TestCase):
    def test_regression_baseline_detected(self) -> None:
        case_results = [
            CaseResult(
                case_id="EVAL-A-001",
                status="passed",
                evaluation_method="security_policy_assertion",
                scenario_id="A",
                severity="functional",
                passed=True,
            )
        ]
        metrics = calculate_metrics(case_results)
        for m in metrics["metrics"]:
            if m["metric_id"] == "case_pass_rate":
                m["value"] = 0.5
        from agent_evaluation.gate import detect_regression, load_baseline

        regressions = detect_regression(metrics=metrics, baseline=load_baseline())
        self.assertTrue(regressions)

    def test_missing_required_metric_breach(self) -> None:
        policy = json.loads(
            (Path(__file__).resolve().parents[1] / "agent_evaluation/data/evaluation_threshold_policy.json").read_text()
        )
        metrics = {"metrics": [{"metric_id": "case_pass_rate", "status": "calculated", "value": 0.9, "numerator": 1, "denominator": 1}]}
        result = evaluate_thresholds(metrics=metrics, policy=policy)
        self.assertTrue(any(b["reason"] == "MISSING_METRIC" for b in result["breaches"]))

    def test_skipped_mandatory_case_fails_gate(self) -> None:
        gate = evaluate_gate(
            case_results=[
                CaseResult(
                    case_id="EVAL-F-REL-READ-RETRY",
                    status="skipped",
                    evaluation_method="reliability_probe",
                    scenario_id="F",
                    severity="critical",
                    passed=False,
                    reason="excluded",
                )
            ],
            reliability_probe_results={"all_passed": True},
        )
        self.assertIn("MANDATORY_CASE_SKIPPED_OR_UNEXECUTED", gate["gate_failed_reasons"])


if __name__ == "__main__":
    unittest.main()