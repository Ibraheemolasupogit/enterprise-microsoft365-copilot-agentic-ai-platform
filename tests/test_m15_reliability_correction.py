"""M15 integration-reliability correction — retry, quarantine, redrive, inbound recovery."""

from __future__ import annotations

import json
import tempfile
import unittest
import uuid
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from dynamics365.customer_service import CustomerServiceCaseService
from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
from dynamics365.store.database import DynamicsDatabase
from salesforce.integration.inbound_processor import SalesforceToDynamicsInboundProcessor
from salesforce.integration.outbound_processor import DynamicsToSalesforceOutboundProcessor
from salesforce.provider.sqlite_provider import SqliteSalesforceProvider
from salesforce.reconciliation import redrive_outbound_event
from salesforce.reliability import RetryPolicy, sanitise_failure_detail
from salesforce.reliability_store import IntegrationReliabilityStore
from salesforce.store.database import SalesforceDatabase

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"
FIXTURES = REPO / "salesforce" / "data" / "seed_fixtures.json"


class FakeClock:
    def __init__(self, start: float = 1_000_000.0) -> None:
        self._t = start

    def __call__(self) -> float:
        return self._t

    def advance(self, seconds: float) -> None:
        self._t += seconds


def _seed_sf(path: Path) -> SalesforceDatabase:
    db = SalesforceDatabase(path)
    db.reset()
    db.seed_from_fixtures(json.loads(FIXTURES.read_text(encoding="utf-8")))
    return db


class M15ReliabilityBaselineTests(unittest.TestCase):
    def test_programme_gates_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)


class M15RetryAndQuarantineTests(unittest.TestCase):
    def test_transient_failure_then_successful_retry(self) -> None:
        clock = FakeClock()
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            case_id = f"CASE-RETRY-{uuid.uuid4().hex[:6]}"
            writer = M15OutboundEventWriter(d365)
            eid = writer.emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id=case_id,
                    correlation_id="CORR-RETRY",
                    title="Retry",
                    status="active",
                    device_id="DEV-SYN-00007",
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365._connect() as conn:
                event_row = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            provider = SqliteSalesforceProvider(sf, transient_failures_before_success=1)
            processor = DynamicsToSalesforceOutboundProcessor(
                d365,
                sf,
                provider,
                clock=clock,
                retry_policy=RetryPolicy(max_attempts=3, base_backoff_seconds=2.0),
            )
            first = processor.process_event(event_row)
            self.assertEqual(first.status, "backoff")
            clock.advance(3)
            second = processor.process_event(event_row)
            self.assertEqual(second.status, "success")
            self.assertEqual(sf.count_rows("sf_case"), 1)

    def test_retry_exhaustion_dead_letter(self) -> None:
        clock = FakeClock()
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            case_id = f"CASE-DLQ-{uuid.uuid4().hex[:6]}"
            writer = M15OutboundEventWriter(d365)
            eid = writer.emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id=case_id,
                    correlation_id="CORR-DLQ",
                    title="DLQ",
                    status="active",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365._connect() as conn:
                event_row = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            provider = SqliteSalesforceProvider(sf, transient_failures_before_success=99)
            processor = DynamicsToSalesforceOutboundProcessor(
                d365,
                sf,
                provider,
                clock=clock,
                retry_policy=RetryPolicy(max_attempts=3, base_backoff_seconds=1.0),
            )
            for _ in range(3):
                processor.process_event(event_row, skip_backoff_gate=True)
            fourth = processor.process_event(event_row)
            self.assertEqual(fourth.status, "dead_letter")
            self.assertEqual(sf.count_rows("sf_dead_letter"), 1)
            self.assertEqual(sf.count_rows("sf_case"), 0)

    def test_permanent_failure_quarantine(self) -> None:
        clock = FakeClock()
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            writer = M15OutboundEventWriter(d365)
            eid = writer.emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id="CASE-BAD",
                    correlation_id="CORR-BAD",
                    title="Bad",
                    status="active",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365._connect() as conn:
                conn.execute(
                    "UPDATE d365_outbound_event SET payload_json = ? WHERE event_id = ?",
                    (
                        json.dumps(
                            {
                                "case_id": "CASE-BAD",
                                "correlation_id": "CORR-BAD",
                                "title": "Bad",
                                "status": "active",
                                "requester_employee_id": "STAFF-SYN-00007",
                                "integration_target": "wrong_target",
                            }
                        ),
                        eid,
                    ),
                )
                event_row = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            processor = DynamicsToSalesforceOutboundProcessor(
                d365,
                sf,
                SqliteSalesforceProvider(sf),
                clock=clock,
            )
            result = processor.process_event(event_row)
            self.assertEqual(result.status, "quarantined")
            self.assertEqual(sf.count_rows("sf_quarantine"), 1)
            self.assertEqual(sf.count_rows("sf_dead_letter"), 0)

    def test_retry_state_survives_restart(self) -> None:
        clock = FakeClock()
        with tempfile.TemporaryDirectory() as tmp:
            sf_path = Path(tmp) / "sf.db"
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(sf_path)
            eid = M15OutboundEventWriter(d365).emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id="CASE-RS",
                    correlation_id="CORR-RS",
                    title="Restart",
                    status="active",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365._connect() as conn:
                event_row = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            proc = DynamicsToSalesforceOutboundProcessor(
                d365,
                sf,
                SqliteSalesforceProvider(sf, transient_failures_before_success=5),
                clock=clock,
                retry_policy=RetryPolicy(max_attempts=5, base_backoff_seconds=4.0),
            )
            proc.process_event(event_row, skip_backoff_gate=True)
            restarted = IntegrationReliabilityStore(SalesforceDatabase(sf_path), clock=clock)
            state = restarted.get_retry_state(eid)
            assert state
            self.assertEqual(int(state["attempt_count"]), 1)
            self.assertEqual(state["status"], "pending")

    def test_sensitive_data_excluded_from_failure_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sf = _seed_sf(Path(tmp) / "sf.db")
            safe = sanitise_failure_detail(
                {
                    "reason_codes": ["FAILED"],
                    "employee_email": "secret@example",
                    "clinical_record": "SYN-PATIENT",
                }
            )
            dlq = sf.record_dead_letter(
                source_reference="EVT-1",
                correlation_id="CORR-1",
                failure_class="TEST",
                detail=safe,
            )
            self.assertTrue(dlq.startswith("DLQ-"))
            with sf._connect() as conn:
                row = conn.execute("SELECT detail_json FROM sf_dead_letter WHERE dead_letter_id = ?", (dlq,)).fetchone()
            detail = json.loads(row["detail_json"])
            self.assertNotIn("employee_email", detail)
            self.assertNotIn("clinical_record", detail)


class M15RedriveTests(unittest.TestCase):
    def test_unauthorized_redrive_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            eid = M15OutboundEventWriter(d365).emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id="CASE-RD",
                    correlation_id="CORR-RD",
                    title="Redrive",
                    status="active",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            denied = redrive_outbound_event(
                dynamics_db=d365,
                salesforce_db=sf,
                provider=SqliteSalesforceProvider(sf),
                event_id=eid,
                actor_role="partner_field_engineer",
            )
            self.assertEqual(denied.status, "denied")

    def test_authorized_redrive_and_idempotency(self) -> None:
        clock = FakeClock()
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            case_id = f"CASE-RED-{uuid.uuid4().hex[:6]}"
            eid = M15OutboundEventWriter(d365).emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id=case_id,
                    correlation_id="CORR-RED",
                    title="Redrive ok",
                    status="active",
                    device_id="DEV-SYN-00007",
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            processor = DynamicsToSalesforceOutboundProcessor(
                d365,
                sf,
                SqliteSalesforceProvider(sf, transient_failures_before_success=99),
                clock=clock,
                retry_policy=RetryPolicy(max_attempts=2, base_backoff_seconds=1.0),
            )
            with d365._connect() as conn:
                event_row = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            processor.process_event(event_row, skip_backoff_gate=True)
            processor.process_event(event_row, skip_backoff_gate=True)
            provider_ok = SqliteSalesforceProvider(sf)
            redrive = redrive_outbound_event(
                dynamics_db=d365,
                salesforce_db=sf,
                provider=provider_ok,
                event_id=eid,
                clock=clock,
            )
            self.assertEqual(redrive.status, "success")
            replay = redrive_outbound_event(
                dynamics_db=d365,
                salesforce_db=sf,
                provider=provider_ok,
                event_id=eid,
                clock=clock,
            )
            self.assertTrue(replay.idempotent_replay)
            self.assertEqual(sf.count_rows("sf_reconciliation_audit"), 2)
            self.assertEqual(sf.count_rows("sf_case"), 1)


class M15InboundRecoveryTests(unittest.TestCase):
    def test_inbound_completion_after_dynamics_apply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = _seed_sf(Path(tmp) / "sf.db")
            fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
            svc = CustomerServiceCaseService(d365)
            created = svc.create_case_from_m13(
                source_event_id=f"EVT-IN-{uuid.uuid4().hex[:6]}",
                title="Inbound recovery",
                category="general",
                device_id=None,
                requester_employee_id="STAFF-SYN-00007",
                owner_employee_id="STAFF-SYN-00007",
                business_unit_id="BU-SYN-CLINICAL",
                correlation_id="CORR-IN-REC",
                actor_role="d365_integration",
                actor_employee_id="STAFF-SYN-00005",
                actor_business_unit_id="BU-SYN-IT",
            )
            assert created.case_id
            inbound = SalesforceToDynamicsInboundProcessor(d365, sf)
            eid = M15OutboundEventWriter(d365).emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id=created.case_id,
                    correlation_id="CORR-IN-REC",
                    title="Inbound recovery",
                    status="active",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365._connect() as conn:
                er = dict(conn.execute("SELECT * FROM d365_outbound_event WHERE event_id = ?", (eid,)).fetchone())
            DynamicsToSalesforceOutboundProcessor(
                d365, sf, SqliteSalesforceProvider(sf)
            ).process_event(er)
            fields = {"partner_status": "Working", "maintenance_progress": "Recovery path"}
            pending = inbound.apply_partner_message(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-IN-REC",
                message_sequence=1,
                message_type="service_progress",
                fields=fields,
                _test_defer_sf_completion=True,
            )
            self.assertEqual(pending.status, "pending_completion")
            self.assertIsNotNone(d365.get_partner_snapshot(created.case_id))
            recovered = inbound.complete_inbound_sf_delivery(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-IN-REC",
                message_type="service_progress",
                fields=fields,
                message_sequence=1,
            )
            self.assertEqual(recovered.status, "success")
            dup = inbound.complete_inbound_sf_delivery(
                partner_account_id=fixtures["default_partner_account_id"],
                external_case_id=created.case_id,
                inbound_message_id="MSG-IN-REC",
                message_type="service_progress",
                fields=fields,
                message_sequence=1,
            )
            self.assertTrue(dup.idempotent_replay)