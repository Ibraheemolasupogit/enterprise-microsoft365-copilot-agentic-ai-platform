"""M13 transaction-integrity regression — concurrency, rollback, idempotency."""

from __future__ import annotations

import concurrent.futures
import json
import tempfile
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


def _service_plan(idempotency_key: str) -> ToolInvocationPlan:
    return ToolInvocationPlan(
        tool_id="service_request_prepare",
        transaction_kind="execute",
        parameters={
            "title": "Integrity test",
            "category": "endpoint_management",
            "device_id": "DEV-SYN-00007",
            "idempotency_key": idempotency_key,
        },
        action_version="1.0.0",
        requires_approval=True,
    )


def _prepare_approved_execution(path: Path) -> tuple[WorkflowDatabase, str, ToolInvocationPlan, str]:
    db = WorkflowDatabase(path)
    authz = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(db))
    plan = _service_plan("integrity-base")
    approval, _ = authz.create_approval_request(
        plan=plan,
        requester_employee_id="STAFF-SYN-00007",
        approver_employee_id="STAFF-SYN-00005",
        resource_id="DEV-SYN-00007",
    )
    assert approval
    authz.approve(
        approval_id=approval.approval_id,
        approver_employee_id="STAFF-SYN-00005",
        expected_fingerprint=approval.fingerprint,
    )
    return db, approval.approval_id, plan, "CORR-INTEGRITY-001"


def _workflow_create_audit_count(db: WorkflowDatabase) -> int:
    with db._connect() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS c FROM nova_auditrecord
            WHERE entity_logical_name = 'nova_servicerequest' AND operation = 'create'
            """
        ).fetchone()
    return int(row["c"])


def _execute_kernel(
    path: Path,
    *,
    approval_id: str,
    plan: ToolInvocationPlan,
    correlation_id: str,
    inject_failure: bool = False,
) -> tuple[str, str, list[str]]:
    db = WorkflowDatabase(path)
    return db.execute_service_request_workflow(
        approval_id=approval_id,
        title=plan.parameters.get("title", "Integrity test"),
        category=plan.parameters.get("category", "endpoint_management"),
        device_id=plan.parameters.get("device_id"),
        requester_employee_id="STAFF-SYN-00007",
        business_unit_id="BU-SYN-CLINICAL",
        owner_employee_id="STAFF-SYN-00007",
        tool_id=plan.tool_id,
        action_version=plan.action_version,
        parameters=plan.parameters,
        idempotency_key=plan.parameters.get("idempotency_key"),
        correlation_id=correlation_id,
        m14_payload={"synthetic": True},
        _test_inject_failure_after_consume=inject_failure,
    )


def _procurement_plan(key: str) -> ToolInvocationPlan:
    return ToolInvocationPlan(
        tool_id="procurement_request_prepare",
        transaction_kind="execute",
        parameters={
            "item_id": "INV-SYN-LAPTOP-14",
            "quantity": 1,
            "cost_centre_id": "CC-SYN-4401",
            "requisition_id": "REQ-INT-001",
            "idempotency_key": key,
        },
        action_version="1.0.0",
        requires_approval=True,
    )


def _prepare_procurement(path: Path, key: str = "proc-integrity") -> tuple[str, ToolInvocationPlan, str]:
    db = WorkflowDatabase(path)
    authz = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(db))
    plan = _procurement_plan(key)
    approval, _ = authz.create_approval_request(
        plan=plan,
        requester_employee_id="STAFF-SYN-00005",
        approver_employee_id="STAFF-SYN-00002",
        resource_id="INV-SYN-LAPTOP-14",
    )
    assert approval
    authz.approve(
        approval_id=approval.approval_id,
        approver_employee_id="STAFF-SYN-00002",
        expected_fingerprint=approval.fingerprint,
    )
    return approval.approval_id, plan, "CORR-PROC-001"


def _execute_procurement_kernel(
    path: Path,
    *,
    approval_id: str,
    plan: ToolInvocationPlan,
    correlation_id: str,
    inject_failure: bool = False,
) -> tuple[str, str, list[str]]:
    db = WorkflowDatabase(path)
    return db.execute_procurement_workflow(
        approval_id=approval_id,
        item_id=plan.parameters["item_id"],
        quantity=int(plan.parameters["quantity"]),
        cost_centre_id=plan.parameters["cost_centre_id"],
        amount_gbp_est=1200.0,
        requester_employee_id="STAFF-SYN-00005",
        business_unit_id="BU-SYN-OPERATIONS",
        owner_employee_id="STAFF-SYN-00005",
        tool_id=plan.tool_id,
        action_version=plan.action_version,
        parameters=plan.parameters,
        requisition_id=plan.parameters["requisition_id"],
        idempotency_key=plan.parameters.get("idempotency_key"),
        correlation_id=correlation_id,
        _test_inject_failure_after_consume=inject_failure,
    )


class M13BaselineRegressionTests(unittest.TestCase):
    def test_m2_gate_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])

    def test_m4_checksum_unchanged(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)


class M13TransactionIntegrityTests(unittest.TestCase):
    def test_concurrent_dual_connection_single_business_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            _, approval_id, plan, correlation_id = _prepare_approved_execution(path)

            def run_once() -> tuple[str, str, list[str]]:
                return _execute_kernel(path, approval_id=approval_id, plan=plan, correlation_id=correlation_id)

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _: run_once(), range(2)))

            db = WorkflowDatabase(path)
            distinct_entities = {o[0] for o in outcomes if o[0]}
            self.assertEqual(len(distinct_entities), 1)
            self.assertTrue(any(o[0] for o in outcomes))
            self.assertEqual(db.count_rows("nova_servicerequest"), 1)
            self.assertEqual(db.count_rows("nova_integrationevent"), 1)
            self.assertEqual(db.count_rows("nova_workflowexecution"), 1)
            self.assertEqual(len(db.integration_events_for_correlation(correlation_id)), 1)

    def test_injected_failure_rolls_back_whole_transaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            _, approval_id, plan, correlation_id = _prepare_approved_execution(path)
            with self.assertRaises(RuntimeError):
                _execute_kernel(
                    path,
                    approval_id=approval_id,
                    plan=plan,
                    correlation_id=correlation_id,
                    inject_failure=True,
                )
            db = WorkflowDatabase(path)
            rec = db.get_approval(approval_id)
            self.assertEqual(rec.status if rec else None, "approved")
            self.assertEqual(db.count_rows("nova_actionrequest"), 0)
            self.assertEqual(db.count_rows("nova_servicerequest"), 0)
            self.assertEqual(db.count_rows("nova_integrationevent"), 0)
            self.assertEqual(db.count_rows("nova_workflowexecution"), 0)
            self.assertEqual(_workflow_create_audit_count(db), 0)

    def test_retry_after_rollback_and_process_restart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            _, approval_id, plan, correlation_id = _prepare_approved_execution(path)
            with self.assertRaises(RuntimeError):
                _execute_kernel(
                    path,
                    approval_id=approval_id,
                    plan=plan,
                    correlation_id=correlation_id,
                    inject_failure=True,
                )
            entity_id, execution_id, reasons = _execute_kernel(
                path,
                approval_id=approval_id,
                plan=plan,
                correlation_id=correlation_id,
            )
            self.assertTrue(entity_id)
            self.assertTrue(execution_id)
            self.assertEqual(reasons, [])

            db = WorkflowDatabase(path)
            rec = db.get_approval(approval_id)
            self.assertEqual(rec.status if rec else None, "consumed")

            db_after_restart = WorkflowDatabase(path)
            self.assertEqual(db_after_restart.count_rows("nova_servicerequest"), 1)
            self.assertEqual(db_after_restart.count_rows("nova_integrationevent"), 1)

    def test_duplicate_after_commit_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            svc = WorkflowExecutionService(WorkflowDatabase(path))
            plan = _service_plan("idempotent-commit-key")
            first = svc.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-idem",
                auto_approve=True,
            )
            self.assertEqual(first.status, "success")
            second = svc.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-idem",
                auto_approve=True,
            )
            self.assertTrue(second.idempotent_replay)
            self.assertEqual(first.service_request_id, second.service_request_id)
            db = WorkflowDatabase(path)
            self.assertEqual(db.count_rows("nova_servicerequest"), 1)
            self.assertEqual(db.count_rows("nova_integrationevent"), 1)
            self.assertEqual(db.count_rows("nova_workflowexecution"), 1)

    def test_non_approved_states_cannot_execute(self) -> None:
        for status in ("rejected", "cancelled", "expired"):
            with self.subTest(status=status):
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "wf.db"
                    _, approval_id, plan, correlation_id = _prepare_approved_execution(path)
                    db = WorkflowDatabase(path)
                    db.update_approval_status(approval_id, status=status)
                    entity_id, _, reasons = _execute_kernel(
                        path,
                        approval_id=approval_id,
                        plan=plan,
                        correlation_id=correlation_id,
                    )
                    self.assertEqual(entity_id, "")
                    self.assertIn("APPROVAL_NOT_APPROVED", reasons)
                    self.assertEqual(db.count_rows("nova_servicerequest"), 0)

    def test_sqlite_cross_user_and_parameter_tamper_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            authz = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(WorkflowDatabase(path)))
            base = _service_plan("tamper-key")
            approval, _ = authz.create_approval_request(
                plan=base,
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                resource_id="DEV-SYN-00007",
            )
            assert approval
            authz.approve(
                approval_id=approval.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=approval.fingerprint,
            )
            tampered = ToolInvocationPlan(
                tool_id=base.tool_id,
                transaction_kind="execute",
                parameters={**base.parameters, "title": "Tampered title"},
                action_version=base.action_version,
                requires_approval=True,
            )
            ok, reasons = authz.validate_execution(
                approval_id=approval.approval_id,
                executor_employee_id="STAFF-SYN-00007",
                plan=tampered,
            )
            self.assertFalse(ok)
            self.assertIn("PARAMETERS_CHANGED_AFTER_APPROVAL", reasons)

            ok2, reasons2 = authz.validate_execution(
                approval_id=approval.approval_id,
                executor_employee_id="STAFF-SYN-00001",
                plan=base,
            )
            self.assertFalse(ok2)
            self.assertIn("CROSS_USER_EXECUTION_FORBIDDEN", reasons2)

    def test_atomic_bundle_all_or_nothing_on_failure(self) -> None:
        """Consumption, service request, workflow, integration event and audit share one transaction."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            _, approval_id, plan, correlation_id = _prepare_approved_execution(path)
            with self.assertRaises(RuntimeError):
                _execute_kernel(
                    path,
                    approval_id=approval_id,
                    plan=plan,
                    correlation_id=correlation_id,
                    inject_failure=True,
                )
            db = WorkflowDatabase(path)
            self.assertEqual(db.get_approval(approval_id).status, "approved")
            self.assertEqual(db.count_rows("nova_actionrequest"), 0)
            self.assertEqual(db.count_rows("nova_servicerequest"), 0)
            self.assertEqual(db.count_rows("nova_workflowexecution"), 0)
            self.assertEqual(db.count_rows("nova_integrationevent"), 0)
            self.assertEqual(_workflow_create_audit_count(db), 0)

    def test_idempotent_replay_denies_actor_and_parameter_tamper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            svc = WorkflowExecutionService(WorkflowDatabase(path))
            plan = _service_plan("replay-auth-key")
            first = svc.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-replay",
                auto_approve=True,
            )
            self.assertEqual(first.status, "success")
            wrong_user = svc.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00001",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-replay",
                auto_approve=True,
            )
            self.assertEqual(wrong_user.status, "denied")
            self.assertIn("IDEMPOTENT_REPLAY_ACTOR_DENIED", wrong_user.reason_codes)
            tampered = ToolInvocationPlan(
                tool_id=plan.tool_id,
                transaction_kind="execute",
                parameters={**plan.parameters, "title": "Changed"},
                action_version=plan.action_version,
                requires_approval=True,
            )
            tampered_replay = svc.submit_service_request(
                plan=tampered,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-replay",
                auto_approve=True,
            )
            self.assertEqual(tampered_replay.status, "denied")
            self.assertIn("IDEMPOTENT_REPLAY_PARAMETER_MISMATCH", tampered_replay.reason_codes)

    def test_procurement_concurrent_single_financial_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            approval_id, plan, correlation_id = _prepare_procurement(path)

            def run_once() -> tuple[str, str, list[str]]:
                return _execute_procurement_kernel(path, approval_id=approval_id, plan=plan, correlation_id=correlation_id)

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _: run_once(), range(2)))

            db = WorkflowDatabase(path)
            self.assertEqual(db.count_rows("nova_purchaserequisition"), 1)
            self.assertEqual(db.count_rows("nova_integrationevent"), 1)
            self.assertEqual(db.count_rows("nova_actionrequest"), 1)
            distinct = {o[0] for o in outcomes if o[0]}
            self.assertEqual(len(distinct), 1)

    def test_procurement_rollback_retry_and_idempotent_replay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            approval_id, plan, correlation_id = _prepare_procurement(path, key="proc-roll")
            with self.assertRaises(RuntimeError):
                _execute_procurement_kernel(
                    path,
                    approval_id=approval_id,
                    plan=plan,
                    correlation_id=correlation_id,
                    inject_failure=True,
                )
            db = WorkflowDatabase(path)
            self.assertEqual(db.count_rows("nova_actionrequest"), 0)
            self.assertEqual(db.count_rows("nova_purchaserequisition"), 0)
            entity_id, _, _ = _execute_procurement_kernel(path, approval_id=approval_id, plan=plan, correlation_id=correlation_id)
            self.assertTrue(entity_id)
            svc = WorkflowExecutionService(WorkflowDatabase(path))
            replay = svc.submit_procurement(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00005",
                approver_employee_id="STAFF-SYN-00002",
                approval_status="approved",
                business_unit_id="BU-SYN-OPERATIONS",
                amount_gbp_est=1200.0,
                session_id="proc-sess",
            )
            self.assertTrue(replay.idempotent_replay)
            self.assertEqual(db.count_rows("nova_purchaserequisition"), 1)
            self.assertEqual(db.count_rows("nova_integrationevent"), 1)


if __name__ == "__main__":
    unittest.main()