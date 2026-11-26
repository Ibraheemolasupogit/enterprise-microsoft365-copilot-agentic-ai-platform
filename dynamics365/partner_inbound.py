"""Controlled application of partner field updates to Dynamics snapshots."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from dynamics365.store.database import DynamicsDatabase


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class PartnerInboundResult:
    status: str
    reason_codes: list[str]
    idempotent_replay: bool = False
    row_version: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "idempotent_replay": self.idempotent_replay,
            "row_version": self.row_version,
        }


class PartnerInboundService:
    """Applies allowlisted partner updates without reopening closed cases or finance fields."""

    def apply_partner_update(
        self,
        *,
        case_id: str,
        partner_account_id: str,
        inbound_message_id: str,
        message_sequence: int,
        fields: dict[str, Any],
        actor_role: str = "partner_field_engineer",
    ) -> PartnerInboundResult:
        case = self._db.get_case(case_id)
        if not case:
            return PartnerInboundResult("failed", ["CASE_NOT_FOUND"])
        if case["status"] == "closed" and fields.get("internal_case_status"):
            return PartnerInboundResult("failed", ["CLOSED_CASE_INTERNAL_STATUS_DENIED"])
        if fields.get("finance_approval") is not None or fields.get("budget_commit") is not None:
            return PartnerInboundResult("failed", ["FINANCE_FIELD_DENIED"])

        with self._db.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM d365_partner_field_snapshot WHERE case_id = ?",
                (case_id,),
            ).fetchone()
            if row and row["last_inbound_message_id"] == inbound_message_id:
                return PartnerInboundResult(
                    "success",
                    ["IDEMPOTENT_INBOUND"],
                    idempotent_replay=True,
                    row_version=int(row["row_version"]),
                )
            if row and int(row["message_sequence"]) >= message_sequence:
                return PartnerInboundResult("failed", ["STALE_OR_OUT_OF_ORDER"])

            values = {
                "partner_status": fields.get("partner_status"),
                "maintenance_progress": fields.get("maintenance_progress"),
                "parts_availability": fields.get("parts_availability"),
                "estimated_completion_at_utc": fields.get("estimated_completion_at_utc"),
                "repair_confirmed": int(bool(fields.get("repair_confirmed"))),
                "external_feedback_summary": fields.get("external_feedback_summary"),
            }

            if row:
                updated = conn.execute(
                    """
                    UPDATE d365_partner_field_snapshot
                    SET partner_account_id = ?, partner_status = ?, maintenance_progress = ?,
                        parts_availability = ?, estimated_completion_at_utc = ?,
                        repair_confirmed = ?, external_feedback_summary = ?,
                        last_inbound_message_id = ?, message_sequence = ?,
                        row_version = row_version + 1, updated_at_utc = ?
                    WHERE case_id = ? AND message_sequence < ?
                    """,
                    (
                        partner_account_id,
                        values["partner_status"],
                        values["maintenance_progress"],
                        values["parts_availability"],
                        values["estimated_completion_at_utc"],
                        values["repair_confirmed"],
                        values["external_feedback_summary"],
                        inbound_message_id,
                        message_sequence,
                        _utc_now(),
                        case_id,
                        message_sequence,
                    ),
                )
                if updated.rowcount != 1:
                    return PartnerInboundResult("failed", ["CONCURRENCY_CONFLICT"])
                new_row = conn.execute(
                    "SELECT row_version FROM d365_partner_field_snapshot WHERE case_id = ?",
                    (case_id,),
                ).fetchone()
                row_version = int(new_row["row_version"]) if new_row else None
            else:
                conn.execute(
                    """
                    INSERT INTO d365_partner_field_snapshot(
                        case_id, partner_account_id, partner_status, maintenance_progress,
                        parts_availability, estimated_completion_at_utc, repair_confirmed,
                        external_feedback_summary, last_inbound_message_id, message_sequence,
                        row_version, updated_at_utc
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        case_id,
                        partner_account_id,
                        values["partner_status"],
                        values["maintenance_progress"],
                        values["parts_availability"],
                        values["estimated_completion_at_utc"],
                        values["repair_confirmed"],
                        values["external_feedback_summary"],
                        inbound_message_id,
                        message_sequence,
                        _utc_now(),
                    ),
                )
                row_version = 1

            self._db.insert_audit(
                conn,
                entity_logical_name="d365_partner_field_snapshot",
                record_id=case_id,
                actor_employee_id="SF-INTEGRATION",
                operation="partner_inbound_apply",
                detail={
                    "inbound_message_id": inbound_message_id,
                    "message_sequence": message_sequence,
                    "fields": values,
                    "actor_role": actor_role,
                },
            )

        return PartnerInboundResult("success", ["PARTNER_FIELDS_APPLIED"], row_version=row_version)

    def __init__(self, database: DynamicsDatabase) -> None:
        self._db = database