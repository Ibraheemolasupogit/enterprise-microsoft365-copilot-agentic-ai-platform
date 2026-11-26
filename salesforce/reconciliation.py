"""Reconciliation reporting and authorised redrive for M15 integration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from dynamics365.store.database import DynamicsDatabase
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.contracts.validation import SalesforceContractValidator
from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
from salesforce.provider.interface import SalesforceProvider
from salesforce.reliability_store import IntegrationReliabilityStore
from salesforce.store.database import SalesforceDatabase


@dataclass
class RedriveResult:
    status: str
    reason_codes: list[str]
    event_id: str
    idempotent_replay: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "event_id": self.event_id,
            "idempotent_replay": self.idempotent_replay,
        }


def build_reconciliation_report(
    *,
    dynamics_db: DynamicsDatabase,
    salesforce_db: SalesforceDatabase,
    correlation_id: str,
    d365_case_id: str | None = None,
) -> dict[str, Any]:
    partner_snapshot = dynamics_db.get_partner_snapshot(d365_case_id) if d365_case_id else None
    return {
        "correlation_id": correlation_id,
        "synthetic": True,
        "partner_field_snapshot": partner_snapshot,
        "salesforce_integration_history": salesforce_db.list_integration_history(correlation_id),
        "live_salesforce_executed": False,
    }


def redrive_outbound_event(
    *,
    dynamics_db: DynamicsDatabase,
    salesforce_db: SalesforceDatabase,
    provider: SalesforceProvider,
    event_id: str,
    actor_role: str = "sf_reconciliation_operator",
    actor_employee_id: str = "STAFF-SYN-00002",
    initiating_user_employee_id: str = "STAFF-SYN-00005",
    clock: Callable[[], float] | None = None,
) -> RedriveResult:
    """Authorised recovery for quarantined or exhausted transient events."""
    import time

    authz = SalesforceAuthorizationEngine()
    recon = authz.authorize_reconciliation(
        role_logical_name=actor_role,
        actor_employee_id=actor_employee_id,
        source_reference=event_id,
    )
    if not recon.permitted:
        return RedriveResult("denied", recon.reason_codes, event_id)

    identity = authz.authorize_integration_identity(
        role_logical_name="sf_integration_service",
        operation="outbound_map",
        initiating_user_employee_id=initiating_user_employee_id,
        connector_identity=True,
    )
    if not identity.permitted:
        return RedriveResult("denied", identity.reason_codes, event_id)

    with dynamics_db._connect() as conn:
        row = conn.execute(
            "SELECT * FROM d365_outbound_event WHERE event_id = ?",
            (event_id,),
        ).fetchone()
    if row is None:
        return RedriveResult("failed", ["EVENT_NOT_FOUND"], event_id)
    event_row = dict(row)
    payload = json.loads(event_row["payload_json"])
    contract = SalesforceContractValidator().validate_outbound_event(payload)
    if not contract.valid:
        return RedriveResult("failed", ["REDRIVE_CONTRACT_INVALID", *contract.reason_codes], event_id)

    clk = clock or time.time
    reliability = IntegrationReliabilityStore(salesforce_db, clock=clk)
    consumption = dynamics_db.get_outbound_consumption(event_id)
    if consumption and consumption.get("state") == "acknowledged":
        reliability.record_reconciliation_audit(
            source_reference=event_id,
            correlation_id=event_row.get("correlation_id"),
            actor_role=actor_role,
            actor_employee_id=actor_employee_id,
            operation="redrive_outbound",
            outcome="idempotent_skip",
            reason_codes=["ALREADY_ACKNOWLEDGED"],
        )
        return RedriveResult("success", ["IDEMPOTENT_REDRIVE"], event_id, idempotent_replay=True)

    quarantine = salesforce_db.get_quarantine(event_id)
    if quarantine and not quarantine.get("cleared_at_utc"):
        cleared = reliability.clear_quarantine_for_redrive(event_id)
        if not cleared:
            return RedriveResult("failed", ["QUARANTINE_NOT_CLEARED"], event_id)

    retry_state = reliability.get_retry_state(event_id)
    if retry_state and retry_state.get("status") == "dead_letter":
        with salesforce_db.transaction() as conn:
            conn.execute(
                """
                UPDATE sf_integration_retry_state
                SET status = 'pending', attempt_count = 0, next_attempt_at_utc = NULL,
                    updated_at_utc = datetime('now')
                WHERE source_reference = ?
                """,
                (event_id,),
            )

    processor = DynamicsToSalesforceOutboundProcessor(
        dynamics_db,
        salesforce_db,
        provider,
        clock=clk,
    )
    outcome = processor.process_event(
        event_row,
        initiating_user_employee_id=initiating_user_employee_id,
        skip_backoff_gate=True,
    )
    audit_outcome = outcome.status
    reliability.record_reconciliation_audit(
        source_reference=event_id,
        correlation_id=event_row.get("correlation_id"),
        actor_role=actor_role,
        actor_employee_id=actor_employee_id,
        operation="redrive_outbound",
        outcome=audit_outcome,
        reason_codes=outcome.reason_codes,
    )
    if outcome.status == "success":
        return RedriveResult("success", outcome.reason_codes, event_id, idempotent_replay=outcome.idempotent_replay)
    return RedriveResult(outcome.status, outcome.reason_codes, event_id)