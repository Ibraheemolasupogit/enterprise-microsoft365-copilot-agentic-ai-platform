"""M14 completion audit — financial integrity, M13 recovery, Scenario B closure."""

from __future__ import annotations

import concurrent.futures
import json
import tempfile
import unittest
import uuid
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from copilot.operations_concierge.contracts import ToolInvocationPlan
from dynamics365.case_resolution import CaseResolutionFinalizer
from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.field_service import FieldServiceWorkOrderService
from dynamics365.finance import FinanceService
from dynamics365.integration.m13_inbox import M13IntegrationInbox
from dynamics365.integration.m13_procurement_evidence import M13ProcurementEvidenceValidator
from dynamics365.orchestrator import PATH_B_PART, DynamicsOperationsOrchestrator
from dynamics365.paths import DATA_DIR
from dynamics365.procurement import ProcurementService
from dynamics365.routing import FieldServiceRoutingEngine
from dynamics365.store.database import DynamicsDatabase
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


def _seeded_d365(path: Path) -> DynamicsDatabase:
    db = DynamicsDatabase(path)
    catalog = json.loads((DATA_DIR / "inventory_catalog.json").read_text(encoding="utf-8"))
    budgets = json.loads((DATA_DIR / "finance_budgets.json").read_text(encoding="utf-8"))
    db.seed_inventory_from_catalog(catalog["items"])
    db.seed_finance_budgets(budgets["budget_lines"])
    return db


def _approved_m13_requisition(m13_path: Path, *, key: str) -> str:
    m13 = WorkflowDatabase(m13_path)
    wf = WorkflowExecutionService(m13)
    req_id = f"REQ-AUD-{uuid.uuid4().hex[:8].upper()}"
    plan = ToolInvocationPlan(
        tool_id="procurement_request_prepare",
        transaction_kind="execute",
        parameters={
            "item_id": PATH_B_PART,
            "quantity": 1,
            "cost_centre_id": "CC-SYN-4401",
            "requisition_id": req_id,
            "idempotency_key": key,
        },
        action_version="1.0.0",
        requires_approval=True,
    )
    out = wf.submit_procurement(
        plan=plan,
        role_id="ROLE-EMPLOYEE",
        requester_employee_id="STAFF-SYN-00005",
        approver_employee_id="STAFF-SYN-00002",
        approval_status="approved",
        business_unit_id="BU-SYN-OPERATIONS",
        amount_gbp_est=900.0,
        session_id=f"AUD-{key}",
    )
    assert out.requisition_id
    return out.requisition_id


def _case(db: DynamicsDatabase, correlation: str) -> str:
    svc = CustomerServiceCaseService(db)
    result = svc.create_case_from_m13(
        source_event_id=f"EVT-{uuid.uuid4().hex[:10]}",
        title="Audit case",
        category="endpoint_management",
        device_id="DEV-SYN-00007",
        requester_employee_id="STAFF-SYN-00007",
        owner_employee_id="STAFF-SYN-00007",
        business_unit_id="BU-SYN-CLINICAL",
        correlation_id=correlation,
        actor_role="d365_integration",
        actor_employee_id="STAFF-SYN-00005",
        actor_business_unit_id="BU-SYN-IT",
    )
    assert result.case_id
    return result.case_id


class M14CompletionAuditTests(unittest.TestCase):
    def test_m2_and_m4_baselines(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)

    def test_po_requires_consumed_m13_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            m13_path = Path(tmp) / "m13.db"
            d365 = _seeded_d365(d365_path)
            requisition_id = _approved_m13_requisition(m13_path, key="evidence-ok")
            case_id = _case(d365, "CORR-EV-1")
            proc = ProcurementService(d365, m13_db_path=m13_path)
            ok = proc.create_po_for_case(
                case_id=case_id,
                item_id=PATH_B_PART,
                quantity=1,
                cost_centre_id="CC-SYN-4401",
                correlation_id="CORR-EV-1",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
                source_requisition_id=requisition_id,
            )
            self.assertEqual(ok.status, "success")
            validator = M13ProcurementEvidenceValidator(m13_path)
            bad = validator.validate_for_po(
                requisition_id="REQ-MISSING",
                item_id=PATH_B_PART,
                quantity=1,
                cost_centre_id="CC-SYN-4401",
            )
            self.assertFalse(bad.valid)

    def test_concurrent_po_single_budget_effect(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            m13_path = Path(tmp) / "m13.db"
            d365 = _seeded_d365(d365_path)
            requisition_id = _approved_m13_requisition(m13_path, key="conc-po")
            case_id = _case(d365, "CORR-CONC-PO")

            def run_po() -> str:
                conn_db = DynamicsDatabase(d365_path)
                proc = ProcurementService(conn_db, m13_db_path=m13_path)
                result = proc.create_po_for_case(
                    case_id=case_id,
                    item_id=PATH_B_PART,
                    quantity=1,
                    cost_centre_id="CC-SYN-4401",
                    correlation_id="CORR-CONC-PO",
                    actor_role="d365_procurement_officer",
                    actor_employee_id="STAFF-SYN-00005",
                    source_requisition_id=requisition_id,
                )
                fin = FinanceService(conn_db)
                if result.status != "success":
                    return result.status
                commit = fin.commit_budget(
                    cost_centre_id="CC-SYN-4401",
                    amount_minor_gbp=result.amount_minor_gbp,
                    actor_role="d365_finance_approver",
                    actor_employee_id="STAFF-SYN-00002",
                    po_submitter_employee_id="STAFF-SYN-00005",
                    po_id=result.po_id,
                )
                return commit.status

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                statuses = list(pool.map(lambda _: run_po(), range(2)))

            self.assertEqual(sum(1 for s in statuses if s == "success"), 2)
            with d365._connect() as conn:
                po_count = conn.execute(
                    "SELECT COUNT(*) AS c FROM d365_procurement_order WHERE case_id = ?",
                    (case_id,),
                ).fetchone()["c"]
                commit_count = conn.execute("SELECT COUNT(*) AS c FROM d365_finance_po_commit").fetchone()["c"]
                budget = conn.execute(
                    "SELECT committed_minor_gbp FROM d365_finance_budget_line WHERE cost_centre_id = ?",
                    ("CC-SYN-4401",),
                ).fetchone()
            self.assertEqual(int(po_count), 1)
            self.assertEqual(int(commit_count), 1)
            self.assertIsNotNone(budget)

    def test_finance_commit_rollback_and_retry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_d365(path)
            case_id = _case(db, "CORR-FIN-RT")
            proc = ProcurementService(db)
            po = proc.create_po_for_case(
                case_id=case_id,
                item_id=PATH_B_PART,
                quantity=1,
                cost_centre_id="CC-SYN-4401",
                correlation_id="CORR-FIN-RT",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
                require_m13_evidence=False,
            )
            fin = FinanceService(db)
            with self.assertRaises(RuntimeError):
                fin.commit_budget(
                    cost_centre_id="CC-SYN-4401",
                    amount_minor_gbp=po.amount_minor_gbp,
                    actor_role="d365_finance_approver",
                    actor_employee_id="STAFF-SYN-00002",
                    po_id=po.po_id,
                    _test_inject_failure_after_claim=True,
                )
            self.assertEqual(db.count_rows("d365_finance_po_commit"), 0)
            retry = fin.commit_budget(
                cost_centre_id="CC-SYN-4401",
                amount_minor_gbp=po.amount_minor_gbp,
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
                po_id=po.po_id,
            )
            self.assertEqual(retry.status, "success")
            dup = fin.commit_budget(
                cost_centre_id="CC-SYN-4401",
                amount_minor_gbp=po.amount_minor_gbp,
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
                po_id=po.po_id,
            )
            self.assertIn("IDEMPOTENT_REPLAY", dup.reason_codes)

    def test_duplicate_goods_receipt_does_not_inflate_stock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_d365(path)
            case_id = _case(db, "CORR-GRN")
            proc = ProcurementService(db)
            po = proc.create_po_for_case(
                case_id=case_id,
                item_id=PATH_B_PART,
                quantity=1,
                cost_centre_id="CC-SYN-4401",
                correlation_id="CORR-GRN",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
                require_m13_evidence=False,
            )
            fin = FinanceService(db)
            fin.commit_budget(
                cost_centre_id="CC-SYN-4401",
                amount_minor_gbp=po.amount_minor_gbp,
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
                po_id=po.po_id,
            )
            fin.match_invoice_to_po(
                po_id=po.po_id,
                amount_minor_gbp=po.amount_minor_gbp,
                correlation_id="CORR-GRN",
                actor_role="d365_finance_approver",
                actor_employee_id="STAFF-SYN-00002",
            )
            before = db.get_inventory_item(PATH_B_PART)
            assert before
            on_hand_before = int(before["quantity_on_hand"])
            first = proc.receive_goods_for_po(
                po_id=po.po_id,
                correlation_id="CORR-GRN",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
            )
            second = proc.receive_goods_for_po(
                po_id=po.po_id,
                correlation_id="CORR-GRN",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
            )
            after = db.get_inventory_item(PATH_B_PART)
            assert after
            self.assertEqual(first.status, "success")
            self.assertEqual(second.status, "success")
            self.assertIn("IDEMPOTENT_REPLAY", second.reason_codes)
            self.assertEqual(int(after["quantity_on_hand"]), on_hand_before + 1)

    def test_m13_ack_recovery_without_duplicate_case(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            m13_path = Path(tmp) / "m13.db"
            d365 = DynamicsDatabase(d365_path)
            m13 = WorkflowDatabase(m13_path)
            authz = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(m13))
            plan = ToolInvocationPlan(
                tool_id="service_request_prepare",
                transaction_kind="execute",
                parameters={
                    "title": "Ack recovery",
                    "category": "endpoint_management",
                    "device_id": "DEV-SYN-00007",
                    "idempotency_key": "ack-recovery",
                },
                action_version="1.0.0",
                requires_approval=True,
            )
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
            correlation = "CORR-ACK-RECOVERY"
            _, execution_id, _ = m13.execute_service_request_workflow(
                approval_id=approval.approval_id,
                title="Ack recovery",
                category="endpoint_management",
                device_id="DEV-SYN-00007",
                requester_employee_id="STAFF-SYN-00007",
                business_unit_id="BU-SYN-CLINICAL",
                owner_employee_id="STAFF-SYN-00007",
                tool_id=plan.tool_id,
                action_version=plan.action_version,
                parameters=plan.parameters,
                idempotency_key="ack-recovery",
                correlation_id=correlation,
                m14_payload={"synthetic": True},
            )
            self.assertTrue(execution_id)
            events = m13.list_integration_events_pending_dynamics()
            self.assertEqual(len(events), 1)
            inbox = M13IntegrationInbox(d365, m13_db_path=m13_path)
            first = inbox.consume_event(events[0], _test_defer_m13_ack=True)
            self.assertEqual(first.status, "success")
            self.assertEqual(d365.count_rows("d365_case"), 1)
            with m13._connect() as conn:
                pending = conn.execute(
                    "SELECT dynamics_persisted FROM nova_integrationevent WHERE event_id = ?",
                    (events[0]["event_id"],),
                ).fetchone()
            self.assertEqual(int(pending["dynamics_persisted"]), 0)

            retry = inbox.consume_event(events[0])
            self.assertTrue(retry.idempotent_replay or retry.status == "success")
            self.assertEqual(d365.count_rows("d365_case"), 1)
            case_row = d365.get_case_by_source_event(events[0]["event_id"])
            self.assertIsNotNone(case_row)
            self.assertEqual(case_row["correlation_id"], correlation)
            with m13._connect() as conn:
                marked = conn.execute(
                    "SELECT dynamics_persisted FROM nova_integrationevent WHERE event_id = ?",
                    (events[0]["event_id"],),
                ).fetchone()
            self.assertEqual(int(marked["dynamics_persisted"]), 1)

    def test_case_closure_blocked_without_repair(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_d365(path)
            case_id = _case(db, "CORR-CLOSE-GUARD")
            finalizer = CaseResolutionFinalizer(db)
            blocked = finalizer.close_case(
                case_id=case_id,
                work_order_id="WO-MISSING",
                correlation_id="CORR-CLOSE-GUARD",
                actor_role="d365_helpdesk_agent",
                actor_employee_id="STAFF-SYN-00005",
                compliance_state="compliant",
            )
            self.assertEqual(blocked.status, "failed")
            self.assertIn("CASE_NOT_READY_FOR_CLOSURE", blocked.reason_codes)

    def test_delayed_repair_completion_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            m13_path = Path(tmp) / "m13.db"
            d365 = _seeded_d365(d365_path)
            requisition_id = _approved_m13_requisition(m13_path, key="delayed")
            case_id = _case(d365, "CORR-DELAY")
            orch = DynamicsOperationsOrchestrator(d365, m13_db_path=m13_path)
            result = orch.resolve_case_with_part(
                case_id=case_id,
                part_item_id=PATH_B_PART,
                correlation_id="CORR-DELAY",
                path_key="path_b_procurement",
                source_requisition_id=requisition_id,
                device_id="DEV-SYN-00007",
                use_delayed_repair_completion=True,
            )
            self.assertEqual(result.status, "success")
            wo = d365.get_workorder(result.work_order_id or "")
            self.assertIsNotNone(wo)
            assert wo
            self.assertEqual(wo["status"], "delayed_completed")

    def test_unavailable_engineer_path(self) -> None:
        routing = FieldServiceRoutingEngine()
        decision = routing.route(
            queue_id="QUEUE-SYN-NO-ENGINEERS",
            business_unit_id="BU-SYN-CLINICAL",
            part_category="motherboard",
        )
        self.assertFalse(decision.engineer_employee_id)
        self.assertIn("NO_ENGINEER_AVAILABLE", decision.reason_codes)

    def test_procurement_rejection_without_m13_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d365.db"
            db = _seeded_d365(path)
            case_id = _case(db, "CORR-REJECT")
            proc = ProcurementService(db, m13_db_path=Path(tmp) / "empty-m13.db")
            WorkflowDatabase(Path(tmp) / "empty-m13.db")
            rejected = proc.create_po_for_case(
                case_id=case_id,
                item_id=PATH_B_PART,
                quantity=1,
                cost_centre_id="CC-SYN-4401",
                correlation_id="CORR-REJECT",
                actor_role="d365_procurement_officer",
                actor_employee_id="STAFF-SYN-00005",
                source_requisition_id="REQ-NOT-THERE",
            )
            self.assertEqual(rejected.status, "failed")

    def test_scenario_b_path_finalize_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            m13 = Path(tmp) / "m13.db"
            d365 = Path(tmp) / "d365.db"
            from dynamics365.scenario_b import DynamicsScenarioB

            report = DynamicsScenarioB(
                dynamics_db=DynamicsDatabase(d365),
                m13_db_path=m13,
            ).run(run_upstream=True, m13_db=WorkflowDatabase(m13))
            self.assertTrue(report.get("passed"), report)
            path_a = report["path_a_stock_available"]
            path_b = report["path_b_procurement"]
            self.assertEqual(path_a["case_status"], "closed")
            self.assertEqual(path_b["case_status"], "closed")
            self.assertTrue(path_a["feedback_id"])
            self.assertTrue(path_b["m15_event_id"])


if __name__ == "__main__":
    unittest.main()