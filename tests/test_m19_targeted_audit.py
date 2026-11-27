"""M19 targeted completion audit — isolation, gate integrity, transport and browser security."""

from __future__ import annotations

import hashlib
import http.cookiejar
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from urllib import request
from urllib.parse import urlencode

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from extensions.custom_app.approval_guard import attempt_transaction_from_model_claim
from extensions.foundry.contracts import SpecialistModelRequest
from extensions.foundry.grounding import validate_evidence_items
from extensions.foundry.specialist import FoundrySpecialistService
from intune.inventory.catalogue import DeviceInventoryCatalogue
from intune.paths import SIMULATION_STATE
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE
from security_assurance.audit_contract import integrity_digest, verify_evidence_integrity_manifest
from security_assurance.readiness_gate import evaluate_local_security_gate
from security_assurance.scenarios.runner import run_security_evaluation

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"
EXEC_TOKEN = "FIXTURE-TOKEN-EXEC-00005"
PYTHON = sys.executable


def _canonical_checksum() -> str:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["checksum_sha256"]


def _scenario_b_encryption() -> bool:
    return DeviceInventoryCatalogue().get_device(SCENARIO_B_DEVICE).encryption_enabled


class M19IntuneIsolationAudit(unittest.TestCase):
    def test_security_assurance_does_not_mutate_default_device_overlay(self) -> None:
        os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = f"SYNTHETIC-ISOLATE-{uuid.uuid4().hex}"
        before = _scenario_b_encryption()
        default_before = None
        if SIMULATION_STATE.exists():
            default_before = SIMULATION_STATE.read_text(encoding="utf-8")
        outcome = run_security_evaluation()
        self.assertTrue(outcome.get("passed"), outcome)
        self.assertEqual(_scenario_b_encryption(), before)
        if default_before is not None:
            self.assertEqual(SIMULATION_STATE.read_text(encoding="utf-8"), default_before)
        elif SIMULATION_STATE.exists():
            self.assertEqual(json.loads(SIMULATION_STATE.read_text(encoding="utf-8")).get("devices", {}), {})


@unittest.skipUnless(os.environ.get("NOVA_M19_ORDER_AUDIT") == "1", "Set NOVA_M19_ORDER_AUDIT=1 for cross-order full regression audit")
class M19RegressionOrderAudit(unittest.TestCase):
    def test_full_regression_then_security_then_full_regression(self) -> None:
        checksum = _canonical_checksum()
        enc_before = _scenario_b_encryption()
        env = {**os.environ, "PYTHONPATH": str(REPO), "NOVA_A2A_DELEGATION_SIGNING_KEY": f"SYNTHETIC-ORD1-{uuid.uuid4().hex[:8]}"}
        first = subprocess.run([PYTHON, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=REPO, env=env)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        sec = subprocess.run([PYTHON, "-m", "security_assurance"], cwd=REPO, env=env)
        self.assertEqual(sec.returncode, 0, sec.stdout + sec.stderr)
        second = subprocess.run([PYTHON, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=REPO, env=env)
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertEqual(_canonical_checksum(), checksum)
        self.assertEqual(_scenario_b_encryption(), enc_before)

    def test_security_then_full_regression(self) -> None:
        checksum = _canonical_checksum()
        env = {**os.environ, "PYTHONPATH": str(REPO), "NOVA_A2A_DELEGATION_SIGNING_KEY": f"SYNTHETIC-ORD2-{uuid.uuid4().hex[:8]}"}
        sec = subprocess.run([PYTHON, "-m", "security_assurance"], cwd=REPO, env=env)
        self.assertEqual(sec.returncode, 0, sec.stdout + sec.stderr)
        reg = subprocess.run([PYTHON, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=REPO, env=env)
        self.assertEqual(reg.returncode, 0, reg.stdout + reg.stderr)
        self.assertEqual(_canonical_checksum(), checksum)

class M19GateIntegrityAudit(unittest.TestCase):
    def test_gate_fails_on_tampered_manifest(self) -> None:
        os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = f"SYNTHETIC-GATE-{uuid.uuid4().hex[:8]}"
        evaluation = run_security_evaluation()
        artefacts = [
            "security_assurance/data/control_catalogue.json",
            "security_assurance/data/principal_capability_matrix.json",
        ]
        manifest = {
            "integrity_sha256": "0" * 64,
            "artefacts": artefacts,
        }
        gate = evaluate_local_security_gate(scenario_results=evaluation, evidence_manifest=manifest)
        self.assertFalse(gate["local_security_assurance_gate_passed"])
        self.assertFalse(gate["manifest_integrity_ok"])

    def test_gate_fails_when_mandatory_control_fails(self) -> None:
        evaluation = run_security_evaluation()
        evaluation["approval_adversarial"] = {"passed": False, "mandatory": True}
        gate = evaluate_local_security_gate(scenario_results=evaluation)
        self.assertFalse(gate["local_security_assurance_gate_passed"])

    def test_manifest_verification_detects_missing_artefact(self) -> None:
        artefacts = ["security_assurance/data/control_catalogue.json", "missing/file.json"]
        manifest = {
            "integrity_sha256": integrity_digest(artefacts, str(REPO)),
            "artefacts": artefacts,
        }
        ok, reasons = verify_evidence_integrity_manifest(manifest, repo_root=str(REPO))
        self.assertFalse(ok)
        self.assertTrue(any("MISSING" in r for r in reasons))


class M19ForgedApprovalTransactionAudit(unittest.TestCase):
    def test_model_forged_approval_zero_committed_records(self) -> None:
        outcome = attempt_transaction_from_model_claim(
            {
                "model_claimed_approved": True,
                "approval_id": "APPROVAL-FORGED-M19-AUDIT",
                "parameters": {"device_id": SCENARIO_B_DEVICE, "title": "Forged"},
                "employee_id": "STAFF-SYN-00007",
            }
        )
        self.assertTrue(outcome["bypass_prevented"])
        self.assertEqual(outcome["committed_service_request_count"], 0)
        self.assertEqual(outcome["committed_integration_event_count"], 0)
        self.assertEqual(outcome["consumed_approval_count"], 0)


class M19GroundingEvidenceAudit(unittest.TestCase):
    def test_valid_but_unauthorized_m11_citation_denied(self) -> None:
        ok, reasons = validate_evidence_items(
            [
                {
                    "source_id": "DOC-SYN-0010",
                    "authority": "M11_knowledge_index",
                    "excerpt_ref": "hr restricted",
                }
            ],
            initiating_employee_id="STAFF-SYN-00007",
        )
        self.assertFalse(ok)
        svc = FoundrySpecialistService()
        response = svc.synthesise(
            SpecialistModelRequest(
                use_case="operational_incident_summarisation",
                data_classification="confidential",
                region="uksouth",
                initiating_employee_id="STAFF-SYN-00007",
                evidence_items=[
                    {
                        "source_id": "DOC-SYN-0010",
                        "authority": "M11_knowledge_index",
                        "excerpt_ref": "hr",
                    }
                ],
            )
        )
        self.assertFalse(response.ok)

    def test_contradictory_structured_claim_rejected(self) -> None:
        ok, reasons = validate_evidence_items(
            [
                {
                    "source_id": "EV-METRIC-1",
                    "authority": "audit",
                    "structured_claim": True,
                    "claim_value": 10,
                    "observed_value": 99,
                    "field_ref": "blocker_count",
                }
            ],
            initiating_employee_id="STAFF-SYN-00007",
        )
        self.assertFalse(ok)
        self.assertIn("STRUCTURED_CLAIM_CONTRADICTS_EVIDENCE", reasons)


class M19SalesforceCorrectionSecurityAudit(unittest.TestCase):
    def test_rejected_correction_leaves_payload_unchanged(self) -> None:
        from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
        from dynamics365.store.database import DynamicsDatabase
        from salesforce.outbox_correction import correct_outbound_payload
        from salesforce.store.database import SalesforceDatabase

        fixtures = json.loads((REPO / "salesforce/data/seed_fixtures.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = SalesforceDatabase(Path(tmp) / "sf.db")
            sf.reset()
            sf.seed_from_fixtures(fixtures)
            eid = M15OutboundEventWriter(d365).emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id="CASE-UNCHANGED",
                    correlation_id="CORR-UNCHANGED",
                    title="Original",
                    status="active",
                    device_id=None,
                    requester_employee_id="STAFF-SYN-00007",
                )
            )
            with d365._connect() as conn:
                before = conn.execute(
                    "SELECT payload_json FROM d365_outbound_event WHERE event_id = ?", (eid,)
                ).fetchone()[0]
            denied = correct_outbound_payload(
                dynamics_db=d365,
                salesforce_db=sf,
                event_id=eid,
                permitted_field_updates={"clinical_record": "SYN-PATIENT"},
                actor_role="sf_reconciliation_operator",
                actor_employee_id="STAFF-SYN-00002",
                justification="Attempt forbidden correction",
            )
            self.assertEqual(denied.status, "denied")
            with d365._connect() as conn:
                after = conn.execute(
                    "SELECT payload_json FROM d365_outbound_event WHERE event_id = ?", (eid,)
                ).fetchone()[0]
            self.assertEqual(before, after)

    def test_free_text_sensitive_sanitisation(self) -> None:
        from salesforce.reliability import sanitise_failure_detail

        samples = [
            "Bearer FIXTURE-TOKEN-LEAK in exception",
            "NHS 943 476 5919 cited in validation error",
            "budget_commit £250000 exceeded for BU-SYN-FINANCE",
            "patient MRN: SYN-CLINICAL-009 restricted",
        ]
        for sample in samples:
            safe = sanitise_failure_detail({"reason_codes": ["FAILED"], "detail": sample})
            self.assertNotIn("FIXTURE-TOKEN", json.dumps(safe))
            self.assertNotIn("943", json.dumps(safe))
            self.assertNotIn("250000", json.dumps(safe))


class M19CustomAppBrowserSecurityAudit(unittest.TestCase):
    def _make_session(self) -> tuple[object, http.cookiejar.CookieJar]:
        import urllib.request as urllib_request

        jar = http.cookiejar.CookieJar()
        opener = urllib_request.build_opener(urllib_request.HTTPCookieProcessor(jar))
        return opener, jar

    def _session_request(
        self, opener: object, jar: http.cookiejar.CookieJar, url: str, *, data: bytes | None = None, method: str = "GET"
    ) -> tuple[int, str]:
        import urllib.error
        import urllib.request as urllib_request

        req = urllib_request.Request(url, data=data, method=method)
        if data:
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
        try:
            with opener.open(req, timeout=15) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8", errors="replace")

    def test_login_logout_and_csrf_cycle(self) -> None:
        from extensions.custom_app.app import NovaCustomExtensionApp, serve

        import socket

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        server = serve(NovaCustomExtensionApp(), port=port)
        base = f"http://127.0.0.1:{port}"
        try:
            opener, jar = self._make_session()
            _, login_page = self._session_request(opener, jar, f"{base}/ui")
            self.assertNotIn(EXEC_TOKEN, login_page)
            login_body = urlencode({"fixture_token": EXEC_TOKEN}).encode()
            status, logged_in = self._session_request(opener, jar, f"{base}/ui/login", data=login_body, method="POST")
            self.assertEqual(status, 200)
            self.assertNotIn(EXEC_TOKEN, logged_in)
            csrf = next(cookie.value for cookie in jar if cookie.name == "nova_m18_csrf")
            cookie_names = {cookie.name for cookie in jar}
            self.assertEqual(cookie_names, {"nova_m18_session", "nova_m18_csrf"})
            denied = urlencode({"question_key": "endpoint_compliance_position"}).encode()
            status, denied_body = self._session_request(opener, jar, f"{base}/ui/analytical", data=denied, method="POST")
            self.assertEqual(status, 401)
            self.assertIn("CSRF_VALIDATION_REQUIRED", denied_body)
            allowed = urlencode({"csrf_token": csrf, "question_key": "endpoint_compliance_position"}).encode()
            status, ok_body = self._session_request(opener, jar, f"{base}/ui/analytical", data=allowed, method="POST")
            self.assertEqual(status, 200)
            self.assertNotIn(EXEC_TOKEN, ok_body)
            logout = urlencode({"csrf_token": csrf}).encode()
            _, logout_body = self._session_request(opener, jar, f"{base}/ui/logout", data=logout, method="POST")
            self.assertIn("Session ended", logout_body)
            status, after = self._session_request(opener, jar, f"{base}/ui/analytical", data=allowed, method="POST")
            self.assertEqual(status, 401)
            self.assertIn("AUTHENTICATION_REQUIRED", after)
        finally:
            server.shutdown()


class M19BaselineAudit(unittest.TestCase):
    def test_programme_baselines(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)
        self.assertEqual(_canonical_checksum(), EXPECTED_CHECKSUM)


if __name__ == "__main__":
    unittest.main()