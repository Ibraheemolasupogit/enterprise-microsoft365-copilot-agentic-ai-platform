"""Consume Dynamics d365_outbound_event records and persist Salesforce-side cases."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Callable

from dynamics365.store.database import DynamicsDatabase
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.contracts.validation import SalesforceContractValidator
from salesforce.mapping import DynamicsToSalesforceMapper
from salesforce.provider.interface import SalesforceProvider
from salesforce.reliability import RetryPolicy, classify_outbound_failure
from salesforce.reliability_store import IntegrationReliabilityStore
from salesforce.store.database import SalesforceDatabase


@dataclass
class OutboundProcessResult:
    event_id: str
    status: str
    reason_codes: list[str]
    sf_case_id: str | None = None
    idempotent_replay: bool = False
    correlation_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "status": self.status,
            "reason_codes": self.reason_codes,
            "sf_case_id": self.sf_case_id,
            "idempotent_replay": self.idempotent_replay,
            "correlation_id": self.correlation_id,
        }


class DynamicsToSalesforceOutboundProcessor:
    def __init__(
        self,
        dynamics_db: DynamicsDatabase,
        salesforce_db: SalesforceDatabase,
        provider: SalesforceProvider,
        *,
        clock: Callable[[], float] | None = None,
        retry_policy: RetryPolicy | None = None,
    ) -> None:
        self._dynamics = dynamics_db
        self._sf = salesforce_db
        self._provider = provider
        self._validator = SalesforceContractValidator()
        self._mapper = DynamicsToSalesforceMapper()
        self._authz = SalesforceAuthorizationEngine()
        self._clock = clock or time.time
        self._reliability = IntegrationReliabilityStore(
            salesforce_db,
            clock=self._clock,
            policy=retry_policy or RetryPolicy(),
        )

    def process_pending(
        self,
        *,
        initiating_user_employee_id: str = "STAFF-SYN-00005",
        defer_dynamics_ack: bool = False,
    ) -> list[OutboundProcessResult]:
        return [
            self.process_event(
                row,
                initiating_user_employee_id=initiating_user_employee_id,
                defer_dynamics_ack=defer_dynamics_ack,
            )
            for row in self._dynamics.list_unacknowledged_outbound_events()
        ]

    def process_event(
        self,
        event_row: dict[str, Any],
        *,
        initiating_user_employee_id: str = "STAFF-SYN-00005",
        defer_dynamics_ack: bool = False,
        skip_backoff_gate: bool = False,
    ) -> OutboundProcessResult:
        event_id = event_row["event_id"]
        correlation_id = event_row["correlation_id"]
        payload = json.loads(event_row["payload_json"])

        identity = self._authz.authorize_integration_identity(
            role_logical_name="sf_integration_service",
            operation="outbound_map",
            initiating_user_employee_id=initiating_user_employee_id,
            connector_identity=True,
        )
        if not identity.permitted:
            return OutboundProcessResult(event_id, "denied", identity.reason_codes, correlation_id=correlation_id)

        if not skip_backoff_gate:
            gate = self._reliability.pre_attempt_check(event_id)
            if not gate.attempt_now:
                return OutboundProcessResult(
                    event_id,
                    gate.status,
                    gate.reason_codes,
                    correlation_id=correlation_id,
                )

        contract = self._validator.validate_outbound_event(payload)
        if not contract.valid:
            self._reliability.record_permanent_failure(
                source_reference=event_id,
                direction="outbound",
                correlation_id=correlation_id,
                failure_class="CONTRACT_VALIDATION",
                reason_codes=contract.reason_codes,
            )
            return OutboundProcessResult(
                event_id,
                "quarantined",
                ["QUARANTINED_PERMANENT", *contract.reason_codes],
                correlation_id=correlation_id,
            )

        case_id = str(payload.get("case_id", ""))
        d365_case = self._dynamics.get_case(case_id) if case_id else None
        mapped = self._mapper.map_outbound_event(event_payload=payload, d365_case=d365_case)
        if mapped.status != "success" or not mapped.payload:
            self._reliability.record_permanent_failure(
                source_reference=event_id,
                direction="outbound",
                correlation_id=correlation_id,
                failure_class="MAPPING_VALIDATION",
                reason_codes=mapped.reason_codes,
            )
            return OutboundProcessResult(
                event_id,
                "quarantined",
                ["QUARANTINED_PERMANENT", *mapped.reason_codes],
                correlation_id=correlation_id,
            )

        idempotency_key = f"OUT-{correlation_id}-{case_id}"
        existing = self._dynamics.get_outbound_consumption(event_id)
        if existing and existing.get("state") == "acknowledged":
            return OutboundProcessResult(
                event_id,
                "success",
                ["IDEMPOTENT_ACKNOWLEDGED"],
                sf_case_id=existing.get("sf_case_id"),
                idempotent_replay=True,
                correlation_id=correlation_id,
            )

        sf_case_id = existing.get("sf_case_id") if existing else None
        if not sf_case_id:
            sf_existing = self._sf.get_case_by_external_id(case_id)
            if sf_existing:
                sf_case_id = sf_existing["sf_case_id"]
            else:
                upsert = self._provider.upsert_case_by_external_id(mapped.payload)
                if upsert.status != "success" or not upsert.sf_case_id:
                    kind = classify_outbound_failure(upsert.reason_codes)
                    if kind == "transient":
                        decision = self._reliability.record_transient_failure(
                            source_reference=event_id,
                            direction="outbound",
                            correlation_id=correlation_id,
                            failure_class="SF_UPSERT_FAILED",
                            reason_codes=upsert.reason_codes,
                        )
                        return OutboundProcessResult(
                            event_id,
                            decision.status,
                            decision.reason_codes,
                            correlation_id=correlation_id,
                        )
                    self._reliability.record_permanent_failure(
                        source_reference=event_id,
                        direction="outbound",
                        correlation_id=correlation_id,
                        failure_class="SF_UPSERT_FAILED",
                        reason_codes=upsert.reason_codes,
                    )
                    return OutboundProcessResult(
                        event_id,
                        "quarantined",
                        ["QUARANTINED_PERMANENT", *upsert.reason_codes],
                        correlation_id=correlation_id,
                    )
                sf_case_id = upsert.sf_case_id

            with self._sf.transaction() as s_conn:
                self._sf.claim_outbox_consumption(
                    s_conn,
                    d365_outbound_event_id=event_id,
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                )
                self._sf.mark_outbox_sf_persisted(
                    s_conn,
                    d365_outbound_event_id=event_id,
                    sf_case_id=str(sf_case_id),
                )
                self._sf.record_integration_history(
                    s_conn,
                    direction="dynamics_to_salesforce",
                    correlation_id=correlation_id,
                    external_reference=event_id,
                    operation="case_upsert",
                    status="success",
                    detail={"sf_case_id": sf_case_id, "external_case_id": case_id},
                )

        with self._dynamics.transaction() as d_conn:
            self._dynamics.claim_outbound_consumption(
                d_conn,
                outbound_event_id=event_id,
                correlation_id=correlation_id,
                d365_case_id=case_id,
                idempotency_key=idempotency_key,
            )
            self._dynamics.mark_outbound_sf_persisted(
                d_conn,
                outbound_event_id=event_id,
                sf_case_id=str(sf_case_id),
            )
            if not defer_dynamics_ack:
                self._dynamics.mark_outbound_acknowledged(d_conn, outbound_event_id=event_id)

        self._reliability.clear_success(event_id)

        if defer_dynamics_ack:
            return OutboundProcessResult(
                event_id,
                "pending_ack",
                ["SF_PERSISTED_AWAITING_DYNAMICS_ACK"],
                sf_case_id=str(sf_case_id),
                correlation_id=correlation_id,
            )

        with self._sf.transaction() as s_conn:
            self._sf.mark_outbox_dynamics_ack(s_conn, d365_outbound_event_id=event_id)

        return OutboundProcessResult(
            event_id,
            "success",
            ["SYNC_COMPLETE"],
            sf_case_id=str(sf_case_id),
            correlation_id=correlation_id,
        )

    def complete_deferred_acknowledgement(self, event_id: str) -> OutboundProcessResult:
        consumption = self._dynamics.get_outbound_consumption(event_id)
        if not consumption or consumption.get("state") not in ("sf_persisted", "processing"):
            return OutboundProcessResult(event_id, "failed", ["NO_DEFERRED_SF_PERSISTENCE"])
        sf_case_id = consumption.get("sf_case_id")
        with self._dynamics.transaction() as d_conn:
            self._dynamics.mark_outbound_acknowledged(d_conn, outbound_event_id=event_id)
        with self._sf.transaction() as s_conn:
            self._sf.mark_outbox_dynamics_ack(s_conn, d365_outbound_event_id=event_id)
        return OutboundProcessResult(
            event_id,
            "success",
            ["DEFERRED_ACK_COMPLETE"],
            sf_case_id=sf_case_id,
            correlation_id=consumption.get("correlation_id"),
        )