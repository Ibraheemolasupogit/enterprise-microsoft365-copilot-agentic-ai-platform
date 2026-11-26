"""M6 Entra ID and Zero Trust tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from assessment.engine.report import build_report
from enterprise.generator.engine import checksum_sha256, generate_dataset
from entra.authorization.agent import AuthorizationService
from entra.conditional_access.engine import CADecision, ConditionalAccessEngine, SignInContext
from entra.identity.model import load_identity_catalogue
from entra.lifecycle.workflow import IdentityLifecycleWorkflow
from entra.rbac.matrix import RbacMatrix
from entra.rbac.pim import PimSimulator
from entra.scenarios.runner import SecurityScenarioRunner
from entra.simulation.state import EntraSimulationState
from m365.graph.live_provider import LiveGraphProvider
from m365.graph.errors import GraphError


class IdentityModelTests(unittest.TestCase):
    def test_catalogue_loads_m4_humans(self):
        cat = load_identity_catalogue()
        self.assertGreaterEqual(len(cat.humans), 48)
        self.assertIn("GRP-SYN-M365-ALL-STAFF", cat.group_ids)

    def test_guest_and_workload_overlay(self):
        cat = load_identity_catalogue()
        self.assertIn("GUEST-SYN-PARTNER-001", cat.guests)
        self.assertIn("MI-SYN-AUTOMATION-001", cat.workloads)


class ConditionalAccessTests(unittest.TestCase):
    def test_fail_closed_missing_context(self):
        engine = ConditionalAccessEngine()
        result = engine.evaluate(SignInContext(identity_id="entra-STAFF-SYN-UNKNOWN"))
        self.assertEqual(result.decision, CADecision.DENY)
        self.assertTrue(result.fail_closed)

    def test_compliant_allow(self):
        engine = ConditionalAccessEngine()
        ctx = SignInContext(
            identity_id="entra-STAFF-SYN-00002",
            employee_id="STAFF-SYN-00002",
            account_enabled=True,
            mfa_satisfied=True,
            device_id="DEV-SYN-00001",
            application="microsoft_365",
            application_sensitivity="high",
        )
        result = engine.evaluate(ctx)
        self.assertEqual(result.decision, CADecision.ALLOW)

    def test_legacy_auth_deny(self):
        engine = ConditionalAccessEngine()
        ctx = SignInContext(
            identity_id="entra-STAFF-SYN-00002",
            employee_id="STAFF-SYN-00002",
            account_enabled=True,
            mfa_satisfied=True,
            legacy_auth=True,
        )
        result = engine.evaluate(ctx)
        self.assertEqual(result.decision, CADecision.DENY)


class RbacPimTests(unittest.TestCase):
    def test_onboarding_rejects_privileged_role(self):
        matrix = RbacMatrix()
        result = matrix.authorize(
            role_id="ROLE-GLOBAL-ADMIN",
            action="user.read.all",
            onboarding=True,
        )
        self.assertEqual(result.decision.value, "deny")

    def test_pim_expired_activation(self):
        pim = PimSimulator()
        result = pim.can_activate(
            identity_id="ADMIN-SYN-SEC-001",
            role="Security Administrator",
            activation_id="PIM-ACT-SYN-EXPIRED-001",
            now_utc="2026-11-24T12:00:00+00:00",
        )
        self.assertFalse(result.allowed)
        self.assertIn("PIM_ACTIVATION_EXPIRED", result.reason_codes)


class AgentAuthTests(unittest.TestCase):
    def test_agent_denied_excessive_access(self):
        svc = AuthorizationService()
        result = svc.authorize_agent_action(
            agent_id="AGENT-SYN-OPS",
            run_as_identity_id="SP-SYN-REPORTING-001",
            on_behalf_of_user="STAFF-SYN-00048",
            action="user.read.all",
            resource_id="RES-GRAPH-READ",
        )
        self.assertEqual(result.decision, "deny")

    def test_sp_excessive_permissions(self):
        svc = AuthorizationService()
        result = svc.authorize_service_principal(
            identity_id="SP-SYN-REPORTING-001",
            action="mail.read.all",
            requested_scopes=["Mail.Read.All", "User.Read.All"],
        )
        self.assertEqual(result.decision, "deny")


class LifecycleTests(unittest.TestCase):
    def test_leaver_plan(self):
        wf = IdentityLifecycleWorkflow()
        plan = wf.plan_leaver("STAFF-SYN-00048", hr_approved=True)
        self.assertEqual(plan.event, "leaver")
        self.assertFalse(plan.errors)

    def test_lifecycle_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "lifecycle_state.json"
            sim = EntraSimulationState(state_path)
            wf = IdentityLifecycleWorkflow()
            wf._sim = sim
            plan = wf.plan_leaver("STAFF-SYN-00048")
            key = "leaver-00048-test"
            first = wf.execute_simulated(plan, idempotency_key=key)
            second = wf.execute_simulated(plan, idempotency_key=key)
            self.assertEqual(first["status"], "simulated_executed")
            self.assertEqual(second["status"], "idempotent_replay")


class ScenarioRegressionTests(unittest.TestCase):
    def test_all_security_scenarios_pass(self):
        runner = SecurityScenarioRunner()
        results = runner.run_all()
        failures = [r for r in results if not r.passed]
        self.assertEqual(failures, [], [f.scenario_id for f in failures])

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
            LiveGraphProvider().invoke(
                __import__("m365.graph.contracts", fromlist=["GraphRequest"]).GraphRequest(
                    endpoint_key="users"
                )
            )

    def test_gap_mapping_not_remediated(self):
        from entra.scenarios.runner import gap_control_mapping

        mapping = gap_control_mapping()
        self.assertFalse(mapping["live_remediation_claimed"])
        self.assertFalse(any(m.get("remediated_in_tenant") for m in mapping["mappings"]))


if __name__ == "__main__":
    unittest.main()