"""Inventory and reservation service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.store.database import DynamicsDatabase


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ReservationResult:
    reservation_id: str
    status: str
    reason_codes: list[str]
    available_quantity: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "reservation_id": self.reservation_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "available_quantity": self.available_quantity,
        }


class InventoryService:
    def __init__(self, database: DynamicsDatabase, authz: DynamicsAuthorizationEngine | None = None) -> None:
        self._db = database
        self._authz = authz or DynamicsAuthorizationEngine()

    def check_availability(self, item_id: str, quantity: int = 1) -> tuple[bool, int]:
        item = self._db.get_inventory_item(item_id)
        if not item:
            return False, 0
        on_hand = int(item["quantity_on_hand"])
        return on_hand >= quantity, on_hand

    def reserve_for_case(
        self,
        *,
        item_id: str,
        quantity: int,
        case_id: str,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
        _test_inject_failure_after_reserve: bool = False,
    ) -> ReservationResult:
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_inventory_item",
            operation="reserve",
            actor_employee_id=actor_employee_id,
            owner_employee_id=actor_employee_id,
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        if not decision.permitted:
            return ReservationResult("", "denied", decision.reason_codes)

        item = self._db.get_inventory_item(item_id)
        if not item:
            return ReservationResult("", "failed", ["ITEM_NOT_FOUND"], 0)
        on_hand = int(item["quantity_on_hand"])
        if on_hand < quantity:
            return ReservationResult("", "stock_unavailable", ["INSUFFICIENT_STOCK"], on_hand)

        reservation_id = f"RSV-{uuid.uuid4().hex[:12].upper()}"
        row_version = int(item["row_version"])

        try:
            with self._db.transaction() as conn:
                ok, reasons, _ = self._db.adjust_inventory(
                    conn,
                    item_id=item_id,
                    delta=-quantity,
                    expected_row_version=row_version,
                )
                if not ok:
                    return ReservationResult("", "failed", reasons, on_hand)
                conn.execute(
                    """
                    INSERT INTO d365_inventory_reservation(
                        reservation_id, item_id, quantity, case_id,
                        status, correlation_id, created_at_utc, row_version
                    ) VALUES (?, ?, ?, ?, 'committed', ?, ?, 1)
                    """,
                    (reservation_id, item_id, quantity, case_id, correlation_id, _utc_now()),
                )
                self._db.insert_audit(
                    conn,
                    entity_logical_name="d365_inventory_reservation",
                    record_id=reservation_id,
                    actor_employee_id=actor_employee_id,
                    operation="reserve",
                    detail={"item_id": item_id, "quantity": quantity, "case_id": case_id},
                )
                if _test_inject_failure_after_reserve:
                    raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")
        except RuntimeError:
            raise

        return ReservationResult(reservation_id, "success", ["STOCK_RESERVED"])