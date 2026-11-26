"""Field Service work order scheduling."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.routing import FieldServiceRoutingEngine
from dynamics365.store.database import DynamicsDatabase


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class WorkOrderResult:
    work_order_id: str
    status: str
    reason_codes: list[str]
    routing: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "work_order_id": self.work_order_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "routing": self.routing,
        }


class FieldServiceWorkOrderService:
    def __init__(
        self,
        database: DynamicsDatabase,
        authz: DynamicsAuthorizationEngine | None = None,
        routing: FieldServiceRoutingEngine | None = None,
    ) -> None:
        self._db = database
        self._authz = authz or DynamicsAuthorizationEngine()
        self._routing = routing or FieldServiceRoutingEngine()

    def schedule_repair(
        self,
        *,
        case_id: str,
        part_item_id: str | None,
        queue_id: str,
        business_unit_id: str,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
        part_category: str | None = None,
        _test_inject_failure: bool = False,
    ) -> WorkOrderResult:
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_workorder",
            operation="create",
            actor_employee_id=actor_employee_id,
            owner_employee_id=actor_employee_id,
            business_unit_id=business_unit_id,
            actor_business_unit_id=business_unit_id,
        )
        if not decision.permitted:
            return WorkOrderResult("", "denied", decision.reason_codes)

        case = self._db.get_case(case_id)
        if not case:
            return WorkOrderResult("", "failed", ["CASE_NOT_FOUND"])

        route = self._routing.route(
            queue_id=queue_id,
            business_unit_id=business_unit_id,
            part_category=part_category,
        )
        if not route.engineer_employee_id:
            return WorkOrderResult("", "failed", route.reason_codes)

        work_order_id = f"WO-{uuid.uuid4().hex[:12].upper()}"
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO d365_workorder(
                    work_order_id, case_id, engineer_employee_id, part_item_id,
                    status, scheduled_start_utc, correlation_id, created_at_utc, row_version
                ) VALUES (?, ?, ?, ?, 'scheduled', ?, ?, ?, 1)
                """,
                (
                    work_order_id,
                    case_id,
                    route.engineer_employee_id,
                    part_item_id,
                    _utc_now(),
                    correlation_id,
                    _utc_now(),
                ),
            )
            conn.execute(
                "UPDATE d365_case SET status = 'in_progress', row_version = row_version + 1 WHERE case_id = ?",
                (case_id,),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_workorder",
                record_id=work_order_id,
                actor_employee_id=actor_employee_id,
                operation="create",
                detail={"case_id": case_id, "engineer": route.engineer_employee_id},
            )
            if _test_inject_failure:
                raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")

        return WorkOrderResult(
            work_order_id,
            "success",
            ["WORK_ORDER_SCHEDULED"],
            routing=route.to_dict(),
        )

    def complete_work_order(self, work_order_id: str, *, actor_employee_id: str) -> WorkOrderResult:
        with self._db.transaction() as conn:
            row = conn.execute(
                "SELECT case_id FROM d365_workorder WHERE work_order_id = ?",
                (work_order_id,),
            ).fetchone()
            if not row:
                return WorkOrderResult("", "failed", ["WORK_ORDER_NOT_FOUND"])
            case_id = row["case_id"]
            conn.execute(
                """
                UPDATE d365_workorder
                SET status = 'completed', completed_at_utc = ?, row_version = row_version + 1
                WHERE work_order_id = ?
                """,
                (_utc_now(), work_order_id),
            )
            conn.execute(
                """
                UPDATE d365_case
                SET status = 'pending_closure', row_version = row_version + 1
                WHERE case_id = ?
                """,
                (case_id,),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_workorder",
                record_id=work_order_id,
                actor_employee_id=actor_employee_id,
                operation="complete",
                detail={"case_id": case_id},
            )
        return WorkOrderResult(work_order_id, "success", ["WORK_ORDER_COMPLETED"])

    def complete_work_order_delayed(
        self,
        work_order_id: str,
        *,
        actor_employee_id: str,
    ) -> WorkOrderResult:
        with self._db.transaction() as conn:
            row = conn.execute(
                "SELECT case_id FROM d365_workorder WHERE work_order_id = ?",
                (work_order_id,),
            ).fetchone()
            if not row:
                return WorkOrderResult("", "failed", ["WORK_ORDER_NOT_FOUND"])
            case_id = row["case_id"]
            conn.execute(
                """
                UPDATE d365_workorder
                SET status = 'delayed_completed', completed_at_utc = ?, row_version = row_version + 1
                WHERE work_order_id = ?
                """,
                (_utc_now(), work_order_id),
            )
            conn.execute(
                """
                UPDATE d365_case
                SET status = 'pending_closure', row_version = row_version + 1
                WHERE case_id = ?
                """,
                (case_id,),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_workorder",
                record_id=work_order_id,
                actor_employee_id=actor_employee_id,
                operation="complete_delayed",
                detail={"case_id": case_id},
            )
        return WorkOrderResult(work_order_id, "success", ["WORK_ORDER_DELAYED_COMPLETE"])