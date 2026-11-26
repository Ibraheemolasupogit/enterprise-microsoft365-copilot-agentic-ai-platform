"""Dynamics 365 operations orchestration — case resolution paths A and B."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dynamics365.case_resolution import CaseResolutionFinalizer
from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.field_service import FieldServiceWorkOrderService
from dynamics365.finance import FinanceService
from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.inventory import InventoryService
from dynamics365.paths import M13_WORKFLOW_DB
from dynamics365.procurement import ProcurementService
from dynamics365.store.database import DynamicsDatabase

PATH_A_PART = "INV-SYN-BATTERY-07"
PATH_B_PART = "INV-SYN-MOTHERBOARD-07"
DEFAULT_COST_CENTRE = "CC-SYN-4401"


@dataclass
class ResolutionPathResult:
    path_key: str
    part_item_id: str
    status: str
    reason_codes: list[str]
    work_order_id: str | None = None
    reservation_id: str | None = None
    po_id: str | None = None
    m15_event_id: str | None = None
    feedback_id: str | None = None
    compliance_state: str | None = None
    case_status: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "path_key": self.path_key,
            "part_item_id": self.part_item_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "work_order_id": self.work_order_id,
            "reservation_id": self.reservation_id,
            "po_id": self.po_id,
            "m15_event_id": self.m15_event_id,
            "feedback_id": self.feedback_id,
            "compliance_state": self.compliance_state,
            "case_status": self.case_status,
        }


class DynamicsOperationsOrchestrator:
    def __init__(self, database: DynamicsDatabase, m13_db_path: Path | None = None) -> None:
        self._db = database
        m13_path = m13_db_path or M13_WORKFLOW_DB
        self._cases = CustomerServiceCaseService(database)
        self._inventory = InventoryService(database)
        self._field = FieldServiceWorkOrderService(database)
        self._procurement = ProcurementService(database, m13_db_path=m13_path)
        self._finance = FinanceService(database)
        self._finalizer = CaseResolutionFinalizer(database)
        self._m15 = M15OutboundEventWriter(database)

    def resolve_case_with_part(
        self,
        *,
        case_id: str,
        part_item_id: str,
        correlation_id: str,
        path_key: str,
        source_requisition_id: str | None = None,
        device_id: str | None = None,
        use_delayed_repair_completion: bool = False,
    ) -> ResolutionPathResult:
        case = self._db.get_case(case_id)
        if not case:
            return ResolutionPathResult(path_key, part_item_id, "failed", ["CASE_NOT_FOUND"])

        available, on_hand = self._inventory.check_availability(part_item_id, 1)
        queue_id = case["queue_id"]
        business_unit_id = case["business_unit_id"]

        if available:
            reserve = self._inventory.reserve_for_case(
                item_id=part_item_id,
                quantity=1,
                case_id=case_id,
                correlation_id=correlation_id,
                actor_role="d365_field_engineer",
                actor_employee_id="STAFF-SYN-00005",
            )
            if reserve.status != "success":
                return ResolutionPathResult(
                    path_key,
                    part_item_id,
                    reserve.status,
                    reserve.reason_codes,
                )
            wo = self._field.schedule_repair(
                case_id=case_id,
                part_item_id=part_item_id,
                queue_id=queue_id,
                business_unit_id=business_unit_id,
                correlation_id=correlation_id,
                actor_role="d365_field_engineer",
                actor_employee_id="STAFF-SYN-00005",
                part_category="spares",
            )
            if wo.status != "success":
                return ResolutionPathResult(
                    path_key,
                    part_item_id,
                    wo.status,
                    wo.reason_codes,
                    reservation_id=reserve.reservation_id,
                )
            if use_delayed_repair_completion:
                complete = self._field.complete_work_order_delayed(
                    wo.work_order_id,
                    actor_employee_id="STAFF-SYN-00005",
                )
            else:
                complete = self._field.complete_work_order(
                    wo.work_order_id,
                    actor_employee_id="STAFF-SYN-00005",
                )
            if complete.status != "success":
                return ResolutionPathResult(
                    path_key,
                    part_item_id,
                    complete.status,
                    complete.reason_codes,
                    work_order_id=wo.work_order_id,
                    reservation_id=reserve.reservation_id,
                )
            return self._finalize_path(
                case_id=case_id,
                work_order_id=wo.work_order_id,
                part_item_id=part_item_id,
                path_key=path_key,
                correlation_id=correlation_id,
                device_id=device_id or case.get("device_id"),
                reservation_id=reserve.reservation_id,
            )

        po = self._procurement.create_po_for_case(
            case_id=case_id,
            item_id=part_item_id,
            quantity=1,
            cost_centre_id=DEFAULT_COST_CENTRE,
            correlation_id=correlation_id,
            actor_role="d365_procurement_officer",
            actor_employee_id="STAFF-SYN-00005",
            source_requisition_id=source_requisition_id,
            require_m13_evidence=True,
        )
        if po.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                po.status,
                po.reason_codes,
            )
        commit = self._finance.commit_budget(
            cost_centre_id=DEFAULT_COST_CENTRE,
            amount_minor_gbp=po.amount_minor_gbp,
            actor_role="d365_finance_approver",
            actor_employee_id="STAFF-SYN-00002",
            po_submitter_employee_id="STAFF-SYN-00005",
            po_id=po.po_id,
        )
        if commit.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                commit.status,
                commit.reason_codes,
                po_id=po.po_id,
            )
        match = self._finance.match_invoice_to_po(
            po_id=po.po_id,
            amount_minor_gbp=po.amount_minor_gbp,
            correlation_id=correlation_id,
            actor_role="d365_finance_approver",
            actor_employee_id="STAFF-SYN-00002",
        )
        if match.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                match.status,
                match.reason_codes,
                po_id=po.po_id,
            )
        receipt = self._procurement.receive_goods_for_po(
            po_id=po.po_id,
            correlation_id=correlation_id,
            actor_role="d365_procurement_officer",
            actor_employee_id="STAFF-SYN-00005",
        )
        if receipt.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                receipt.status,
                receipt.reason_codes,
                po_id=po.po_id,
            )
        reserve = self._inventory.reserve_for_case(
            item_id=part_item_id,
            quantity=1,
            case_id=case_id,
            correlation_id=correlation_id,
            actor_role="d365_field_engineer",
            actor_employee_id="STAFF-SYN-00005",
        )
        if reserve.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                reserve.status,
                reserve.reason_codes,
                po_id=po.po_id,
            )
        wo = self._field.schedule_repair(
            case_id=case_id,
            part_item_id=part_item_id,
            queue_id=queue_id,
            business_unit_id=business_unit_id,
            correlation_id=correlation_id,
            actor_role="d365_field_engineer",
            actor_employee_id="STAFF-SYN-00005",
            part_category="motherboard",
        )
        if wo.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                wo.status,
                wo.reason_codes,
                po_id=po.po_id,
                reservation_id=reserve.reservation_id,
            )
        if use_delayed_repair_completion:
            complete = self._field.complete_work_order_delayed(
                wo.work_order_id,
                actor_employee_id="STAFF-SYN-00005",
            )
        else:
            complete = self._field.complete_work_order(
                wo.work_order_id,
                actor_employee_id="STAFF-SYN-00005",
            )
        if complete.status != "success":
            return ResolutionPathResult(
                path_key,
                part_item_id,
                complete.status,
                complete.reason_codes,
                work_order_id=wo.work_order_id,
                reservation_id=reserve.reservation_id,
                po_id=po.po_id,
            )
        return self._finalize_path(
            case_id=case_id,
            work_order_id=wo.work_order_id,
            part_item_id=part_item_id,
            path_key=path_key,
            correlation_id=correlation_id,
            device_id=device_id or case.get("device_id"),
            reservation_id=reserve.reservation_id,
            po_id=po.po_id,
        )

    def _finalize_path(
        self,
        *,
        case_id: str,
        work_order_id: str,
        part_item_id: str,
        path_key: str,
        correlation_id: str,
        device_id: str | None,
        reservation_id: str | None = None,
        po_id: str | None = None,
    ) -> ResolutionPathResult:
        finalized = self._finalizer.finalize_after_repair(
            case_id=case_id,
            work_order_id=work_order_id,
            device_id=device_id,
            correlation_id=correlation_id,
            actor_role="d365_helpdesk_agent",
            actor_employee_id="STAFF-SYN-00005",
        )
        closed = self._db.get_case(case_id)
        return ResolutionPathResult(
            path_key,
            part_item_id,
            finalized.status,
            finalized.reason_codes,
            work_order_id=work_order_id,
            reservation_id=reservation_id,
            po_id=po_id,
            m15_event_id=finalized.m15_event_id,
            feedback_id=finalized.feedback_id,
            compliance_state=finalized.compliance_state,
            case_status=closed.get("status") if closed else None,
        )

    def _emit_m15(self, case_id: str, correlation_id: str) -> str:
        case = self._db.get_case(case_id)
        if not case:
            return ""
        event = M15SalesforceCaseSyncEvent(
            case_id=case_id,
            correlation_id=correlation_id,
            title=case["title"],
            status=case["status"],
            device_id=case.get("device_id"),
            requester_employee_id=case["requester_employee_id"],
        )
        return self._m15.emit_case_sync(event)