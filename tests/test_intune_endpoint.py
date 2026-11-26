"""M7 endpoint management and Intune tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from enterprise.generator.engine import checksum_sha256, generate_dataset
from entra.conditional_access.engine import CADecision, ConditionalAccessEngine, SignInContext
from intune.authorization import IntuneAuthorizationService
from intune.compliance.engine import CompliancePolicyEngine
from intune.graph.mock_provider import MockIntuneGraphProvider
from intune.integration.entra import EntraIntuneIntegration
from intune.inventory.catalogue import DeviceInventoryCatalogue
from intune.lifecycle.workflow import DeviceLifecycleWorkflow
from intune.scenarios.scenario_b import ClinicalLaptopFailureScenario, SCENARIO_B_DEVICE
from intune.simulation.state import DeviceSimulationState
from m365.graph.live_provider import LiveGraphProvider
from m365.graph.errors import GraphError
from m365.graph.contracts import GraphRequest


class InventoryTests(unittest.TestCase):
    def test_loads_m4_devices_without_mutation(self):
        cat = DeviceInventoryCatalogue()
        devices = cat.list_managed_devices()
        self.assertEqual(len(devices), 52)
        anchor = cat.get_device(SCENARIO_B_DEVICE)
        self.assertFalse(anchor.encryption_enabled)

    def test_graph_managed_devices_mock(self):
        payload = MockIntuneGraphProvider().invoke("managed_devices")
        self.assertEqual(payload["status_code"], 200)
        self.assertGreater(len(payload["data"]["value"]), 0)


class ComplianceTests(unittest.TestCase):
    def test_scenario_b_device_non_compliant(self):
        engine = CompliancePolicyEngine()
        result = engine.assess(SCENARIO_B_DEVICE)
        self.assertEqual(result.overall_state, "non_compliant")
        self.assertIn("ENCRYPTION_REQUIRED", result.reason_codes)

    def test_missing_evidence_unknown_fail_closed(self):
        engine = CompliancePolicyEngine()
        result = engine.assess("DEV-SYN-00015")
        self.assertIn(result.overall_state, ("unknown", "non_compliant"))
        self.assertTrue(result.fail_closed or "MISSING_COMPLIANCE_EVIDENCE" in result.reason_codes)

    def test_policy_conflict_detection(self):
        engine = CompliancePolicyEngine()
        self.assertIsInstance(engine.detect_policy_conflicts(), list)


class LifecycleTests(unittest.TestCase):
    def test_enrol_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            first = wf.enrol("DEV-SYN-00099", idempotency_key="enrol-test-99")
            second = wf.enrol("DEV-SYN-00099", idempotency_key="enrol-test-99")
            self.assertEqual(first.status, "simulated_executed")
            self.assertTrue(second.idempotent_replay)

    def test_unauthorized_remediation_denied(self):
        wf = DeviceLifecycleWorkflow()
        wf.assess_compliance(SCENARIO_B_DEVICE)
        result = wf.request_remediation(
            SCENARIO_B_DEVICE,
            role_id="ROLE-EMPLOYEE",
            approved_troubleshooting=False,
        )
        self.assertEqual(result.status, "denied")


class EntraIntegrationTests(unittest.TestCase):
    def test_non_compliant_blocks_high_sensitivity(self):
        integration = EntraIntuneIntegration()
        decision = integration.evaluate_access(
            identity_id="entra-STAFF-SYN-00007",
            employee_id="STAFF-SYN-00007",
            device_id=SCENARIO_B_DEVICE,
            mfa_satisfied=True,
            application_sensitivity="high",
        )
        self.assertIn(
            decision.ca_decision,
            (CADecision.DENY.value, CADecision.ADDITIONAL_CONTROLS_REQUIRED.value),
        )

    def test_stale_evidence_fail_closed(self):
        cat = DeviceInventoryCatalogue()
        self.assertTrue(cat.compliance_evidence_stale(SCENARIO_B_DEVICE, now_utc="2026-11-26T10:00:00Z"))
        state = cat.effective_compliance_for_ca("STAFF-SYN-00007", SCENARIO_B_DEVICE)
        self.assertEqual(state, "unknown")

    def test_compliant_device_allows_when_controls_satisfied(self):
        engine = ConditionalAccessEngine()
        ctx = SignInContext(
            identity_id="entra-STAFF-SYN-00002",
            employee_id="STAFF-SYN-00002",
            device_id="DEV-SYN-00001",
            device_compliance="compliant",
            mfa_satisfied=True,
            application="microsoft_365",
            application_sensitivity="high",
        )
        self.assertEqual(engine.evaluate(ctx).decision, CADecision.ALLOW)


class ScenarioBTests(unittest.TestCase):
    def test_clinical_laptop_failure_happy_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            result = ClinicalLaptopFailureScenario(workflow=wf).run()
            self.assertTrue(result.passed)
            self.assertFalse(result.unresolved_escalation)

    def test_unresolved_escalation_service_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            result = ClinicalLaptopFailureScenario(workflow=wf).run(auto_remediate=False, force_unresolved=True)
            self.assertTrue(result.unresolved_escalation)
            self.assertIsNotNone(result.service_case)
            self.assertEqual(result.service_case.status, "escalated")


class RegressionTests(unittest.TestCase):
    def test_m4_checksum_unchanged(self):
        body = {k: v for k, v in generate_dataset(42).items() if k != "metadata"}
        self.assertEqual(
            checksum_sha256(body),
            "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c",
        )

    def test_copilot_gate_still_failed(self):
        self.assertFalse(build_report()["copilot_readiness"]["readiness_gate_passed"])

    def test_live_graph_still_blocked(self):
        with self.assertRaises(GraphError):
            LiveGraphProvider().invoke(GraphRequest(endpoint_key="users"))

    def test_helpdesk_remediation_authorized(self):
        svc = IntuneAuthorizationService()
        ok = svc.authorize_remediation(
            role_id="ROLE-HELPDESK",
            action="device.remediate.compliance",
            device_id=SCENARIO_B_DEVICE,
            approved_troubleshooting=True,
        )
        self.assertEqual(ok.decision, "allow")

    def test_read_only_role_cannot_remediate_even_with_approval(self):
        svc = IntuneAuthorizationService()
        read_ok = svc.authorize_read_compliance(
            role_id="ROLE-ENDPOINT-READER", device_id=SCENARIO_B_DEVICE
        )
        remediate = svc.authorize_remediation(
            role_id="ROLE-ENDPOINT-READER",
            action="device.remediate.compliance",
            device_id=SCENARIO_B_DEVICE,
            approved_troubleshooting=True,
        )
        self.assertEqual(read_ok.decision, "allow")
        self.assertEqual(remediate.decision, "deny")
        self.assertIn("LEAST_PRIVILEGE", remediate.reason_codes)

    def test_helpdesk_denied_remediation_without_approval(self):
        svc = IntuneAuthorizationService()
        result = svc.authorize_remediation(
            role_id="ROLE-HELPDESK",
            action="device.remediate.compliance",
            device_id=SCENARIO_B_DEVICE,
            approved_troubleshooting=False,
        )
        self.assertEqual(result.decision, "deny")
        self.assertIn("REMEDIATION_REQUIRES_APPROVED_TROUBLESHOOTING", result.reason_codes)

    def test_lifecycle_read_only_cannot_request_remediation(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = DeviceSimulationState(Path(tmp) / "device_state.json")
            wf = DeviceLifecycleWorkflow(simulation=sim)
            wf.assess_compliance(SCENARIO_B_DEVICE)
            result = wf.request_remediation(
                SCENARIO_B_DEVICE,
                role_id="ROLE-ENDPOINT-READER",
                approved_troubleshooting=True,
            )
            self.assertEqual(result.status, "denied")


if __name__ == "__main__":
    unittest.main()