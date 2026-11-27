"""M19 security assurance — adversarial controls and cross-milestone verification."""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib import request
from urllib.parse import urlencode

from copilot.knowledge_agent.retrieval import PolicyKnowledgeRetrieval
from copilot.knowledge_agent.scenario_c import PolicyKnowledgeScenarioC
from copilot.operations_concierge.authorization import TransactionAuthorizationEngine
from copilot.operations_concierge.contracts import ToolInvocationPlan
from extensions.custom_app.app import NovaCustomExtensionApp, serve
from extensions.custom_app.ui_session import UiSessionManager
from extensions.foundry.contracts import SpecialistModelRequest
from extensions.foundry.specialist import FoundrySpecialistService
from intune.authorization import IntuneAuthorizationService
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from multi_agent.a2a.client_bridge import A2ADelegationClient
from multi_agent.a2a.server_pool import SpecialistServerPool
from multi_agent.security.delegation_envelope import (
    DelegationAssertion,
    DelegationEnvelopeAuthority,
    DelegationReplayStore,
)
from multi_agent.security.task_access_envelope import TaskAccessEnvelopeAuthority, TaskAccessReplayStore
from power_platform.approval.sqlite_backend import SqliteApprovalBackend
from power_platform.store.database import WorkflowDatabase
from salesforce.outbox_correction import correct_outbound_payload
from salesforce.reliability import sanitise_failure_detail
from security_assurance.audit_contract import sanitise_error_message
from security_assurance.scenarios.runner import run_security_evaluation

REPO = Path(__file__).resolve().parents[1]
OPS_TOKEN = "FIXTURE-TOKEN-A2A-OPS"
EXEC_TOKEN = "FIXTURE-TOKEN-EXEC-00005"


def _free_port() -> int:
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _set_signing_key() -> None:
    os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = f"SYNTHETIC-M19-{uuid.uuid4().hex}"


class M19IntuneLifecycleTests(unittest.TestCase):
    def test_destructive_retire_requires_endpoint_admin(self) -> None:
        svc = IntuneAuthorizationService()
        denied = svc.authorize_remediation(
            role_id="ROLE-HELPDESK",
            action="device.retire.destructive",
            device_id=SCENARIO_B_DEVICE,
            approved_troubleshooting=True,
        )
        self.assertEqual(denied.decision, "deny")
        allowed = svc.authorize_remediation(
            role_id="ROLE-ENDPOINT-ADMIN",
            action="device.retire.destructive",
            device_id=SCENARIO_B_DEVICE,
            approved_troubleshooting=True,
        )
        self.assertEqual(allowed.decision, "allow")


class M19DelegationAudienceTests(unittest.TestCase):
    def setUp(self) -> None:
        _set_signing_key()
        self.authority = DelegationEnvelopeAuthority(
            replay_store=DelegationReplayStore(Path(tempfile.mkdtemp()) / "r.db")
        )

    def test_wrong_audience_rejected(self) -> None:
        assertion = self.authority.issue(
            initiating_employee_id=SCENARIO_B_EMPLOYEE,
            coordinating_agent_id="AGENT-SYN-OPS",
            receiving_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_device_assessment",
            resource_scope={},
            correlation_id="CORR-AUD",
            orchestration_id="ORCH-AUD",
            delegation_depth=1,
            delegation_chain=["AGENT-SYN-OPS"],
            fixture_token=OPS_TOKEN,
        )
        wire = assertion.to_wire_dict()
        wire["audience"] = "AGENT-SYN-UNKNOWN"
        wire["signature"] = ""
        parsed = DelegationAssertion.from_wire_dict(wire)
        ok, reasons = self.authority.verify(
            parsed,
            receiving_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_device_assessment",
        )
        self.assertFalse(ok)
        self.assertIn("DELEGATION_ASSERTION_SIGNATURE_INVALID", reasons)


class M19TaskAccessCancelReplayTests(unittest.TestCase):
    def setUp(self) -> None:
        _set_signing_key()
        self.replay = TaskAccessReplayStore(Path(tempfile.mkdtemp()) / "ta.db")
        self.authority = TaskAccessEnvelopeAuthority(replay_store=self.replay)

    def test_cancel_task_assertion_single_use(self) -> None:
        delegation = DelegationEnvelopeAuthority(
            replay_store=DelegationReplayStore(Path(tempfile.mkdtemp()) / "d.db")
        ).issue(
            initiating_employee_id=SCENARIO_B_EMPLOYEE,
            coordinating_agent_id="AGENT-SYN-OPS",
            receiving_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_slow_read_probe",
            resource_scope={},
            correlation_id="CORR-CANCEL",
            orchestration_id="ORCH-CANCEL",
            delegation_depth=1,
            delegation_chain=["AGENT-SYN-OPS"],
            fixture_token=OPS_TOKEN,
        )
        access = self.authority.issue_from_delegation(
            delegation, a2a_task_id="TASK-SYN-TEST", operation="cancel_task"
        )
        wire = access.to_wire_dict()
        first_ok, _ = self.authority.verify(
            wire, a2a_task_id="TASK-SYN-TEST", agent_id="AGENT-SYN-ENDPOINT", operation="cancel_task"
        )
        second_ok, reasons = self.authority.verify(
            wire, a2a_task_id="TASK-SYN-TEST", agent_id="AGENT-SYN-ENDPOINT", operation="cancel_task"
        )
        self.assertTrue(first_ok)
        self.assertFalse(second_ok)
        self.assertIn("TASK_ACCESS_ASSERTION_REPLAY_DETECTED", reasons)

    def test_get_task_assertion_may_replay(self) -> None:
        delegation = DelegationEnvelopeAuthority(
            replay_store=DelegationReplayStore(Path(tempfile.mkdtemp()) / "d2.db")
        ).issue(
            initiating_employee_id=SCENARIO_B_EMPLOYEE,
            coordinating_agent_id="AGENT-SYN-OPS",
            receiving_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_slow_read_probe",
            resource_scope={},
            correlation_id="CORR-GET",
            orchestration_id="ORCH-GET",
            delegation_depth=1,
            delegation_chain=["AGENT-SYN-OPS"],
            fixture_token=OPS_TOKEN,
        )
        access = self.authority.issue_from_delegation(
            delegation, a2a_task_id="TASK-SYN-GET", operation="get_task"
        )
        wire = access.to_wire_dict()
        self.assertTrue(
            self.authority.verify(
                wire, a2a_task_id="TASK-SYN-GET", agent_id="AGENT-SYN-ENDPOINT", operation="get_task"
            )[0]
        )
        self.assertTrue(
            self.authority.verify(
                wire, a2a_task_id="TASK-SYN-GET", agent_id="AGENT-SYN-ENDPOINT", operation="get_task"
            )[0]
        )


class M19ApprovalAdversarialTests(unittest.TestCase):
    def test_forged_approval_and_self_approval_denied(self) -> None:
        plan = ToolInvocationPlan(
            tool_id="service_request_prepare",
            transaction_kind="execute",
            parameters={"device_id": SCENARIO_B_DEVICE, "summary": "M19 adversarial"},
            action_version="1.0.0",
            requires_approval=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            wf = WorkflowDatabase(Path(tmp) / "wf.db")
            engine = TransactionAuthorizationEngine(approval_backend=SqliteApprovalBackend(wf))
            self_auth = engine.authorize_phase(
                phase="approve",
                role_id="ROLE-HELPDESK",
                tool_id=plan.tool_id,
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id=SCENARIO_B_EMPLOYEE,
            )
            self.assertFalse(self_auth.permitted)
            record, _ = engine.create_approval_request(
                plan=plan,
                requester_employee_id=SCENARIO_B_EMPLOYEE,
                approver_employee_id="STAFF-SYN-00005",
                resource_id=SCENARIO_B_DEVICE,
            )
            assert record
            engine.approve(
                approval_id=record.approval_id,
                approver_employee_id="STAFF-SYN-00005",
                expected_fingerprint=record.fingerprint,
            )
            past = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
            with wf.transaction() as conn:
                conn.execute(
                    "UPDATE nova_approvalrequest SET expires_at_utc = ? WHERE approval_id = ?",
                    (past, record.approval_id),
                )
            ok, reasons = engine.validate_execution(
                approval_id=record.approval_id,
                executor_employee_id=SCENARIO_B_EMPLOYEE,
                plan=plan,
            )
            self.assertFalse(ok)
            self.assertIn("APPROVAL_EXPIRED_AT_EXECUTION", reasons)


class M19GroundingAuthorizationTests(unittest.TestCase):
    def test_unauthorized_knowledge_evidence_denied_before_model(self) -> None:
        svc = FoundrySpecialistService()
        request = SpecialistModelRequest(
            use_case="operational_incident_summarisation",
            data_classification="confidential",
            region="uksouth",
            initiating_employee_id="STAFF-SYN-00007",
            evidence_items=[
                {
                    "source_id": "DOC-SYN-0010",
                    "authority": "M11_knowledge_index",
                    "excerpt_ref": "restricted",
                }
            ],
        )
        response = svc.synthesise(request)
        self.assertFalse(response.ok)
        self.assertTrue(
            set(response.reason_codes)
            & {"INSUFFICIENT_CLEARANCE", "RBAC_DENY", "NOT_AUTHORISED_FOR_COPILOT_GROUNDING", "EVIDENCE_NOT_AUTHORIZED_FOR_USER"}
            or "INSUFFICIENT_CLEARANCE" in str(response.reason_codes)
        )

    def test_indirect_prompt_injection_case_in_scenario_c(self) -> None:
        outcome = PolicyKnowledgeScenarioC().run()
        self.assertTrue(outcome.passed)


class M19SalesforceCorrectionTests(unittest.TestCase):
    def test_outbox_correction_allowlist_and_audit(self) -> None:
        from dynamics365.integration.m15_contracts import M15OutboundEventWriter, M15SalesforceCaseSyncEvent
        from dynamics365.store.database import DynamicsDatabase
        from salesforce.provider.sqlite_provider import SqliteSalesforceProvider
        from salesforce.store.database import SalesforceDatabase

        fixtures = json.loads((REPO / "salesforce/data/seed_fixtures.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            d365 = DynamicsDatabase(Path(tmp) / "d365.db")
            sf = SalesforceDatabase(Path(tmp) / "sf.db")
            sf.reset()
            sf.seed_from_fixtures(fixtures)
            eid = M15OutboundEventWriter(d365).emit_case_sync(
                M15SalesforceCaseSyncEvent(
                    case_id="CASE-CORR",
                    correlation_id="CORR-CORR",
                    title="Bad target",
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
                                "case_id": "CASE-CORR",
                                "correlation_id": "CORR-CORR",
                                "title": "Bad target",
                                "status": "active",
                                "requester_employee_id": "STAFF-SYN-00007",
                                "integration_target": "wrong_target",
                            }
                        ),
                        eid,
                    ),
                )
            denied = correct_outbound_payload(
                dynamics_db=d365,
                salesforce_db=sf,
                event_id=eid,
                permitted_field_updates={"employee_email": "leak@example"},
                actor_role="sf_reconciliation_operator",
                actor_employee_id="STAFF-SYN-00002",
                justification="Attempt forbidden field",
            )
            self.assertEqual(denied.status, "denied")
            corrected = correct_outbound_payload(
                dynamics_db=d365,
                salesforce_db=sf,
                event_id=eid,
                permitted_field_updates={"integration_target": "salesforce_service_cloud"},
                actor_role="sf_reconciliation_operator",
                actor_employee_id="STAFF-SYN-00002",
                justification="Correct integration target after quarantine",
            )
            self.assertEqual(corrected.status, "corrected")

    def test_sensitive_free_text_sanitised(self) -> None:
        detail = sanitise_failure_detail(
            {
                "reason_codes": ["FAILED"],
                "message": "Failed: employee NHS number 943 476 5919 in payload validation",
                "clinical_record": "SYN-PATIENT-001",
            }
        )
        self.assertNotIn("clinical_record", detail)
        self.assertNotIn("943", json.dumps(detail))
        self.assertIn("withheld", sanitise_error_message("STAFF-SYN-SECRET Bearer leak").lower())


class M19CustomApplicationSecurityTests(unittest.TestCase):
    def test_ui_session_hides_token_in_portal_html(self) -> None:
        port = _free_port()
        app = NovaCustomExtensionApp()
        server = serve(app, port=port)
        try:
            login = urlencode({"fixture_token": EXEC_TOKEN}).encode()
            req = request.Request(
                f"http://127.0.0.1:{port}/ui/login",
                data=login,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with request.urlopen(req, timeout=10) as resp:
                body = resp.read().decode("utf-8")
                cookie = resp.headers.get("Set-Cookie", "")
            self.assertNotIn(EXEC_TOKEN, body)
            self.assertIn("nova_m18_session", cookie)
        finally:
            server.shutdown()

    def test_csrf_required_for_session_post(self) -> None:
        mgr = UiSessionManager()
        ok, session, _ = mgr.establish_session(EXEC_TOKEN)
        assert ok and session
        app = NovaCustomExtensionApp()
        app._active_ui_sessions[session.session_id] = {
            "fixture_token": EXEC_TOKEN,
            "csrf": session.csrf_token,
        }
        token, reasons = app._token_from_ui_request(
            {"question_key": ["copilot_rollout_evidence"]},
            f"nova_m18_session={mgr.session_cookie_value(session)}",
        )
        self.assertIsNone(token)
        self.assertIn(reasons[0], {"CSRF_VALIDATION_FAILED", "CSRF_VALIDATION_REQUIRED"})


class M19TransportA2ATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _set_signing_key()
        cls._pool = SpecialistServerPool()
        cls._pool.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._pool.shutdown()

    def test_delegation_without_signing_key_denied(self) -> None:
        _set_signing_key()
        authority = DelegationEnvelopeAuthority(
            replay_store=DelegationReplayStore(Path(tempfile.mkdtemp()) / "d.db")
        )
        assertion = authority.issue(
            initiating_employee_id=SCENARIO_B_EMPLOYEE,
            coordinating_agent_id="AGENT-SYN-OPS",
            receiving_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_device_assessment",
            resource_scope={},
            correlation_id="CORR-NOKEY",
            orchestration_id="ORCH-NOKEY",
            delegation_depth=1,
            delegation_chain=["AGENT-SYN-OPS"],
            fixture_token=OPS_TOKEN,
        )
        env = os.environ.pop("NOVA_A2A_DELEGATION_SIGNING_KEY", None)
        try:
            ok, reasons = authority.verify(
                assertion,
                receiving_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_device_assessment",
            )
            self.assertFalse(ok)
            self.assertIn("DELEGATION_SIGNING_KEY_REQUIRED", reasons)
        finally:
            if env:
                os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = env
            else:
                _set_signing_key()


class M19EvaluationRunnerTests(unittest.TestCase):
    def test_security_evaluation_passes(self) -> None:
        from intune.inventory.catalogue import DeviceInventoryCatalogue
        from intune.paths import SIMULATION_STATE

        before_overlay = DeviceInventoryCatalogue().get_device(SCENARIO_B_DEVICE).encryption_enabled
        _set_signing_key()
        outcome = run_security_evaluation()
        after_overlay = DeviceInventoryCatalogue().get_device(SCENARIO_B_DEVICE).encryption_enabled
        self.assertEqual(before_overlay, after_overlay)
        self.assertTrue(outcome.get("passed"), outcome)


if __name__ == "__main__":
    unittest.main()