"""M5 Graph client and administration tests."""

from __future__ import annotations

import copy
import os
import unittest

from assessment.engine.report import build_report
from enterprise.generator.engine import checksum_sha256, generate_dataset
from m365.graph.client import GraphClient
from m365.graph.contracts import GraphRequest
from m365.graph.errors import GraphError, GraphErrorKind, RetryExhaustedError
from m365.graph.live_provider import LiveGraphProvider
from m365.graph.mock_provider import MockGraphProvider
from m365.graph.retry import with_retries
from m365.licensing.engine import LicenceDecisionEngine
from m365.onboarding.workflow import OnboardingWorkflow
from m365.simulation.state import SimulationState


class GraphMockTests(unittest.TestCase):
    def test_organization_query(self):
        client = GraphClient(mode="mock")
        resp = client.request(GraphRequest(endpoint_key="organization"))
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.synthetic)

    def test_pagination_users(self):
        client = GraphClient(mode="mock")
        users = client.list_all_users()
        self.assertGreaterEqual(len(users), 48)

    def test_user_not_found(self):
        provider = MockGraphProvider()
        with self.assertRaises(GraphError):
            provider.invoke(GraphRequest(endpoint_key="user", path_params={"id": "missing"}))


class LiveProviderTests(unittest.TestCase):
    def test_live_disabled_by_default(self):
        os.environ.pop("NOVA_M365_LIVE_ENABLED", None)
        provider = LiveGraphProvider()
        with self.assertRaises(GraphError) as ctx:
            provider.invoke(GraphRequest(endpoint_key="users"))
        self.assertEqual(ctx.exception.kind, GraphErrorKind.LIVE_PROVIDER_BLOCKED)

    def test_synthetic_id_blocked_for_live(self):
        with self.assertRaises(GraphError):
            MockGraphProvider.assert_no_live_synthetic_identity("entra-STAFF-SYN-00001")


class RetryTests(unittest.TestCase):
    def test_retry_exhaustion(self):
        calls = {"n": 0}

        def flaky():
            calls["n"] += 1
            raise GraphError(GraphErrorKind.THROTTLED, "slow down", status_code=429, retry_after_seconds=0)

        with self.assertRaises(RetryExhaustedError):
            with_retries(flaky, max_attempts=2, base_delay=0)

    def test_audit_no_secrets(self):
        client = GraphClient(mode="mock")
        client.request(GraphRequest(endpoint_key="users", correlation_id="test-corr"))
        audit = client.audit.to_json()
        self.assertNotIn("mock-access-token", audit)


class LicenceEngineTests(unittest.TestCase):
    def test_copilot_not_assigned_when_gate_failed(self):
        engine = LicenceDecisionEngine()
        decision = engine.assess("STAFF-SYN-00001")
        self.assertFalse(decision.copilot_assign)
        self.assertFalse(build_report()["copilot_readiness"]["readiness_gate_passed"])
        self.assertTrue(any("gate" in r.lower() for r in decision.reasons))

    def test_duplicate_assignment_prevented(self):
        engine = LicenceDecisionEngine()
        decision = engine.assess("STAFF-SYN-00001", requested_sku="Microsoft 365 E3")
        self.assertFalse(decision.assign)
        self.assertTrue(any("duplicate" in r for r in decision.reasons))


class OnboardingTests(unittest.TestCase):
    def test_scenario_a_plan(self):
        wf = OnboardingWorkflow()
        plan = wf.plan(
            request_id="AAR-SYN-ONBOARD-001",
            employee_id="STAFF-SYN-00048",
            hr_approved=True,
            dry_run=True,
        )
        self.assertFalse(plan.errors)
        self.assertEqual(plan.usage_location, "GB")
        self.assertIn("GRP-SYN-M365-ALL-STAFF", plan.groups)

    def test_privileged_role_rejected(self):
        wf = OnboardingWorkflow()
        plan = wf.plan(
            request_id="X",
            employee_id="STAFF-SYN-00001",
            hr_approved=True,
            requested_admin_role="Global Administrator",
        )
        self.assertTrue(plan.errors)

    def test_missing_approval(self):
        wf = OnboardingWorkflow()
        plan = wf.plan(request_id="X", employee_id="STAFF-SYN-00001", hr_approved=False)
        self.assertIn("missing HR approval", plan.errors)

    def test_simulated_execute_idempotent(self):
        import uuid
        from pathlib import Path

        sim_path = Path("m365/simulation/test_sim_state.json")
        if sim_path.exists():
            sim_path.unlink()
        wf = OnboardingWorkflow()
        wf._sim = SimulationState(path=sim_path)
        plan = wf.plan(request_id="R1", employee_id="STAFF-SYN-00002", hr_approved=True, dry_run=False)
        plan.dry_run = False
        key = f"idem-{uuid.uuid4()}"
        first = wf.execute_simulated(plan, idempotency_key=key)
        second = wf.execute_simulated(plan, idempotency_key=key)
        self.assertEqual(first["status"], "simulated_executed")
        self.assertEqual(second["status"], "idempotent_replay")
        if sim_path.exists():
            sim_path.unlink()

    def test_execute_blocked_on_errors(self):
        wf = OnboardingWorkflow()
        plan = wf.plan(request_id="R2", employee_id="STAFF-SYN-99999", hr_approved=True)
        with self.assertRaises(GraphError):
            wf.execute_simulated(plan, idempotency_key="key")


class RegressionTests(unittest.TestCase):
    def test_m4_checksum_unchanged(self):
        a = generate_dataset(42)
        b = generate_dataset(42)
        ca = checksum_sha256({k: v for k, v in a.items() if k != "metadata"})
        cb = checksum_sha256({k: v for k, v in b.items() if k != "metadata"})
        self.assertEqual(ca, cb)

    def test_m2_gate_still_failed(self):
        self.assertFalse(build_report()["copilot_readiness"]["readiness_gate_passed"])


class SimulationIsolationTests(unittest.TestCase):
    def test_simulation_state_separate(self):
        sim = SimulationState(path=__import__("pathlib").Path("m365/simulation/test_sim_state.json"))
        sim.record_provision({"idempotency_key": "t1", "simulated": True})
        self.assertTrue(sim.has_provision("t1"))
        if sim.path.exists():
            sim.path.unlink()


if __name__ == "__main__":
    unittest.main()