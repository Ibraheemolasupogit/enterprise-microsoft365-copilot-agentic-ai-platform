"""Scenario G — external partner coordination end-to-end."""

from __future__ import annotations

import json
import tempfile
import uuid
from pathlib import Path
from typing import Any

from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.paths import DATA_DIR as D365_DATA
from dynamics365.store.database import DynamicsDatabase

from salesforce.integration.inbound_processor import SalesforceToDynamicsInboundProcessor
from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
from salesforce.paths import FIXTURES
from salesforce.provider.sqlite_provider import SqliteSalesforceProvider
from salesforce.store.database import SalesforceDatabase


class SalesforceScenarioG:
    SCENARIO_KEY = "SCEN-G-partner-coordination"

    def run(self) -> dict[str, Any]:
        fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
        correlation_id = f"CORR-SCEN-G-{uuid.uuid4().hex[:8].upper()}"
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            sf_path = Path(tmp) / "sf.db"
            d365_db = DynamicsDatabase(d365_path)
            d365_db.reset()
            sf_db = SalesforceDatabase(sf_path)
            sf_db.reset()
            sf_db.seed_from_fixtures(fixtures)
            catalog = json.loads((D365_DATA / "inventory_catalog.json").read_text(encoding="utf-8"))
            budgets = json.loads((D365_DATA / "finance_budgets.json").read_text(encoding="utf-8"))
            d365_db.seed_inventory_from_catalog(catalog["items"])
            d365_db.seed_finance_budgets(budgets["budget_lines"])

            case_svc = CustomerServiceCaseService(d365_db)
            created = case_svc.create_case_from_m13(
                source_event_id=f"EVT-SG-{uuid.uuid4().hex[:8]}",
                title="Partner-maintained imaging workstation",
                category="endpoint_management",
                device_id="DEV-SYN-00007",
                requester_employee_id="STAFF-SYN-00007",
                owner_employee_id="STAFF-SYN-00007",
                business_unit_id="BU-SYN-CLINICAL",
                correlation_id=correlation_id,
                actor_role="d365_integration",
                actor_employee_id="STAFF-SYN-00005",
                actor_business_unit_id="BU-SYN-IT",
            )
            assert created.case_id
            m15 = M15OutboundEventWriter(d365_db)
            out_id = m15.emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id=created.case_id,
                    correlation_id=correlation_id,
                    title="Partner-maintained imaging workstation",
                    status="active",
                    device_id="DEV-SYN-00007",
                    requester_employee_id="STAFF-SYN-00007",
                )
            )

            provider = SqliteSalesforceProvider(sf_db)
            outbound = DynamicsToSalesforceOutboundProcessor(d365_db, sf_db, provider)
            with d365_db._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM d365_outbound_event WHERE event_id = ?",
                    (out_id,),
                ).fetchone()
                event_row = dict(row) if row else {}
            first = outbound.process_event(event_row, defer_dynamics_ack=True)
            retry = outbound.process_event(event_row)
            duplicate_outbound = outbound.process_event(event_row)

            inbound = SalesforceToDynamicsInboundProcessor(d365_db, sf_db)
            ack_msg = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-G-ACK",
                message_sequence=1,
                message_type="partner_acknowledgement",
                fields={"partner_status": "Accepted", "maintenance_progress": "Scheduled"},
            )
            dup = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-G-ACK",
                message_sequence=1,
                message_type="partner_acknowledgement",
                fields={"partner_status": "Accepted", "maintenance_progress": "Scheduled"},
            )
            progress = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-G-PROGRESS",
                message_sequence=2,
                message_type="service_progress",
                fields={
                    "maintenance_progress": "Parts ordered",
                    "parts_availability": "Backorder 2 days",
                    "estimated_completion_at_utc": "2026-11-28T18:00:00+00:00",
                },
            )
            denied = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-G-BAD-PARTNER",
                message_sequence=3,
                message_type="service_progress",
                fields={"maintenance_progress": "Blocked"},
                role_logical_name="unauthorized_partner",
            )
            finance_denied = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-G-FIN",
                message_sequence=4,
                message_type="malicious_update",
                fields={"finance_approval": True},
            )

            snapshot = d365_db.get_partner_snapshot(created.case_id)
            sf_cases = sf_db.count_rows("sf_case")
            dlq = sf_db.count_rows("sf_dead_letter")

            passed = (
                first.status == "pending_ack"
                and retry.status == "success"
                and duplicate_outbound.idempotent_replay
                and ack_msg.status == "success"
                and dup.idempotent_replay
                and progress.status == "success"
                and denied.status in ("denied", "failed")
                and finance_denied.status == "denied"
                and snapshot is not None
                and sf_cases == 1
                and dlq == 0
            )

            return {
                "scenario_key": self.SCENARIO_KEY,
                "synthetic": True,
                "milestone": "M15",
                "passed": passed,
                "correlation_id": correlation_id,
                "outbound_first_attempt": first.to_dict(),
                "outbound_retry": retry.to_dict(),
                "duplicate_outbound": duplicate_outbound.to_dict(),
                "partner_messages": {
                    "acknowledgement": ack_msg.to_dict(),
                    "duplicate": dup.to_dict(),
                    "progress": progress.to_dict(),
                    "unauthorized_partner": denied.to_dict(),
                    "finance_denied": finance_denied.to_dict(),
                },
                "reconciliation_snapshot": snapshot,
                "sf_case_count": sf_cases,
                "dead_letter_count": dlq,
                "live_salesforce_executed": False,
            }