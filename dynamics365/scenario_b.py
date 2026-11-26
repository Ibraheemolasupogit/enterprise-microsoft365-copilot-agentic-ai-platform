"""Scenario B — M7 → M12 → M13 → M14 clinical laptop failure with paths A and B."""

from __future__ import annotations

import json
import tempfile
import uuid
from pathlib import Path
from typing import Any

from assessment.engine.report import build_report
from copilot.authorization import CopilotRolloutAuthorization
from copilot.operations_concierge.contracts import ToolInvocationPlan
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.scenarios.scenario_b import ClinicalLaptopFailureScenario, SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from intune.simulation.state import DeviceSimulationState
from power_platform.paths import WORKFLOW_DB as M13_DB_DEFAULT
from power_platform.scenario_b import PowerPlatformScenarioB
from power_platform.store.database import WorkflowDatabase
from power_platform.workflows.executor import WorkflowExecutionService

from dynamics365.integration.m13_inbox import M13IntegrationInbox
from dynamics365.orchestrator import DynamicsOperationsOrchestrator, PATH_A_PART, PATH_B_PART
from dynamics365.paths import DATA_DIR, DYNAMICS_DB
from dynamics365.store.database import DynamicsDatabase


class DynamicsScenarioB:
    SCENARIO_KEY = "SCEN-B-laptop-lifecycle-d365"

    def __init__(
        self,
        dynamics_db: DynamicsDatabase | None = None,
        m13_db_path: Path | None = None,
    ) -> None:
        self._dynamics_db = dynamics_db
        self._m13_db_path = m13_db_path

    def _bootstrap_store(self) -> DynamicsDatabase:
        if self._dynamics_db:
            db = self._dynamics_db
        else:
            db = DynamicsDatabase(DYNAMICS_DB)
            db.reset()
        catalog = json.loads((DATA_DIR / "inventory_catalog.json").read_text(encoding="utf-8"))
        budgets = json.loads((DATA_DIR / "finance_budgets.json").read_text(encoding="utf-8"))
        db.seed_inventory_from_catalog(catalog["items"])
        db.seed_finance_budgets(budgets["budget_lines"])
        return db

    def run(
        self,
        *,
        run_upstream: bool = True,
        m13_db: WorkflowDatabase | None = None,
    ) -> dict[str, Any]:
        m7_sim = Path(tempfile.mkdtemp()) / "m14_device_state.json"
        m7_workflow = DeviceLifecycleWorkflow(simulation=DeviceSimulationState(m7_sim))
        m7 = ClinicalLaptopFailureScenario(workflow=m7_workflow).run(
            auto_remediate=False,
            force_unresolved=True,
        )

        m13_path = self._m13_db_path or M13_DB_DEFAULT
        if run_upstream:
            if m13_db:
                pp = PowerPlatformScenarioB(database=m13_db).run()
            else:
                m13_db = WorkflowDatabase(m13_path)
                m13_db.reset()
                pp = PowerPlatformScenarioB(database=m13_db).run()
        else:
            pp = {"passed": True, "correlation_id": "CORR-SCEN-B-SYN", "m14_integration_event": {}}
            m13_db = m13_db or WorkflowDatabase(m13_path)

        db = self._bootstrap_store()
        inbox = M13IntegrationInbox(db, m13_db_path=m13_db.path)
        consumptions = inbox.consume_pending()
        primary = next((c for c in consumptions if c.status == "success"), None)
        if not primary or not primary.case_id:
            return self._failed_payload(m7, pp, consumptions, reason="M13_INBOX_NO_CASE")

        orchestrator = DynamicsOperationsOrchestrator(db)
        correlation_id = primary.correlation_id or pp.get("correlation_id", f"CORR-{uuid.uuid4().hex[:8]}")

        path_a_db = DynamicsDatabase(Path(tempfile.mkdtemp()) / "path_a.db")
        path_a_db.reset()
        catalog = json.loads((DATA_DIR / "inventory_catalog.json").read_text(encoding="utf-8"))
        budgets = json.loads((DATA_DIR / "finance_budgets.json").read_text(encoding="utf-8"))
        path_a_db.seed_inventory_from_catalog(catalog["items"])
        path_a_db.seed_finance_budgets(budgets["budget_lines"])

        case_a_id = self._clone_case(path_a_db, db, primary.case_id, correlation_id + "-A")
        orch_a = DynamicsOperationsOrchestrator(path_a_db, m13_db_path=m13_db.path)
        result_a = orch_a.resolve_case_with_part(
            case_id=case_a_id,
            part_item_id=PATH_A_PART,
            correlation_id=correlation_id + "-A",
            path_key="path_a_stock_available",
            device_id=SCENARIO_B_DEVICE,
        )

        path_b_db = DynamicsDatabase(Path(tempfile.mkdtemp()) / "path_b.db")
        path_b_db.reset()
        path_b_db.seed_inventory_from_catalog(catalog["items"])
        path_b_db.seed_finance_budgets(budgets["budget_lines"])
        case_b_id = self._clone_case(path_b_db, db, primary.case_id, correlation_id + "-B")
        requisition_id = self._prepare_m13_procurement(m13_db, correlation_id + "-B")
        orch_b = DynamicsOperationsOrchestrator(path_b_db, m13_db_path=m13_db.path)
        result_b = orch_b.resolve_case_with_part(
            case_id=case_b_id,
            part_item_id=PATH_B_PART,
            correlation_id=correlation_id + "-B",
            path_key="path_b_procurement",
            source_requisition_id=requisition_id,
            device_id=SCENARIO_B_DEVICE,
        )

        events = m13_db.integration_events_for_correlation(correlation_id)
        duplicate_replay = False
        if events:
            dup = inbox.consume_event(events[0], actor_role="d365_integration")
            duplicate_replay = dup.idempotent_replay or dup.status == "success"
        unauthorized = self._unauthorized_case_attempt(db)

        m2 = build_report()
        rollout = CopilotRolloutAuthorization().authorise(
            m2_gate_passed=m2["copilot_readiness"]["readiness_gate_passed"],
            blocker_count=m2["copilot_readiness"]["blockers"]["blocker_count"],
            maturity_score=m2["maturity"]["overall_maturity_score"],
            human_change_approval=False,
            live_licence_assignment_requested=False,
        )

        passed = (
            m7.passed
            and bool(pp.get("passed"))
            and primary.status == "success"
            and result_a.status == "success"
            and result_a.work_order_id is not None
            and result_b.status == "success"
            and result_b.po_id is not None
            and result_b.work_order_id is not None
            and result_a.case_status == "closed"
            and result_b.case_status == "closed"
            and result_a.feedback_id
            and result_b.feedback_id
            and result_a.compliance_state == "compliant"
            and result_b.compliance_state == "compliant"
            and result_a.m15_event_id
            and result_b.m15_event_id
            and unauthorized.get("denied") is True
            and duplicate_replay
        )

        return {
            "scenario_key": self.SCENARIO_KEY,
            "synthetic": True,
            "milestone": "M14",
            "passed": passed,
            "correlation_id": correlation_id,
            "correlation_links": {
                "m7_device_id": SCENARIO_B_DEVICE,
                "m7_employee_id": SCENARIO_B_EMPLOYEE,
                "m13_correlation_id": pp.get("correlation_id"),
                "m14_case_id": primary.case_id,
                "m14_m13_event_id": primary.event_id,
            },
            "m7_endpoint_steps": m7.to_dict(),
            "m13_workflow_passed": bool(pp.get("passed")),
            "m13_integration_consumption": primary.to_dict(),
            "path_a_stock_available": result_a.to_dict(),
            "path_b_procurement": result_b.to_dict(),
            "failure_paths_exercised": {
                "duplicate_m13_consumption_idempotent": duplicate_replay,
                "unauthorized_case_create": unauthorized,
            },
            "dynamics_case_persisted": True,
            "live_dynamics_executed": False,
            "m15_outbound_emitted": bool(result_a.m15_event_id or result_b.m15_event_id),
            "rollout_authorization": rollout.to_dict(),
        }

    def _prepare_m13_procurement(self, m13_db: WorkflowDatabase, correlation_suffix: str) -> str:
        workflow = WorkflowExecutionService(m13_db)
        requisition_id = f"REQ-SYN-M14-{uuid.uuid4().hex[:8].upper()}"
        plan = ToolInvocationPlan(
            tool_id="procurement_request_prepare",
            transaction_kind="execute",
            parameters={
                "item_id": PATH_B_PART,
                "quantity": 1,
                "cost_centre_id": "CC-SYN-4401",
                "requisition_id": requisition_id,
                "idempotency_key": f"m14-path-b-{correlation_suffix}",
            },
            action_version="1.0.0",
            requires_approval=True,
        )
        result = workflow.submit_procurement(
            plan=plan,
            role_id="ROLE-EMPLOYEE",
            requester_employee_id="STAFF-SYN-00005",
            approver_employee_id="STAFF-SYN-00002",
            approval_status="approved",
            business_unit_id="BU-SYN-OPERATIONS",
            amount_gbp_est=900.0,
            session_id=f"M14-PROC-{uuid.uuid4().hex[:8]}",
        )
        if result.status != "success" or not result.requisition_id:
            raise RuntimeError(f"M13 procurement seed failed: {result.to_dict()}")
        return result.requisition_id

    def _clone_case(
        self,
        target: DynamicsDatabase,
        source: DynamicsDatabase,
        case_id: str,
        correlation_id: str,
    ) -> str:
        case = source.get_case(case_id)
        if not case:
            raise ValueError("case missing")
        new_id = case_id + "-CLONE"
        with target.transaction() as conn:
            conn.execute(
                """
                INSERT INTO d365_case(
                    case_id, title, category, device_id,
                    requester_employee_id, owner_employee_id, business_unit_id,
                    queue_id, status, priority, correlation_id, source_event_id,
                    sla_due_at_utc, created_at_utc, row_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, 1)
                """,
                (
                    new_id,
                    case["title"],
                    case["category"],
                    case["device_id"],
                    case["requester_employee_id"],
                    case["owner_employee_id"],
                    case["business_unit_id"],
                    case["queue_id"],
                    case["priority"],
                    correlation_id,
                    f"{case['source_event_id']}-clone",
                    case["sla_due_at_utc"],
                    case["created_at_utc"],
                ),
            )
        return new_id

    def _unauthorized_case_attempt(self, db: DynamicsDatabase) -> dict[str, Any]:
        from dynamics365.customer_service import CustomerServiceCaseService

        svc = CustomerServiceCaseService(db)
        result = svc.create_case_from_m13(
            source_event_id=f"EVT-UNAUTH-{uuid.uuid4().hex[:8]}",
            title="Unauthorized",
            category="general",
            device_id=None,
            requester_employee_id="STAFF-SYN-00007",
            owner_employee_id="STAFF-SYN-00007",
            business_unit_id="BU-SYN-CLINICAL",
            correlation_id="CORR-UNAUTH",
            actor_role="nova_employee",
            actor_employee_id="STAFF-SYN-00007",
            actor_business_unit_id="BU-SYN-CLINICAL",
        )
        return {"denied": result.status == "denied", "reason_codes": result.reason_codes}

    def _failed_payload(self, m7: Any, pp: dict, consumptions: list, reason: str) -> dict[str, Any]:
        return {
            "scenario_key": self.SCENARIO_KEY,
            "synthetic": True,
            "milestone": "M14",
            "passed": False,
            "failure_reason": reason,
            "m7_endpoint_steps": m7.to_dict(),
            "m13_workflow_passed": bool(pp.get("passed")),
            "m13_consumptions": [c.to_dict() for c in consumptions],
        }