"""Scenario B — extend M14 with governed Dynamics-to-Salesforce synchronisation."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.scenario_b import DynamicsScenarioB
from dynamics365.store.database import DynamicsDatabase

from salesforce.integration.inbound_processor import SalesforceToDynamicsInboundProcessor
from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
from salesforce.paths import FIXTURES
from salesforce.provider.sqlite_provider import SqliteSalesforceProvider
from salesforce.store.database import SalesforceDatabase


class SalesforceScenarioB:
    SCENARIO_KEY = "SCEN-B-laptop-lifecycle-sf"

    def run(self) -> dict[str, Any]:
        d365_result = DynamicsScenarioB().run()
        if not d365_result.get("passed"):
            return {
                "scenario_key": self.SCENARIO_KEY,
                "passed": False,
                "failure_reason": "M14_SCENARIO_B_FAILED",
                "m14": d365_result,
            }

        from dynamics365.paths import DYNAMICS_DB

        case_id = d365_result["correlation_links"]["m14_case_id"]
        correlation_id = d365_result.get("correlation_id", "CORR-SCEN-B-SYN")
        d365_db = DynamicsDatabase(DYNAMICS_DB)
        case = d365_db.get_case(case_id)
        if not case:
            return {"scenario_key": self.SCENARIO_KEY, "passed": False, "failure_reason": "CASE_NOT_FOUND"}

        m15_writer = M15OutboundEventWriter(d365_db)
        outbound_event_id = m15_writer.emit_case_sync(
            M15SalesforceCaseSyncEvent(
                case_id=case_id,
                correlation_id=correlation_id,
                title=case["title"],
                status=case["status"],
                device_id=case.get("device_id"),
                requester_employee_id=case["requester_employee_id"],
            )
        )

        with tempfile.TemporaryDirectory() as tmp:
            sf_path = Path(tmp) / "sf.db"
            sf_db = SalesforceDatabase(sf_path)
            sf_db.reset()
            fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
            sf_db.seed_from_fixtures(fixtures)

            provider = SqliteSalesforceProvider(sf_db)
            processor = DynamicsToSalesforceOutboundProcessor(d365_db, sf_db, provider)
            event_row = next(
                (e for e in d365_db.list_unacknowledged_outbound_events() if e["event_id"] == outbound_event_id),
                None,
            )
            if not event_row:
                return {"scenario_key": self.SCENARIO_KEY, "passed": False, "failure_reason": "OUTBOUND_EVENT_MISSING"}
            sync = processor.process_event(event_row)

            inbound = SalesforceToDynamicsInboundProcessor(d365_db, sf_db)
            partner_update = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=case_id,
                inbound_message_id="MSG-SCEN-B-ACK-001",
                message_sequence=1,
                message_type="partner_acknowledgement",
                fields={
                    "partner_status": "Acknowledged",
                    "maintenance_progress": "Aligns with M14 field path A/B closure",
                },
            )
            reconciliation = d365_db.get_partner_snapshot(case_id)
            history = sf_db.list_integration_history(correlation_id)
            m14_m15_ids = [
                d365_result.get("path_a_stock_available", {}).get("m15_event_id"),
                d365_result.get("path_b_procurement", {}).get("m15_event_id"),
            ]

            passed = (
                sync.status == "success"
                and partner_update.status == "success"
                and reconciliation is not None
                and bool(m14_m15_ids[0] and m14_m15_ids[1])
                and d365_result.get("path_a_stock_available", {}).get("case_status") == "closed"
            )

            return {
                "scenario_key": self.SCENARIO_KEY,
                "synthetic": True,
                "milestone": "M15",
                "passed": passed,
                "correlation_id": correlation_id,
                "m14_correlation_links": d365_result.get("correlation_links"),
                "m14_path_m15_event_ids": m14_m15_ids,
                "m15_outbound_event_consumed": outbound_event_id,
                "outbound_sync": sync.to_dict(),
                "partner_inbound": partner_update.to_dict(),
                "reconciliation_snapshot": reconciliation,
                "integration_history_count": len(history),
                "live_salesforce_executed": False,
                "salesforce_record_persisted": True,
            }