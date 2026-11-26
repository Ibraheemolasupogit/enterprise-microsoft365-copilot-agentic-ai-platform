"""Procurement order creation when stock is unavailable."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dynamics365.authorization import DynamicsAuthorizationEngine
from dynamics365.integration.m13_procurement_evidence import M13ProcurementEvidenceValidator
from dynamics365.paths import DATA_DIR, M13_WORKFLOW_DB
from dynamics365.store.database import DynamicsDatabase


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ProcurementOrderResult:
    po_id: str
    status: str
    reason_codes: list[str]
    amount_minor_gbp: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "po_id": self.po_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "amount_minor_gbp": self.amount_minor_gbp,
        }


@dataclass
class GoodsReceiptResult:
    receipt_id: str
    status: str
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
        }


class ProcurementService:
    def __init__(
        self,
        database: DynamicsDatabase,
        authz: DynamicsAuthorizationEngine | None = None,
        m13_db_path: Path | None = None,
    ) -> None:
        self._db = database
        self._authz = authz or DynamicsAuthorizationEngine()
        self._m13_evidence = M13ProcurementEvidenceValidator(m13_db_path or M13_WORKFLOW_DB)
        suppliers = json.loads((DATA_DIR / "suppliers.json").read_text(encoding="utf-8"))
        self._supplier_by_item = {
            s["item_id"]: s["supplier_id"] for s in suppliers["item_supplier_map"]
        }

    def create_po_for_case(
        self,
        *,
        case_id: str,
        item_id: str,
        quantity: int,
        cost_centre_id: str,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
        source_requisition_id: str | None = None,
        require_m13_evidence: bool = True,
        _test_inject_failure: bool = False,
    ) -> ProcurementOrderResult:
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_procurement_order",
            operation="create",
            actor_employee_id=actor_employee_id,
            owner_employee_id=actor_employee_id,
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        if not decision.permitted:
            return ProcurementOrderResult("", "denied", decision.reason_codes)

        item = self._db.get_inventory_item(item_id)
        if not item:
            return ProcurementOrderResult("", "failed", ["ITEM_NOT_FOUND"])
        supplier_id = self._supplier_by_item.get(item_id)
        if not supplier_id:
            return ProcurementOrderResult("", "failed", ["SUPPLIER_NOT_MAPPED"])

        if require_m13_evidence:
            if not source_requisition_id:
                return ProcurementOrderResult("", "failed", ["M13_REQUISITION_REQUIRED"])
            evidence = self._m13_evidence.validate_for_po(
                requisition_id=source_requisition_id,
                item_id=item_id,
                quantity=quantity,
                cost_centre_id=cost_centre_id,
            )
            if not evidence.valid:
                return ProcurementOrderResult("", "failed", evidence.reason_codes)

        amount_minor = int(item["unit_cost_minor_gbp"]) * quantity
        po_id = f"PO-{uuid.uuid4().hex[:12].upper()}"

        with self._db.transaction() as conn:
            if source_requisition_id:
                claimed, existing_po = self._db.claim_requisition_execution(
                    conn,
                    source_requisition_id=source_requisition_id,
                    po_id=po_id,
                    correlation_id=correlation_id,
                )
                if not claimed and existing_po:
                    return ProcurementOrderResult(
                        existing_po,
                        "success",
                        ["IDEMPOTENT_REPLAY"],
                        amount_minor_gbp=amount_minor,
                    )
            dup = conn.execute(
                """
                SELECT po_id FROM d365_procurement_order
                WHERE case_id = ? AND item_id = ? AND status NOT IN ('cancelled')
                """,
                (case_id, item_id),
            ).fetchone()
            if dup:
                return ProcurementOrderResult("", "failed", ["DUPLICATE_PURCHASE_ORDER"])
            conn.execute(
                """
                INSERT INTO d365_procurement_order(
                    po_id, case_id, item_id, supplier_id, quantity,
                    amount_minor_gbp, cost_centre_id, status,
                    correlation_id, source_requisition_id, created_at_utc, row_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'submitted', ?, ?, ?, 1)
                """,
                (
                    po_id,
                    case_id,
                    item_id,
                    supplier_id,
                    quantity,
                    amount_minor,
                    cost_centre_id,
                    correlation_id,
                    source_requisition_id,
                    _utc_now(),
                ),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_procurement_order",
                record_id=po_id,
                actor_employee_id=actor_employee_id,
                operation="create",
                detail={"case_id": case_id, "item_id": item_id},
            )
            if _test_inject_failure:
                raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")

        return ProcurementOrderResult(po_id, "success", ["PO_CREATED"], amount_minor_gbp=amount_minor)

    def receive_goods_for_po(
        self,
        *,
        po_id: str,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
    ) -> GoodsReceiptResult:
        """Goods receipt and stock reconciliation after financial approval."""
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_procurement_order",
            operation="execute",
            actor_employee_id=actor_employee_id,
            owner_employee_id=actor_employee_id,
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        if not decision.permitted:
            return GoodsReceiptResult("", "denied", decision.reason_codes)

        receipt_id = f"GRN-{uuid.uuid4().hex[:12].upper()}"
        with self._db.transaction() as conn:
            po = conn.execute(
                "SELECT item_id, quantity, status FROM d365_procurement_order WHERE po_id = ?",
                (po_id,),
            ).fetchone()
            if not po:
                return GoodsReceiptResult("", "failed", ["PO_NOT_FOUND"])
            prior = conn.execute(
                "SELECT receipt_id FROM d365_goods_receipt WHERE po_id = ?",
                (po_id,),
            ).fetchone()
            if prior or po["status"] == "received":
                receipt = prior["receipt_id"] if prior else ""
                return GoodsReceiptResult(receipt, "success", ["IDEMPOTENT_REPLAY"])
            if po["status"] not in ("invoiced", "approved"):
                return GoodsReceiptResult("", "failed", ["PO_NOT_READY_FOR_RECEIPT"])

            item_id = po["item_id"]
            quantity = int(po["quantity"])
            item = conn.execute(
                "SELECT row_version FROM d365_inventory_item WHERE item_id = ?",
                (item_id,),
            ).fetchone()
            if not item:
                return GoodsReceiptResult("", "failed", ["ITEM_NOT_FOUND"])
            ok, reasons, _ = self._db.adjust_inventory(
                conn,
                item_id=item_id,
                delta=quantity,
                expected_row_version=int(item["row_version"]),
            )
            if not ok:
                return GoodsReceiptResult("", "failed", reasons)

            conn.execute(
                """
                INSERT INTO d365_goods_receipt(
                    receipt_id, po_id, item_id, quantity, correlation_id, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (receipt_id, po_id, item_id, quantity, correlation_id, _utc_now()),
            )
            conn.execute(
                """
                UPDATE d365_procurement_order
                SET status = 'received', row_version = row_version + 1
                WHERE po_id = ?
                """,
                (po_id,),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_goods_receipt",
                record_id=receipt_id,
                actor_employee_id=actor_employee_id,
                operation="receive",
                detail={"po_id": po_id, "item_id": item_id, "quantity": quantity},
            )
        return GoodsReceiptResult(receipt_id, "success", ["GOODS_RECEIVED"])