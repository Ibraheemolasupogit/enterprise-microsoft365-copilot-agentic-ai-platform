"""M15 Salesforce interoperability — contracts, mapping, authorisation, scenarios."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.store.database import DynamicsDatabase
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.contracts.validation import SalesforceContractValidator
from salesforce.mapping import DynamicsToSalesforceMapper
from salesforce.paths import REPO_ROOT
from salesforce.provider.live_connector import LiveSalesforceConnector
from salesforce.scenario_b import SalesforceScenarioB
from salesforce.scenario_g import SalesforceScenarioG
from salesforce.store.database import SalesforceDatabase

MANIFEST = REPO_ROOT / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


class M15BaselineRegressionTests(unittest.TestCase):
    def test_m2_gate_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertFalse(report["copilot_readiness"]["readiness_gate_passed"])

    def test_m4_checksum_unchanged(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)


class M15ContractTests(unittest.TestCase):
    def test_outbound_event_validation(self) -> None:
        validator = SalesforceContractValidator()
        good = {
            "case_id": "CASE-1",
            "correlation_id": "CORR-1",
            "title": "Test",
            "status": "active",
            "requester_employee_id": "STAFF-SYN-00007",
            "integration_target": "salesforce_service_cloud",
        }
        self.assertTrue(validator.validate_outbound_event(good).valid)

    def test_sensitive_outbound_mapping_blocked(self) -> None:
        mapper = DynamicsToSalesforceMapper()
        result = mapper.map_outbound_event(
            event_payload={
                "case_id": "CASE-1",
                "correlation_id": "CORR-1",
                "title": "Leak test",
                "status": "active",
                "requester_employee_id": "STAFF-SYN-00007",
                "employee_email": "secret@example",
            },
            d365_case=None,
        )
        self.assertEqual(result.status, "failed")
        self.assertIn("SENSITIVE_FIELD_LEAKAGE_BLOCKED", result.reason_codes)


class M15AuthorizationTests(unittest.TestCase):
    def test_unauthorized_partner_denied(self) -> None:
        authz = SalesforceAuthorizationEngine()
        decision = authz.authorize_inbound_payload(
            role_logical_name="unauthorized_partner",
            partner_account_id="SF-ACC-SYN-999",
            payload={"maintenance_progress": "Blocked"},
        )
        self.assertFalse(decision.permitted)

    def test_live_connector_blocked(self) -> None:
        live = LiveSalesforceConnector()
        result = live.upsert_case_by_external_id({})
        self.assertEqual(result.status, "blocked")


class M15PersistenceTests(unittest.TestCase):
    def test_clean_checkout_db_init(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "salesforce_store.db"
            db = SalesforceDatabase(path)
            db.reset()
            fixtures = json.loads((REPO_ROOT / "salesforce" / "data" / "seed_fixtures.json").read_text(encoding="utf-8"))
            db.seed_from_fixtures(fixtures)
            self.assertEqual(db.count_rows("sf_account"), 1)


class M15ScenarioTests(unittest.TestCase):
    def test_scenario_g_passes(self) -> None:
        payload = SalesforceScenarioG().run()
        self.assertTrue(payload.get("passed"), payload)

    def test_scenario_b_passes(self) -> None:
        payload = SalesforceScenarioB().run()
        self.assertTrue(payload.get("passed"), payload)


class M15AckFailureTests(unittest.TestCase):
    def test_deferred_acknowledgement(self) -> None:
        from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
        from salesforce.provider.sqlite_provider import SqliteSalesforceProvider

        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            sf_path = Path(tmp) / "sf.db"
            d365_db = DynamicsDatabase(d365_path)
            d365_db.reset()
            sf_db = SalesforceDatabase(sf_path)
            sf_db.reset()
            sf_db.seed_from_fixtures(
                json.loads((REPO_ROOT / "salesforce" / "data" / "seed_fixtures.json").read_text(encoding="utf-8"))
            )
            writer = M15OutboundEventWriter(d365_db)
            eid = writer.emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id="CASE-ACK-1",
                    correlation_id="CORR-ACK-1",
                    title="Ack failure drill",
                    status="active",
                    device_id="DEV-SYN-00007",
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365_db._connect() as conn:
                event_row = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            processor = DynamicsToSalesforceOutboundProcessor(
                d365_db, sf_db, SqliteSalesforceProvider(sf_db)
            )
            pending = processor.process_event(event_row, defer_dynamics_ack=True)
            self.assertEqual(pending.status, "pending_ack")
            complete = processor.complete_deferred_acknowledgement(eid)
            self.assertEqual(complete.status, "success")
            self.assertEqual(d365_db.get_outbound_consumption(eid)["state"], "acknowledged")