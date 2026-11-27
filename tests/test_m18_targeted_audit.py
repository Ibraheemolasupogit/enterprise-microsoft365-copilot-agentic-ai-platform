"""M18 targeted completion audit — correctness, grounding, UI, approval, end-to-end."""

from __future__ import annotations

import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import unittest
import uuid
from pathlib import Path
from urllib import error, request
from urllib.parse import urlencode

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from extensions.custom_app.app import NovaCustomExtensionApp, serve
from extensions.custom_app.approval_guard import attempt_transaction_from_model_claim
from extensions.custom_app.auth import CustomAppAuthenticator
from extensions.fabric.analytical_engine import AllowlistedAnalyticalEngine, SCENARIO_NOW
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.foundry.contracts import SpecialistModelRequest
from extensions.foundry.providers.deterministic_fixture import DeterministicFixtureProvider
from extensions.foundry.specialist import FoundrySpecialistService
from extensions.foundry.validation import validate_structured_response
from extensions.paths import OUTPUT_DIR
from enterprise.paths import CANONICAL_DATASET
from dynamics365.paths import DYNAMICS_DB
from intune.inventory.catalogue import DeviceInventoryCatalogue
from tests.test_m18_completion_audit import EXPECTED_CHECKSUM, MANIFEST

REPO = Path(__file__).resolve().parents[1]
EXEC_TOKEN = "FIXTURE-TOKEN-EXEC-00005"
EMPLOYEE_TOKEN = "FIXTURE-TOKEN-EMPLOYEE-00007"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class M18MetricAuditTests(unittest.TestCase):
    audit_rows: list[dict] = []

    @classmethod
    def setUpClass(cls) -> None:
        subprocess.run([sys.executable, "-m", "dynamics365"], check=True, cwd=REPO)
        subprocess.run([sys.executable, "-m", "salesforce"], check=True, cwd=REPO)

    def _record(self, row: dict) -> None:
        self.__class__.audit_rows.append(row)

    def test_endpoint_compliance_independent(self) -> None:
        engine = AllowlistedAnalyticalEngine()
        actual = engine.execute("Q-ENDPOINT-COMPLIANCE")
        catalogue = DeviceInventoryCatalogue()
        compliant = 0
        evaluated = 0
        for d in catalogue.list_managed_devices():
            if d.management_state != "managed":
                continue
            evaluated += 1
            state = catalogue.effective_compliance_for_ca("STAFF-SYN-00007", d.device_id)
            if state in ("compliant", "grace_period"):
                compliant += 1
        expected_pct = round((compliant / evaluated) * 100, 2) if evaluated else None
        actual_pct = actual.metrics[0]["value"]
        self.assertEqual(actual_pct, expected_pct)
        self._record(
            {
                "metric": "endpoint_compliance",
                "source": "enterprise/output/canonical_dataset.json",
                "numerator": compliant,
                "denominator": evaluated,
                "expected": expected_pct,
                "actual": actual_pct,
                "limitations": "Simulated Intune overlay; stale evidence may affect CA elsewhere",
            }
        )

    def test_sla_at_risk_independent(self) -> None:
        engine = AllowlistedAnalyticalEngine()
        actual = engine.execute("Q-SLA-AT-RISK")
        expected_count = None
        if DYNAMICS_DB.exists():
            conn = sqlite3.connect(DYNAMICS_DB)
            expected_count = conn.execute(
                """
                SELECT COUNT(*) FROM d365_case
                WHERE status NOT IN ('resolved', 'cancelled')
                  AND sla_due_at_utc IS NOT NULL
                  AND sla_due_at_utc <= ?
                """,
                (SCENARIO_NOW.isoformat(),),
            ).fetchone()[0]
            conn.close()
        actual_count = actual.metrics[0]["value"]
        self.assertEqual(actual_count, expected_count)
        self._record(
            {
                "metric": "sla_at_risk",
                "source": "dynamics365/runtime/dynamics_store.db",
                "expected": expected_count,
                "actual": actual_count,
                "limitations": "Uses fixed SCENARIO_NOW snapshot",
            }
        )

    def test_inventory_availability_independent(self) -> None:
        engine = AllowlistedAnalyticalEngine()
        actual = engine.execute("Q-INVENTORY-AVAILABILITY")
        conn = sqlite3.connect(DYNAMICS_DB)
        expected_count = conn.execute(
            "SELECT COUNT(*) FROM d365_inventory_item WHERE quantity_on_hand <= reorder_level"
        ).fetchone()[0]
        conn.close()
        self.assertEqual(actual.metrics[0]["value"], expected_count)
        self._record(
            {
                "metric": "inventory_unavailable",
                "source": "dynamics365/runtime/dynamics_store.db",
                "expected": expected_count,
                "actual": actual.metrics[0]["value"],
                "limitations": "Simulated local inventory mirror",
            }
        )

    def test_procurement_and_security_and_copilot(self) -> None:
        engine = AllowlistedAnalyticalEngine()
        procurement = engine.execute("Q-PROCUREMENT-ATTENTION")
        conn = sqlite3.connect(DYNAMICS_DB)
        expected_minor = conn.execute(
            """
            SELECT COALESCE(SUM(amount_minor_gbp), 0) FROM d365_procurement_order
            WHERE status IN ('pending_approval', 'submitted', 'awaiting_receipt')
            """
        ).fetchone()[0]
        conn.close()
        actual_proc = procurement.metrics[0]["value"]
        expected_proc = round(expected_minor / 100, 2)
        self.assertEqual(actual_proc, expected_proc)
        self._record(
            {
                "metric": "procurement_pending_gbp",
                "source": "dynamics365/runtime/dynamics_store.db",
                "expected": expected_proc,
                "actual": actual_proc,
                "limitations": "Pending approval statuses only",
            }
        )

        dataset = json.loads(CANONICAL_DATASET.read_text(encoding="utf-8"))
        incidents = dataset["service_operations"]["security_incidents"]
        expected_open = len([i for i in incidents if i.get("status") in ("open", "investigating")])
        security = engine.execute("Q-SECURITY-INCIDENT-TREND")
        actual_sec = security.metrics[0]["value"]
        self.assertEqual(actual_sec, expected_open)
        self._record(
            {
                "metric": "open_security_incidents",
                "source": "enterprise/output/canonical_dataset.json",
                "expected": expected_open,
                "actual": actual_sec,
                "limitations": "M4 baseline; status open or investigating",
            }
        )

        report = build_report()
        copilot = engine.execute("Q-COPILOT-ROLLOUT-EVIDENCE")
        self.assertEqual(copilot.metrics[0]["value"], report["copilot_readiness"]["blockers"]["blocker_count"])
        self.assertEqual(copilot.metrics[0]["value"], 26)
        self._record(
            {
                "metric": "copilot_gate_blockers",
                "source": "assessment/engine/report.py",
                "expected": 26,
                "actual": copilot.metrics[0]["value"],
                "limitations": "M2 synthetic gate; not live tenant",
            }
        )

        cases = dataset["service_operations"]["service_cases"]
        baseline_active = len([c for c in cases if c.get("status") in ("active", "in_progress")])
        performance = engine.execute("Q-SERVICE-CASE-PERFORMANCE")
        baseline_metric = next(m for m in performance.metrics if m.get("source") == "canonical_baseline")
        self.assertEqual(baseline_metric["value"], baseline_active)
        self._record(
            {
                "metric": "active_service_cases_baseline",
                "source": "enterprise/output/canonical_dataset.json",
                "expected": baseline_active,
                "actual": baseline_metric["value"],
                "limitations": "canonical_baseline distinct from simulated_local SQLite count",
            }
        )

        missing_engine = AllowlistedAnalyticalEngine(dynamics_db=REPO / "extensions/runtime/nonexistent.db")
        missing = missing_engine.execute("Q-PROCUREMENT-ATTENTION")
        self.assertIsNone(missing.metrics[0]["value"])
        self.assertIn("dynamics_store_not_initialised", missing.missing_data)

    def test_query_injection_and_role_denial(self) -> None:
        engine = AllowlistedAnalyticalEngine()
        self.assertFalse(engine.reject_raw_sql("SELECT * FROM d365_case").ok)
        agent = GovernedFabricDataAgent()
        denied = agent.answer(AnalyticalQuestion(question_key="security_incident_trend"), analytical_role_id="ROLE-EMPLOYEE")
        self.assertIn("ANALYTICAL_ACCESS_DENIED", denied.reason_codes)


    @classmethod
    def tearDownClass(cls) -> None:
        if cls.audit_rows:
            _write_audit_report(cls.audit_rows)


class M18GroundingAuditTests(unittest.TestCase):
    def test_fabricated_knowledge_reference_denied(self) -> None:
        svc = FoundrySpecialistService()
        request = SpecialistModelRequest(
            use_case="operational_incident_summarisation",
            data_classification="confidential",
            region="uksouth",
            initiating_employee_id="STAFF-SYN-00007",
            evidence_items=[
                {
                    "source_id": "FAKE-DOC-999",
                    "authority": "M11_knowledge_index",
                    "excerpt_ref": "forged",
                }
            ],
        )
        response = svc.synthesise(request)
        self.assertFalse(response.ok)
        self.assertIn("FABRICATED_KNOWLEDGE_REFERENCE", response.reason_codes)

    def test_citation_must_match_evidence_envelope(self) -> None:
        provider = DeterministicFixtureProvider()
        request = SpecialistModelRequest(
            use_case="operational_incident_summarisation",
            data_classification="confidential",
            region="uksouth",
            initiating_employee_id="STAFF-SYN-00007",
            evidence_items=[{"source_id": "EV-001", "authority": "audit", "excerpt_ref": "a"}],
        )
        response = provider.invoke(request, model_id="nova-synthetic-specialist-v1", instruction_id="INST-SPECIALIST-OPERATIONAL-V1")
        self.assertTrue(response.ok)
        self.assertTrue(response.synthetic_reasoning)
        self.assertIn("SYNTHETIC-FIXTURE", response.summary)

    def test_malformed_structured_output(self) -> None:
        ok, reasons = validate_structured_response({"summary": "x", "synthetic_reasoning": False})
        self.assertFalse(ok)
        self.assertIn("SYNTHETIC_MARKER_REQUIRED", reasons)

    def test_provider_unavailability_escalation(self) -> None:
        svc = FoundrySpecialistService(provider=DeterministicFixtureProvider(unavailable=True))
        response = svc.synthesise(
            SpecialistModelRequest(
                use_case="operational_incident_summarisation",
                data_classification="confidential",
                region="uksouth",
                initiating_employee_id="STAFF-SYN-00007",
                evidence_items=[{"source_id": "EV-1", "authority": "audit"}],
            )
        )
        self.assertFalse(response.ok)
        self.assertEqual(response.failure_class, "PROVIDER_UNAVAILABLE")


class M18CustomApplicationAuditTests(unittest.TestCase):
    def test_identity_spoofing_denied(self) -> None:
        auth = CustomAppAuthenticator()
        result = auth.authenticate(
            {
                "Authorization": "Bearer FIXTURE-TOKEN-EXEC-00005",
                "X-NOVA-Initiating-User": "STAFF-SYN-99999",
            }
        )
        self.assertFalse(result.ok)

    def test_html_ui_renders_without_script_injection(self) -> None:
        port = _free_port()
        server = serve(NovaCustomExtensionApp(), port=port)
        try:
            req = request.Request(f"http://127.0.0.1:{port}/ui", method="GET")
            with request.urlopen(req, timeout=5) as resp:
                html = resp.read().decode("utf-8")
            self.assertIn("NOVA M18 Extension Portal", html)
            self.assertNotIn("<script>alert", html)

            data = urlencode(
                {
                    "fixture_token": EXEC_TOKEN,
                    "question_key": "copilot_rollout_evidence",
                }
            ).encode()
            req = request.Request(
                f"http://127.0.0.1:{port}/ui/analytical",
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with request.urlopen(req, timeout=10) as resp:
                body = resp.read().decode("utf-8")
            self.assertIn("METRIC-COPILOT-GATE-BLOCKERS", body)

            data = urlencode(
                {
                    "fixture_token": EXEC_TOKEN,
                    "request_type": "<script>alert(1)</script>",
                }
            ).encode()
            req = request.Request(
                f"http://127.0.0.1:{port}/ui/support",
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with request.urlopen(req, timeout=10) as resp:
                body = resp.read().decode("utf-8")
            self.assertIn("&lt;script&gt;", body)
            self.assertNotIn("<script>alert(1)</script>", body)
        finally:
            server.shutdown()


class M18ApprovalBypassAuditTests(unittest.TestCase):
    def test_model_claimed_approval_cannot_commit(self) -> None:
        app = NovaCustomExtensionApp()
        self.assertTrue(
            app.model_cannot_bypass_approval(
                {
                    "parameters": {"device_id": "DEV-SYN-00007", "title": "Model approved request"},
                    "employee_id": "STAFF-SYN-00007",
                }
            )
        )
        outcome = attempt_transaction_from_model_claim(
            {
                "model_claimed_approved": True,
                "approval_id": "APPROVAL-FORGED-BY-MODEL",
                "parameters": {"device_id": "DEV-SYN-00007"},
                "employee_id": "STAFF-SYN-00007",
            }
        )
        self.assertTrue(outcome["bypass_prevented"])
        self.assertFalse(outcome["integration_event_committed"])
        self.assertEqual(outcome["committed_service_request_count"], 0)
        self.assertEqual(outcome["committed_integration_event_count"], 0)
        self.assertEqual(outcome["consumed_approval_count"], 0)


class M18ScenarioFEndToEndAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = f"SYNTHETIC-AUDIT-{uuid.uuid4().hex}"
        subprocess.run([sys.executable, "-m", "dynamics365"], check=True, cwd=REPO)
        subprocess.run([sys.executable, "-m", "salesforce"], check=True, cwd=REPO)
        subprocess.run(
            [sys.executable, "-m", "integration"],
            check=True,
            cwd=REPO,
            env={**os.environ, "PYTHONPATH": str(REPO)},
        )

    def test_scenario_f_correlated_path(self) -> None:
        from extensions.scenarios.scenario_f import SpecialistIntelligenceScenarioF

        result = SpecialistIntelligenceScenarioF().run()
        self.assertTrue(result["passed"])
        self.assertTrue(result["mcp_protocol_executed"])
        self.assertTrue(result["a2a_protocol_executed"])
        self.assertTrue(result["foundry_synthesis"]["synthetic_reasoning"])
        self.assertIn("multi_agent.orchestration", result["execution_path"][0])


class M18GovernanceBaselineAudit(unittest.TestCase):
    def test_baselines_and_risks(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)
        risks = (REPO / "docs/governance/risk-register.md").read_text(encoding="utf-8")
        active = risks.split("## Risk review cadence")[0]
        ids = re.findall(r"^\|\s*(R-\d+)\s*\|", active, re.MULTILINE)
        self.assertEqual(len(ids), len(set(ids)))


def _write_audit_report(rows: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "milestone": "M18",
        "audit_type": "targeted_completion",
        "synthetic": True,
        "metric_comparisons": rows,
    }
    path = OUTPUT_DIR / "m18_targeted_audit_report.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()