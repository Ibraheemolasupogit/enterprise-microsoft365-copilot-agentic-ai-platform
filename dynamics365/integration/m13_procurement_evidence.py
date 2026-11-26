"""Validate M13 procurement requisition and approval evidence before M14 PO execution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dynamics365.paths import M13_WORKFLOW_DB
from power_platform.store.database import WorkflowDatabase


@dataclass
class ProcurementEvidenceResult:
    valid: bool
    reason_codes: list[str]
    requisition: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "reason_codes": self.reason_codes,
            "requisition_id": (self.requisition or {}).get("requisition_id"),
        }


class M13ProcurementEvidenceValidator:
    """Read-only validation against the M13 workflow store (separate database)."""

    def __init__(self, m13_db_path: Path | None = None) -> None:
        self._m13 = WorkflowDatabase(m13_db_path or M13_WORKFLOW_DB)

    def validate_for_po(
        self,
        *,
        requisition_id: str,
        item_id: str,
        quantity: int,
        cost_centre_id: str,
    ) -> ProcurementEvidenceResult:
        req = self._m13.get_purchaserequisition(requisition_id)
        if not req:
            return ProcurementEvidenceResult(False, ["M13_REQUISITION_NOT_FOUND"])
        if req.get("status") != "submitted":
            return ProcurementEvidenceResult(False, ["M13_REQUISITION_NOT_EXECUTABLE"])

        approval_id = req.get("approval_id")
        if not approval_id:
            return ProcurementEvidenceResult(False, ["M13_APPROVAL_MISSING"])

        with self._m13._connect() as conn:
            approval = conn.execute(
                "SELECT status FROM nova_approvalrequest WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
        if not approval:
            return ProcurementEvidenceResult(False, ["M13_APPROVAL_NOT_FOUND"])
        if approval["status"] != "consumed":
            return ProcurementEvidenceResult(False, ["M13_APPROVAL_NOT_CONSUMED"])

        if req.get("item_id") != item_id:
            return ProcurementEvidenceResult(False, ["M13_REQUISITION_ITEM_MISMATCH"])
        if int(req.get("quantity", 0)) != quantity:
            return ProcurementEvidenceResult(False, ["M13_REQUISITION_QUANTITY_MISMATCH"])
        if req.get("cost_centre_id") != cost_centre_id:
            return ProcurementEvidenceResult(False, ["M13_REQUISITION_COST_CENTRE_MISMATCH"])

        return ProcurementEvidenceResult(True, ["M13_PROCUREMENT_EVIDENCE_VALID"], req)