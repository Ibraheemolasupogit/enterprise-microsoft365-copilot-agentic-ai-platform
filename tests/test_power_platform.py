"""M13 Power Platform workflows — persistence, authorisation, approval integrity."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from copilot.operations_concierge.state import RUNTIME_STATE
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from power_platform.authorization import DataverseAuthorizationEngine
from power_platform.scenario_b import PowerPlatformScenarioB
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService


class M13PersistenceTests(unittest.TestCase):
    def test_restart_survives_sqlite_store(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wf.db"
            db1 = WorkflowDatabase(path)
            svc1 = WorkflowExecutionService(db1)
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters={
                    "title": "Restart test",
                    "category": "general",
                    "device_id": "DEV-SYN-00007",
                    "idempotency_key": "restart-key",
                },
                action_version="1.0.0",
                requires_approval=True,
            )
            first = svc1.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-restart",
                auto_approve=True,
            )
            self.assertEqual(first.status, "success")
            db2 = WorkflowDatabase(path)
            svc2 = WorkflowExecutionService(db2)
            replay = svc2.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-restart",
                auto_approve=True,
            )
            self.assertTrue(replay.idempotent_replay)


class M13AuthorizationTests(unittest.TestCase):
    def test_unauthorized_row_read_denied(self) -> None:
        auth = DataverseAuthorizationEngine()
        decision = auth.authorize(
            role_logical_name="nova_employee",
            table_logical_name="nova_servicerequest",
            operation="read",
            actor_employee_id="STAFF-SYN-00007",
            owner_employee_id="STAFF-SYN-00005",
            business_unit_id="BU-SYN-CLINICAL",
            actor_business_unit_id="BU-SYN-CLINICAL",
        )
        self.assertFalse(decision.permitted)


class M13ApprovalTests(unittest.TestCase):
    def test_expired_approval_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = WorkflowDatabase(Path(tmp) / "wf.db")
            authz = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(db))
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters={"title": "X", "category": "general"},
                action_version="1.0.0",
                requires_approval=True,
            )
            approval, _ = authz.create_approval_request(
                plan=plan,
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                resource_id=None,
                ttl_minutes=-60,
            )
            assert approval
            status, reasons = authz.approve(
                approval_id=approval.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=approval.fingerprint,
            )
            self.assertEqual(status, "denied")
            self.assertIn("APPROVAL_EXPIRED", reasons)

    def test_single_use_consumption_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = WorkflowDatabase(Path(tmp) / "wf.db")
            svc = WorkflowExecutionService(db)
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters={
                    "title": "Consume once",
                    "category": "general",
                    "idempotency_key": "consume-once",
                },
                action_version="1.0.0",
                requires_approval=True,
            )
            first = svc.submit_service_request(
                plan=plan,
                role_id="ROLE-EMPLOYEE",
                requester_employee_id="STAFF-SYN-00007",
                approver_employee_id="STAFF-SYN-00005",
                approval_id=None,
                business_unit_id="BU-SYN-CLINICAL",
                session_id="sess-1",
                auto_approve=True,
            )
            approval_id = first.approval_id
            self.assertIsNotNone(approval_id)
            rec = db.get_approval(approval_id)
            self.assertEqual(rec.status if rec else None, "consumed")


class M13ScenarioBTests(unittest.TestCase):
    def test_integrated_scenario_b_passes(self) -> None:
        RUNTIME_STATE.reset()
        with tempfile.TemporaryDirectory() as tmp:
            db = WorkflowDatabase(Path(tmp) / "wf.db")
            result = PowerPlatformScenarioB(database=db).run()
            self.assertTrue(result["passed"])
            self.assertFalse(result["dynamics_case_persisted"])


class M13IntegrityTests(unittest.TestCase):
    def test_invalid_foreign_relationship_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = WorkflowDatabase(Path(tmp) / "wf.db")
            with self.assertRaises(Exception):
                with db.transaction() as conn:
                    conn.execute(
                        """
                        INSERT INTO nova_servicerequest(
                            service_request_id, action_request_id, approval_id,
                            title, category, device_id, requester_employee_id,
                            business_unit_id, owner_employee_id, status, correlation_id,
                            created_at_utc
                        ) VALUES ('SR-BAD', 'ACT-NOTFOUND', 'APR-NOTFOUND',
                            't', 'c', NULL, 'STAFF-SYN-00007', 'BU', 'STAFF-SYN-00007',
                            'draft', 'CORR', '2026-01-01T00:00:00+00:00')
                        """
                    )


if __name__ == "__main__":
    unittest.main()