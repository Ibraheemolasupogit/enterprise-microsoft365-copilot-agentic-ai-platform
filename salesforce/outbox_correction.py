"""Controlled correction of failed outbound payloads before authorised redrive."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Callable

from dynamics365.store.database import DynamicsDatabase
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.contracts.validation import SalesforceContractValidator
from salesforce.reconciliation import redrive_outbound_event
from salesforce.provider.interface import SalesforceProvider
from salesforce.store.database import SalesforceDatabase
from security_assurance.audit_contract import SecurityAuditEvent, sanitise_mapping


PERMITTED_CORRECTION_FIELDS = frozenset(
    {
        "integration_target",
        "title",
        "status",
        "partner_visibility",
    }
)


@dataclass
class OutboxCorrectionResult:
    status: str
    reason_codes: list[str]
    event_id: str
    original_fingerprint: str | None = None
    corrected_fingerprint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason_codes": self.reason_codes,
            "event_id": self.event_id,
            "original_fingerprint": self.original_fingerprint,
            "corrected_fingerprint": self.corrected_fingerprint,
        }


def _fingerprint(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def correct_outbound_payload(
    *,
    dynamics_db: DynamicsDatabase,
    salesforce_db: SalesforceDatabase,
    event_id: str,
    permitted_field_updates: dict[str, Any],
    actor_role: str,
    actor_employee_id: str,
    justification: str,
    approval_reference: str | None = None,
) -> OutboxCorrectionResult:
    """Apply allowlisted field corrections with audit — does not bypass authorization on redrive."""
    authz = SalesforceAuthorizationEngine()
    recon = authz.authorize_reconciliation(
        role_logical_name=actor_role,
        actor_employee_id=actor_employee_id,
        source_reference=event_id,
    )
    if not recon.permitted:
        return OutboxCorrectionResult("denied", recon.reason_codes, event_id)

    if not justification.strip():
        return OutboxCorrectionResult("denied", ["JUSTIFICATION_REQUIRED"], event_id)

    illegal = sorted(set(permitted_field_updates) - PERMITTED_CORRECTION_FIELDS)
    if illegal:
        return OutboxCorrectionResult("denied", ["CORRECTION_FIELD_NOT_ALLOWLISTED", *illegal], event_id)

    with dynamics_db._connect() as conn:
        row = conn.execute(
            "SELECT * FROM d365_outbound_event WHERE event_id = ?",
            (event_id,),
        ).fetchone()
    if row is None:
        return OutboxCorrectionResult("failed", ["EVENT_NOT_FOUND"], event_id)

    event_row = dict(row)
    payload = json.loads(event_row["payload_json"])
    original_fp = _fingerprint(payload)
    corrected = {**payload, **permitted_field_updates}
    corrected_fp = _fingerprint(corrected)

    contract = SalesforceContractValidator().validate_outbound_event(corrected)
    if not contract.valid:
        return OutboxCorrectionResult("failed", ["CORRECTED_PAYLOAD_INVALID", *contract.reason_codes], event_id)

    with dynamics_db.transaction() as conn:
        conn.execute(
            "UPDATE d365_outbound_event SET payload_json = ? WHERE event_id = ?",
            (json.dumps(corrected, sort_keys=True), event_id),
        )
        conn.execute(
            """
            INSERT INTO d365_auditrecord(
                audit_id, entity_logical_name, record_id, actor_employee_id, operation, detail_json, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (
                f"AUD-CORR-{event_id[-12:].upper()}",
                "d365_outbound_event",
                event_id,
                actor_employee_id,
                "outbox_payload_correction",
                json.dumps(
                    sanitise_mapping(
                        {
                            "event_id": event_id,
                            "original_fingerprint": original_fp,
                            "corrected_fingerprint": corrected_fp,
                            "fields_updated": sorted(permitted_field_updates.keys()),
                            "justification": justification[:256],
                            "approval_reference": approval_reference,
                        }
                    ),
                    sort_keys=True,
                ),
            ),
        )

    _ = SecurityAuditEvent.create(
        correlation_id=str(event_row.get("correlation_id") or ""),
        actor_id=actor_employee_id,
        operation="outbox_payload_correction",
        authorization_outcome="permitted",
        approval_reference=approval_reference,
        policy_reference="M19-SF-OUTBOX-CORRECTION",
        detail={"event_id": event_id, "corrected_fingerprint": corrected_fp},
    )

    return OutboxCorrectionResult(
        "corrected",
        ["OUTBOX_CORRECTION_APPLIED"],
        event_id,
        original_fingerprint=original_fp,
        corrected_fingerprint=corrected_fp,
    )


def correct_and_redrive(
    *,
    dynamics_db: DynamicsDatabase,
    salesforce_db: SalesforceDatabase,
    provider: SalesforceProvider,
    event_id: str,
    permitted_field_updates: dict[str, Any],
    actor_role: str,
    actor_employee_id: str,
    justification: str,
    clock: Callable[[], float] | None = None,
) -> dict[str, Any]:
    correction = correct_outbound_payload(
        dynamics_db=dynamics_db,
        salesforce_db=salesforce_db,
        event_id=event_id,
        permitted_field_updates=permitted_field_updates,
        actor_role=actor_role,
        actor_employee_id=actor_employee_id,
        justification=justification,
    )
    if correction.status != "corrected":
        return {"correction": correction.to_dict(), "redrive": None}
    redrive = redrive_outbound_event(
        dynamics_db=dynamics_db,
        salesforce_db=salesforce_db,
        provider=provider,
        event_id=event_id,
        actor_role=actor_role,
        actor_employee_id=actor_employee_id,
        clock=clock,
    )
    return {"correction": correction.to_dict(), "redrive": redrive.to_dict()}