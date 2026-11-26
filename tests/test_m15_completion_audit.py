"""M15 completion audit — data protection, integration integrity, authority boundaries."""

from __future__ import annotations

import concurrent.futures
import json
import re
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.partner_inbound import PartnerInboundService
from dynamics365.store.database import DynamicsDatabase
from salesforce.authorization import SalesforceAuthorizationEngine
from salesforce.integration.inbound_processor import SalesforceToDynamicsInboundProcessor
from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
from salesforce.mapping import DynamicsToSalesforceMapper
from salesforce.provider.sqlite_provider import SqliteSalesforceProvider
from salesforce.reconciliation import build_reconciliation_report
from salesforce.scenario_b import SalesforceScenarioB
from salesforce.scenario_g import SalesforceScenarioG
from salesforce.store.database import SalesforceDatabase

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"
FIXTURES = REPO / "salesforce" / "data" / "seed_fixtures.json"


def _seed_sf(sf_path: Path) -> SalesforceDatabase:
    db = SalesforceDatabase(sf_path)
    db.reset()
    db.seed_from_fixtures(json.loads(FIXTURES.read_text(encoding="utf-8")))
    return db


def _emit_outbound(d365_db: DynamicsDatabase, *, case_id: str, correlation: str) -> tuple[str, dict]:
    writer = M15OutboundEventWriter(d365_db)
    eid = writer.emit_case_sync(
        M15SalesforceCaseSyncEvent(
            case_id=case_id,
            correlation_id=correlation,
            title="Audit sync",
            status="active",
            device_id="DEV-SYN-00007",
            requester_employee_id="STAFF-SYN-00007",
        )
    )
    with d365_db._connect() as conn:
        row = conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone()
    return eid, dict(row)


class M15AuditBaselineTests(unittest.TestCase):
    def test_m2_gate_and_m4_checksum_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)

    def test_risk_identifiers_unique_including_r24(self) -> None:
        text = (REPO / "docs/governance/risk-register.md").read_text(encoding="utf-8")
        active_section = text.split("## Risk review cadence")[0]
        ids = re.findall(r"^\|\s*(R-\d+)\s*\|", active_section, re.MULTILINE)
        self.assertIn("R-24", ids)
        self.assertEqual(len(ids), len(set(ids)), f"duplicate active risk ids: {ids}")


class M15DataProtectionAuditTests(unittest.TestCase):
    def test_outbound_payload_keys_allowlisted_only(self) -> None:
        mapper = DynamicsToSalesforceMapper()
        result = mapper.map_outbound_event(
            event_payload={
                "case_id": "CASE-ALLOW",
                "correlation_id": "CORR-ALLOW",
                "title": "Allowlist drill",
                "status": "active",
                "requester_employee_id": "STAFF-SYN-00007",
            },
            d365_case={"priority": "high"},
        )
        self.assertEqual(result.status, "success")
        assert result.payload
        allowlist = set(SalesforceAuthorizationEngine()._outbound_allowlist)
        self.assertTrue(set(result.payload.keys()).issubset(allowlist))
        self.assertNotIn("requester_employee_id", result.payload)

    def test_sensitive_financial_and_hr_fields_blocked_on_outbound(self) -> None:
        mapper = DynamicsToSalesforceMapper()
        for extra in (
            {"employee_email": "leak@example"},
            {"employee_salary": 99999},
            {"clinical_record": "SYN-PATIENT-001"},
            {"procurement_amount": 50000},
            {"budget_commit": True},
        ):
            payload = {
                "case_id": "CASE-LEAK",
                "correlation_id": "CORR-LEAK",
                "title": "Leak",
                "status": "active",
                "requester_employee_id": "STAFF-SYN-00007",
                **extra,
            }
            result = mapper.map_outbound_event(event_payload=payload, d365_case=None)
            self.assertEqual(result.status, "failed", extra)
            self.assertIn("SENSITIVE_FIELD_LEAKAGE_BLOCKED", result.reason_codes)

    def test_cross_account_inbound_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            case_svc = CustomerServiceCaseService(d365)
            created = case_svc.create_case_from_m13(
                source_event_id="EVT-CROSS",
                title="Cross account",
                category="general",
                device_id=None,
                requester_employee_id="STAFF-SYN-00007",
                owner_employee_id="STAFF-SYN-00007",
                business_unit_id="BU-SYN-CLINICAL",
                correlation_id="CORR-CROSS",
                actor_role="d365_integration",
                actor_employee_id="STAFF-SYN-00005",
                actor_business_unit_id="BU-SYN-IT",
            )
            assert created.case_id
            fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
            processor = DynamicsToSalesforceOutboundProcessor(
                d365, sf, SqliteSalesforceProvider(sf)
            )
            eid, event_row = _emit_outbound(d365, case_id=created.case_id, correlation="CORR-CROSS")
            processor.process_event(event_row)
            inbound = SalesforceToDynamicsInboundProcessor(d365, sf)
            wrong = inbound.apply_partner_message(
                partner_account_id="SF-ACC-SYN-999",
                external_case_id=created.case_id,
                inbound_message_id="MSG-CROSS-1",
                message_sequence=1,
                message_type="partner_acknowledgement",
                fields={"partner_status": "Acknowledged"},
            )
            self.assertEqual(wrong.status, "failed")
            self.assertIn("CROSS_ACCOUNT_DENIED", wrong.reason_codes)
            del eid, fixtures

    def test_unauthorized_inbound_field_update_denied(self) -> None:
        authz = SalesforceAuthorizationEngine()
        decision = authz.authorize_inbound_payload(
            role_logical_name="partner_field_engineer",
            partner_account_id="SF-ACC-SYN-001",
            payload={"internal_case_status": "closed"},
        )
        self.assertFalse(decision.permitted)
        self.assertIn("DENIED_INBOUND_FIELD", decision.reason_codes)

    def test_idempotent_outbound_still_requires_integration_identity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            case_id = f"CASE-{uuid.uuid4().hex[:8]}"
            eid, event_row = _emit_outbound(d365, case_id=case_id, correlation="CORR-IDEM-AUTH")
            processor = DynamicsToSalesforceOutboundProcessor(
                d365, sf, SqliteSalesforceProvider(sf)
            )
            first = processor.process_event(event_row, initiating_user_employee_id="STAFF-SYN-00005")
            self.assertEqual(first.status, "success")
            denied = processor.process_event(event_row, initiating_user_employee_id="")
            self.assertEqual(denied.status, "denied")
            self.assertIn("CONNECTOR_REQUIRES_INITIATING_USER", denied.reason_codes)


class M15IntegrationIntegrityAuditTests(unittest.TestCase):
    def test_concurrent_outbound_single_sf_case(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            sf_path = Path(tmp) / "sf.db"
            d365 = DynamicsDatabase(d365_path)
            sf = _seed_sf(sf_path)
            case_id = f"CASE-CONC-{uuid.uuid4().hex[:6]}"
            _, event_row = _emit_outbound(d365, case_id=case_id, correlation="CORR-CONC-SF")

            def run_once() -> str:
                proc = DynamicsToSalesforceOutboundProcessor(
                    DynamicsDatabase(d365_path),
                    SalesforceDatabase(sf_path),
                    SqliteSalesforceProvider(SalesforceDatabase(sf_path)),
                )
                return proc.process_event(event_row).status

            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                statuses = list(pool.map(lambda _: run_once(), range(2)))

            self.assertTrue(any(s == "success" for s in statuses))
            self.assertEqual(sf.count_rows("sf_case"), 1)

    def test_sf_persisted_before_dynamics_ack_restart_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365_path = Path(tmp) / "d365.db"
            sf_path = Path(tmp) / "sf.db"
            d365 = DynamicsDatabase(d365_path)
            sf = _seed_sf(sf_path)
            case_id = f"CASE-RESTART-{uuid.uuid4().hex[:6]}"
            eid, event_row = _emit_outbound(d365, case_id=case_id, correlation="CORR-RESTART")

            first_proc = DynamicsToSalesforceOutboundProcessor(d365, sf, SqliteSalesforceProvider(sf))
            pending = first_proc.process_event(event_row, defer_dynamics_ack=True)
            self.assertEqual(pending.status, "pending_ack")
            self.assertEqual(d365.get_outbound_consumption(eid)["state"], "sf_persisted")

            restart_proc = DynamicsToSalesforceOutboundProcessor(
                DynamicsDatabase(d365_path),
                SalesforceDatabase(sf_path),
                SqliteSalesforceProvider(SalesforceDatabase(sf_path)),
            )
            recovered = restart_proc.complete_deferred_acknowledgement(eid)
            self.assertEqual(recovered.status, "success")
            self.assertEqual(d365.get_outbound_consumption(eid)["state"], "acknowledged")
            self.assertEqual(sf.count_rows("sf_case"), 1)


class M15OrderingAndReconciliationAuditTests(unittest.TestCase):
    def test_stale_and_out_of_order_partner_updates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            case_svc = CustomerServiceCaseService(d365)
            created = case_svc.create_case_from_m13(
                source_event_id="EVT-ORDER",
                title="Ordering",
                category="general",
                device_id=None,
                requester_employee_id="STAFF-SYN-00007",
                owner_employee_id="STAFF-SYN-00007",
                business_unit_id="BU-SYN-CLINICAL",
                correlation_id="CORR-ORDER",
                actor_role="d365_integration",
                actor_employee_id="STAFF-SYN-00005",
                actor_business_unit_id="BU-SYN-IT",
            )
            assert created.case_id
            fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
            inbound = SalesforceToDynamicsInboundProcessor(d365, sf)
            eid, event_row = _emit_outbound(
                d365, case_id=created.case_id, correlation="CORR-ORDER"
            )
            DynamicsToSalesforceOutboundProcessor(
                d365, sf, SqliteSalesforceProvider(sf)
            ).process_event(event_row)

            newer = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-ORDER-2",
                message_sequence=2,
                message_type="service_progress",
                fields={"maintenance_progress": "Newer state"},
            )
            stale = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-ORDER-1",
                message_sequence=1,
                message_type="service_progress",
                fields={"maintenance_progress": "Older state must not win"},
            )
            dup = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-ORDER-2",
                message_sequence=2,
                message_type="service_progress",
                fields={"maintenance_progress": "Newer state"},
            )
            snapshot = d365.get_partner_snapshot(created.case_id)

            self.assertEqual(newer.status, "success")
            self.assertEqual(stale.status, "failed")
            self.assertIn("STALE_OR_OUT_OF_ORDER", stale.reason_codes)
            self.assertTrue(dup.idempotent_replay)
            self.assertEqual(snapshot["maintenance_progress"], "Newer state")
            report = build_reconciliation_report(
                dynamics_db=d365,
                salesforce_db=sf,
                correlation_id="CORR-ORDER",
                d365_case_id=created.case_id,
            )
            self.assertIsNotNone(report["partner_field_snapshot"])
            self.assertGreaterEqual(len(report["salesforce_integration_history"]), 1)
            del eid


class M15BusinessAuthorityAuditTests(unittest.TestCase):
    def test_partner_cannot_mutate_finance_or_close_internal_case(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            case_id = f"CASE-CLOSED-{uuid.uuid4().hex[:6]}"
            with d365.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO d365_case(
                        case_id, title, category, device_id,
                        requester_employee_id, owner_employee_id, business_unit_id,
                        queue_id, status, priority, correlation_id, source_event_id,
                        created_at_utc, row_version
                    ) VALUES (?, 'Closed audit', 'general', NULL, ?, ?, ?, 'QUEUE-SYN', 'closed', 'normal',
                              'CORR-CLOSED', 'EVT-CLOSED', datetime('now'), 1)
                    """,
                    (
                        case_id,
                        "STAFF-SYN-00007",
                        "STAFF-SYN-00007",
                        "BU-SYN-CLINICAL",
                    ),
                )
            partner = PartnerInboundService(d365)
            denied_status = partner.apply_partner_update(
                case_id=case_id,
                partner_account_id="SF-ACC-SYN-001",
                inbound_message_id="MSG-CLOSE-1",
                message_sequence=1,
                fields={"internal_case_status": "reopened"},
            )
            finance = partner.apply_partner_update(
                case_id=case_id,
                partner_account_id="SF-ACC-SYN-001",
                inbound_message_id="MSG-FIN-1",
                message_sequence=2,
                fields={"budget_commit": 1000},
            )
            self.assertEqual(denied_status.status, "failed")
            self.assertIn("CLOSED_CASE_INTERNAL_STATUS_DENIED", denied_status.reason_codes)
            self.assertEqual(finance.status, "failed")
            self.assertIn("FINANCE_FIELD_DENIED", finance.reason_codes)
            case = d365.get_case(case_id)
            assert case
            self.assertEqual(case["status"], "closed")

    def test_scenario_b_preserves_m14_closed_case_semantics(self) -> None:
        payload = SalesforceScenarioB().run()
        self.assertTrue(payload.get("passed"), payload)
        self.assertTrue(payload.get("m14_path_m15_event_ids", [None, None])[0])
        scen_path = REPO / "dynamics365" / "output" / "scenario_b_dynamics365_operations.json"
        m14 = json.loads(scen_path.read_text(encoding="utf-8"))
        self.assertEqual(m14["path_a_stock_available"]["case_status"], "closed")
        self.assertEqual(m14["path_b_procurement"]["case_status"], "closed")

    def test_scenario_g_active_partner_workflow(self) -> None:
        payload = SalesforceScenarioG().run()
        self.assertTrue(payload.get("passed"), payload)
        self.assertIn("partner_messages", payload)
        self.assertEqual(payload["reconciliation_snapshot"]["message_sequence"], 2)


class M15RepositoryHygieneAuditTests(unittest.TestCase):
    def test_runtime_databases_not_tracked(self) -> None:
        tracked = subprocess.check_output(
            ["git", "ls-files", "*/runtime/*.db"],
            cwd=REPO,
            text=True,
        ).strip()
        self.assertEqual(tracked, "")
        for pattern in (
            "dynamics365/runtime/dynamics_store.db",
            "salesforce/runtime/salesforce_store.db",
            "power_platform/runtime/workflow_store.db",
        ):
            ignored = subprocess.run(
                ["git", "check-ignore", "-q", pattern],
                cwd=REPO,
            )
            self.assertEqual(ignored.returncode, 0, f"{pattern} should be gitignored")

    def test_schemas_reconstruct_isolated_stores(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sf = SalesforceDatabase(Path(tmp) / "sf.db")
            sf.reset()
            sf.seed_from_fixtures(json.loads(FIXTURES.read_text(encoding="utf-8")))
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            d365.reset()
            self.assertEqual(sf.count_rows("sf_account"), 1)
            self.assertEqual(d365.count_rows("d365_outbound_consumption"), 0)