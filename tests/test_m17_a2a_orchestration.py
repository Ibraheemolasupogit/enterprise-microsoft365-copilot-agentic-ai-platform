"""M17 A2A protocol, orchestration, security boundaries and Scenario F."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path

from assessment.engine.report import build_report
from copilot.authorization import M2_EXPECTED_BLOCKERS, M2_EXPECTED_MATURITY
from multi_agent.a2a.client_bridge import A2ADelegationClient
from multi_agent.a2a.server_pool import SpecialistServerPool
from multi_agent.orchestration.context_envelope import ContextEnvelope
from multi_agent.orchestration.engine import MultiAgentOrchestrator
from multi_agent.paths import DATA_DIR, ORCHESTRATION_DB
from multi_agent.registry.governed_registry import GovernedAgentRegistry
from multi_agent.scenario_f import ScenarioFMultiAgentOperations
from multi_agent.security.delegation_guard import DelegationGuard
from multi_agent.security.transport_auth import A2ATransportAuthenticator

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "enterprise" / "output" / "manifest.json"
EXPECTED_CHECKSUM = "e3ba589fe3d6f0aa11c5d73720e4180d113908bb6a078330ab771ec38f662e4c"


class M17BaselineTests(unittest.TestCase):
    def test_m2_gate_unchanged(self) -> None:
        report = build_report()
        self.assertEqual(report["maturity"]["overall_maturity_score"], M2_EXPECTED_MATURITY)
        self.assertEqual(report["copilot_readiness"]["blockers"]["blocker_count"], M2_EXPECTED_BLOCKERS)

    def test_m4_checksum_unchanged(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["checksum_sha256"], EXPECTED_CHECKSUM)

    def test_a2a_sdk_import(self) -> None:
        import a2a  # noqa: F401

        meta = json.loads((DATA_DIR / "protocol_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["a2a_sdk_version"], "1.3.1")


class M17SecurityTests(unittest.TestCase):
    def test_initiating_user_spoofing_denied(self) -> None:
        auth = A2ATransportAuthenticator()
        headers = {
            "Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007",
            "X-NOVA-Initiating-User": "STAFF-SYN-99999",
        }
        result = auth.authenticate_headers(headers)
        self.assertFalse(result.ok)
        self.assertIn("INITIATING_USER_SPOOFING_DENIED", result.reason_codes)

    def test_delegation_cycle_denied(self) -> None:
        guard = DelegationGuard()
        ok, reasons = guard.validate_delegation(
            from_agent_id="AGENT-SYN-OPS",
            to_agent_id="AGENT-SYN-ENDPOINT",
            skill_id="endpoint_device_assessment",
            depth=1,
            delegation_chain=["AGENT-SYN-OPS", "AGENT-SYN-ENDPOINT"],
        )
        self.assertFalse(ok)
        self.assertIn("DELEGATION_CYCLE_DETECTED", reasons)

    def test_envelope_minimisation(self) -> None:
        env = ContextEnvelope(
            initiating_employee_id="STAFF-SYN-00007",
            correlation_id="CORR-1",
            fields={"conversation_history": ["secret"]},
        )
        ok, reasons = env.validate()
        self.assertFalse(ok)
        self.assertIn("ENVELOPE_KEY_NOT_ALLOWED", reasons)


class M17ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault(
            "NOVA_A2A_DELEGATION_SIGNING_KEY",
            f"SYNTHETIC-TEST-KEY-{uuid.uuid4().hex}",
        )
        cls._pool = SpecialistServerPool()
        cls._endpoints = cls._pool.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._pool.shutdown()

    def test_agent_card_discovery(self) -> None:
        async def _run() -> dict:
            registry = GovernedAgentRegistry()
            return await registry.discover_and_validate("AGENT-SYN-ENDPOINT")

        discovery = asyncio.run(_run())
        self.assertTrue(discovery.get("ok"), discovery)
        self.assertTrue(discovery.get("protocol_executed"))

    def test_genuine_a2a_delegation(self) -> None:
        async def _run() -> dict:
            client = A2ADelegationClient()
            return await client.delegate_skill(
                from_agent_id="AGENT-SYN-OPS",
                to_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_device_assessment",
                envelope={"device_id": "DEV-SYN-00007", "correlation_id": "CORR-TEST"},
                delegation_chain=["AGENT-SYN-OPS"],
                delegation_depth=1,
                fixture_token="FIXTURE-TOKEN-A2A-OPS",
                initiating_employee_id="STAFF-SYN-00007",
                orchestration_id="ORCH-TEST",
                correlation_id="CORR-TEST",
            )

        result = asyncio.run(_run())
        self.assertTrue(result.get("a2a_protocol_executed"))
        self.assertTrue(result.get("ok"), result)

    def test_a2a_to_mcp_path(self) -> None:
        async def _run() -> dict:
            client = A2ADelegationClient()
            return await client.delegate_skill(
                from_agent_id="AGENT-SYN-OPS",
                to_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_mcp_device_compliance",
                envelope={"device_id": "DEV-SYN-00007"},
                delegation_chain=["AGENT-SYN-OPS"],
                delegation_depth=1,
                fixture_token="FIXTURE-TOKEN-A2A-OPS",
                initiating_employee_id="STAFF-SYN-00007",
                orchestration_id="ORCH-MCP",
                correlation_id="CORR-MCP",
            )

        result = asyncio.run(_run())
        self.assertTrue(result.get("ok"), result)
        payload = result.get("result") or {}
        self.assertTrue(payload.get("protocol_executed"))
        self.assertEqual(payload.get("transport"), "mcp_stdio")

    def test_unauthorized_onward_delegation(self) -> None:
        async def _run() -> dict:
            client = A2ADelegationClient()
            return await client.delegate_skill(
                from_agent_id="AGENT-SYN-SECURITY",
                to_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_device_assessment",
                envelope={"device_id": "DEV-SYN-00007"},
                delegation_chain=["AGENT-SYN-SECURITY"],
                delegation_depth=2,
                fixture_token="FIXTURE-TOKEN-A2A-OPS",
                initiating_employee_id="STAFF-SYN-00007",
                orchestration_id="ORCH-DENY",
                correlation_id="CORR-DENY",
            )

        result = asyncio.run(_run())
        self.assertFalse(result.get("ok"))
        self.assertIn("DELEGATION_NOT_PERMITTED", result.get("reason_codes", []))


class M17ScenarioTests(unittest.TestCase):
    def test_scenario_f_end_to_end(self) -> None:
        tmp = Path(tempfile.mkdtemp())
        db = tmp / "orch.db"
        try:
            scenario = ScenarioFMultiAgentOperations(orchestration_db=db).run()
            self.assertTrue(scenario.get("passed"), scenario)
            primary = scenario["primary_execution"]
            self.assertTrue(primary.get("a2a_protocol_executed"))
            agg = primary["aggregated_response"]
            self.assertTrue(agg.get("mcp_path_executed"))
            self.assertTrue(scenario["duplicate_submission"].get("duplicate_suppressed"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()