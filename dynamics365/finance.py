"""Finance budget commit and invoice matching — amounts in integer minor GBP units."""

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
class FinanceCommitResult:
    status: str
    reason_codes: list[str]
    committed_minor_gbp: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "committed_minor_gbp": self.committed_minor_gbp,
        }


@dataclass
class InvoiceMatchResult:
    match_id: str
    status: str
    reason_codes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"match_id": self.match_id, "status": self.status, "reason_codes": self.reason_codes}


class FinanceService:
    def __init__(self, database: DynamicsDatabase, authz: DynamicsAuthorizationEngine | None = None) -> None:
        self._db = database
        self._authz = authz or DynamicsAuthorizationEngine()

    def commit_budget(
        self,
        *,
        cost_centre_id: str,
        amount_minor_gbp: int,
        actor_role: str,
        actor_employee_id: str,
        po_submitter_employee_id: str | None = None,
        po_id: str | None = None,
        expected_row_version: int | None = None,
        _test_inject_failure_after_claim: bool = False,
    ) -> FinanceCommitResult:
        if po_submitter_employee_id and po_submitter_employee_id == actor_employee_id:
            return FinanceCommitResult("denied", ["SEGREGATION_OF_DUTIES_VIOLATION"])
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_finance_budget_line",
            operation="commit",
            actor_employee_id=actor_employee_id,
            owner_employee_id=None,
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        if not decision.permitted:
            return FinanceCommitResult("denied", decision.reason_codes)

        with self._db.transaction() as conn:
            if po_id:
                claimed, prior = self._db.claim_finance_po_commit(
                    conn,
                    po_id=po_id,
                    cost_centre_id=cost_centre_id,
                    amount_minor_gbp=amount_minor_gbp,
                )
                if not claimed and prior is not None:
                    return FinanceCommitResult(
                        "success",
                        ["IDEMPOTENT_REPLAY"],
                        committed_minor_gbp=prior,
                    )
            row = conn.execute(
                "SELECT * FROM d365_finance_budget_line WHERE cost_centre_id = ?",
                (cost_centre_id,),
            ).fetchone()
            if not row:
                return FinanceCommitResult("failed", ["COST_CENTRE_NOT_FOUND"])
            if _test_inject_failure_after_claim:
                raise RuntimeError("TEST_INJECTED_PERSISTENCE_FAILURE")
            version = int(row["row_version"])
            if expected_row_version is not None and version != expected_row_version:
                return FinanceCommitResult("failed", ["BUDGET_CONCURRENCY_CONFLICT"])
            annual = int(row["annual_budget_minor_gbp"])
            committed = int(row["committed_minor_gbp"]) + amount_minor_gbp
            if committed > annual:
                return FinanceCommitResult("failed", ["BUDGET_EXCEEDED"])
            updated = conn.execute(
                """
                UPDATE d365_finance_budget_line
                SET committed_minor_gbp = ?, row_version = row_version + 1
                WHERE cost_centre_id = ? AND row_version = ?
                """,
                (committed, cost_centre_id, version),
            )
            if updated.rowcount != 1:
                return FinanceCommitResult("failed", ["BUDGET_CONCURRENCY_CONFLICT"])
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_finance_budget_line",
                record_id=cost_centre_id,
                actor_employee_id=actor_employee_id,
                operation="commit",
                detail={"amount_minor_gbp": amount_minor_gbp},
            )
        return FinanceCommitResult("success", ["BUDGET_COMMITTED"], committed_minor_gbp=committed)

    def match_invoice_to_po(
        self,
        *,
        po_id: str,
        amount_minor_gbp: int,
        correlation_id: str,
        actor_role: str,
        actor_employee_id: str,
    ) -> InvoiceMatchResult:
        decision = self._authz.authorize(
            role_logical_name=actor_role,
            table_logical_name="d365_finance_invoice_match",
            operation="create",
            actor_employee_id=actor_employee_id,
            owner_employee_id=None,
            business_unit_id=None,
            actor_business_unit_id=None,
        )
        if not decision.permitted:
            return InvoiceMatchResult("", "denied", decision.reason_codes)

        with self._db.transaction() as conn:
            po = conn.execute(
                """
                SELECT amount_minor_gbp, cost_centre_id, created_at_utc
                FROM d365_procurement_order WHERE po_id = ?
                """,
                (po_id,),
            ).fetchone()
            if not po:
                return InvoiceMatchResult("", "failed", ["PO_NOT_FOUND"])
            if int(po["amount_minor_gbp"]) != amount_minor_gbp:
                return InvoiceMatchResult("", "failed", ["INVOICE_AMOUNT_MISMATCH"])
            match_id = f"INV-MATCH-{uuid.uuid4().hex[:10].upper()}"
            conn.execute(
                """
                INSERT INTO d365_finance_invoice_match(
                    match_id, po_id, amount_minor_gbp, status, correlation_id, created_at_utc
                ) VALUES (?, ?, ?, 'matched', ?, ?)
                """,
                (match_id, po_id, amount_minor_gbp, correlation_id, _utc_now()),
            )
            cost_centre = po["cost_centre_id"]
            conn.execute(
                """
                UPDATE d365_finance_budget_line
                SET spent_minor_gbp = spent_minor_gbp + ?,
                    committed_minor_gbp = committed_minor_gbp - ?,
                    row_version = row_version + 1
                WHERE cost_centre_id = ?
                """,
                (amount_minor_gbp, amount_minor_gbp, cost_centre),
            )
            conn.execute(
                "UPDATE d365_procurement_order SET status = 'invoiced', row_version = row_version + 1 WHERE po_id = ?",
                (po_id,),
            )
            self._db.insert_audit(
                conn,
                entity_logical_name="d365_finance_invoice_match",
                record_id=match_id,
                actor_employee_id=actor_employee_id,
                operation="match",
                detail={"po_id": po_id, "amount_minor_gbp": amount_minor_gbp},
            )
        return InvoiceMatchResult(match_id, "success", ["INVOICE_MATCHED"])