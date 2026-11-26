"""Partner inbound updates — Salesforce message to Dynamics partner snapshot."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any

from dynamics365.partner_inbound import PartnerInboundService
from dynamics365.store.database import DynamicsDatabase
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.store.database import SalesforceDatabase


@dataclass
class InboundProcessResult:
    status: str
    reason_codes: list[str]
    inbound_message_id: str
    idempotent_replay: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "inbound_message_id": self.inbound_message_id,
            "idempotent_replay": self.idempotent_replay,
        }


class SalesforceToDynamicsInboundProcessor:
    def __init__(self, dynamics_db: DynamicsDatabase, salesforce_db: SalesforceDatabase) -> None:
        self._dynamics = dynamics_db
        self._sf = salesforce_db
        self._partner = PartnerInboundService(dynamics_db)
        self._authz = SalesforceAuthorizationEngine()

    def apply_partner_message(
        self,
        *,
        partner_account_id: str,
        external_case_id: str,
        inbound_message_id: str,
        message_sequence: int,
        message_type: str,
        fields: dict[str, Any],
        role_logical_name: str = "partner_field_engineer",
        idempotent_replay: bool = False,
        _test_defer_sf_completion: bool = False,
    ) -> InboundProcessResult:
        case = self._sf.get_case_by_external_id(external_case_id)
        if not case:
            case_row = self._dynamics.get_case(external_case_id)
            if not case_row:
                return InboundProcessResult("failed", ["CASE_NOT_LINKED"], inbound_message_id)
        else:
            if case["sf_account_id"] != partner_account_id:
                return InboundProcessResult("failed", ["CROSS_ACCOUNT_DENIED"], inbound_message_id)

        authz = self._authz.authorize_inbound_payload(
            role_logical_name=role_logical_name,
            partner_account_id=partner_account_id,
            payload=fields,
            idempotent_replay=idempotent_replay,
        )
        if not authz.permitted:
            with self._sf.transaction() as s_conn:
                self._sf.claim_inbound_message(
                    s_conn,
                    inbound_message_id=inbound_message_id,
                    partner_account_id=partner_account_id,
                    external_case_id=external_case_id,
                    message_type=message_type,
                    payload=fields,
                    message_sequence=message_sequence,
                )
                self._sf.complete_inbound_message(
                    s_conn,
                    inbound_message_id=inbound_message_id,
                    partner_account_id=partner_account_id,
                    processed_state="rejected",
                    reason_codes=authz.reason_codes,
                )
            return InboundProcessResult("denied", authz.reason_codes, inbound_message_id)

        with self._sf.transaction() as s_conn:
            claimed, existing = self._sf.claim_inbound_message(
                s_conn,
                inbound_message_id=inbound_message_id,
                partner_account_id=partner_account_id,
                external_case_id=external_case_id,
                message_type=message_type,
                payload=fields,
                message_sequence=message_sequence,
            )
            if not claimed and existing and existing.get("processed_state") == "applied":
                return InboundProcessResult(
                    "success",
                    ["IDEMPOTENT_INBOUND"],
                    inbound_message_id,
                    idempotent_replay=True,
                )

        result = self._partner.apply_partner_update(
            case_id=external_case_id,
            partner_account_id=partner_account_id,
            inbound_message_id=inbound_message_id,
            message_sequence=message_sequence,
            fields=fields,
            actor_role=role_logical_name,
        )
        if result.status != "success":
            with self._sf.transaction() as s_conn:
                self._sf.complete_inbound_message(
                    s_conn,
                    inbound_message_id=inbound_message_id,
                    partner_account_id=partner_account_id,
                    processed_state="rejected",
                    reason_codes=result.reason_codes,
                )
            return InboundProcessResult(result.status, result.reason_codes, inbound_message_id)

        if _test_defer_sf_completion:
            with self._sf.transaction() as s_conn:
                self._sf.complete_inbound_message(
                    s_conn,
                    inbound_message_id=inbound_message_id,
                    partner_account_id=partner_account_id,
                    processed_state="dynamics_applied_pending_sf",
                    reason_codes=["PENDING_SF_COMPLETION"],
                )
            return InboundProcessResult(
                "pending_completion",
                ["DYNAMICS_APPLIED_PENDING_SF"],
                inbound_message_id,
            )

        with self._sf.transaction() as s_conn:
            self._sf.complete_inbound_message(
                s_conn,
                inbound_message_id=inbound_message_id,
                partner_account_id=partner_account_id,
                processed_state="applied",
                reason_codes=result.reason_codes,
            )
            self._sf.record_integration_history(
                s_conn,
                direction="salesforce_to_dynamics",
                correlation_id=case.get("correlation_id", "CORR-UNKNOWN") if case else "CORR-UNKNOWN",
                external_reference=inbound_message_id,
                operation=message_type,
                status="success",
                detail=fields,
            )
            conn = s_conn
            sf_case_id = case["sf_case_id"] if case else ""
            conn.execute(
                """
                INSERT INTO sf_case_activity__c(
                    activity_id, sf_case_id, activity_type, detail_json, message_sequence, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, datetime('now'))
                """,
                (
                    f"ACT-{uuid.uuid4().hex[:10].upper()}",
                    sf_case_id,
                    message_type,
                    json.dumps(fields, sort_keys=True),
                    message_sequence,
                ),
            )

        return InboundProcessResult(
            result.status,
            result.reason_codes,
            inbound_message_id,
            idempotent_replay=result.idempotent_replay,
        )

    def complete_inbound_sf_delivery(
        self,
        *,
        partner_account_id: str,
        external_case_id: str,
        inbound_message_id: str,
        message_type: str,
        fields: dict[str, Any],
        message_sequence: int,
    ) -> InboundProcessResult:
        """Recover Salesforce-side completion after Dynamics snapshot succeeded."""
        case = self._sf.get_case_by_external_id(external_case_id)
        correlation = case.get("correlation_id", "CORR-UNKNOWN") if case else "CORR-UNKNOWN"
        with self._sf._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM sf_inbound_message
                WHERE partner_account_id = ? AND inbound_message_id = ?
                """,
                (partner_account_id, inbound_message_id),
            ).fetchone()
        if row and row["processed_state"] == "applied":
            return InboundProcessResult(
                "success",
                ["IDEMPOTENT_INBOUND_COMPLETION"],
                inbound_message_id,
                idempotent_replay=True,
            )
        if not row or row["processed_state"] not in ("dynamics_applied_pending_sf", "received"):
            return InboundProcessResult("failed", ["INBOUND_COMPLETION_NOT_PENDING"], inbound_message_id)

        with self._sf.transaction() as s_conn:
            self._sf.complete_inbound_message(
                s_conn,
                inbound_message_id=inbound_message_id,
                partner_account_id=partner_account_id,
                processed_state="applied",
                reason_codes=["INBOUND_RECOVERY_COMPLETE"],
            )
            self._sf.record_integration_history(
                s_conn,
                direction="salesforce_to_dynamics",
                correlation_id=correlation,
                external_reference=inbound_message_id,
                operation=message_type,
                status="success",
                detail=fields,
            )
            if case:
                s_conn.execute(
                    """
                    INSERT OR IGNORE INTO sf_case_activity__c(
                        activity_id, sf_case_id, activity_type, detail_json, message_sequence, created_at_utc
                    ) VALUES (?, ?, ?, ?, ?, datetime('now'))
                    """,
                    (
                        f"ACT-{uuid.uuid4().hex[:10].upper()}",
                        case["sf_case_id"],
                        message_type,
                        json.dumps(fields, sort_keys=True),
                        message_sequence,
                    ),
                )
        return InboundProcessResult("success", ["INBOUND_RECOVERY_COMPLETE"], inbound_message_id)