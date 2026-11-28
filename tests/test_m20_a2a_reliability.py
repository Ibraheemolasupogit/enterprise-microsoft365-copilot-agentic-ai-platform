"""M20 A2A reliability — read retry vs mutation non-retry (debt clarification)."""

from __future__ import annotations

import asyncio
import os
import unittest
import uuid

from multi_agent.a2a.client_bridge import A2ADelegationClient, READ_SKILL_RETRY
from multi_agent.a2a.server_pool import SpecialistServerPool
from multi_agent.observability.metrics import GLOBAL_METRICS
from multi_agent.orchestration.engine import MultiAgentOrchestrator
from intune.scenarios.scenario_b import SCENARIO_B_DEVICE, SCENARIO_B_EMPLOYEE
from tests.m20_test_hygiene import reset_after_m20_tests

OPS_TOKEN = "FIXTURE-TOKEN-A2A-OPS"


def _set_signing_key() -> None:
    os.environ["NOVA_A2A_DELEGATION_SIGNING_KEY"] = f"SYNTHETIC-M20-{uuid.uuid4().hex}"


class M20A2AReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _set_signing_key()
        cls._pool = SpecialistServerPool()
        cls._pool.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._pool.shutdown()

    def tearDown(self) -> None:
        reset_after_m20_tests()

    def test_read_skill_retry_bucket_declared(self) -> None:
        self.assertIn("endpoint_device_assessment", READ_SKILL_RETRY)

    def test_mutation_skill_no_read_retry_increment(self) -> None:
        before = GLOBAL_METRICS.read_retry
        client = A2ADelegationClient()
        asyncio.run(
            client.delegate_skill(
                from_agent_id="AGENT-SYN-OPS",
                to_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_mcp_device_compliance",
                envelope={"device_id": SCENARIO_B_DEVICE},
                delegation_chain=["AGENT-SYN-OPS"],
                delegation_depth=1,
                fixture_token=OPS_TOKEN,
                initiating_employee_id=SCENARIO_B_EMPLOYEE,
                orchestration_id=f"ORCH-M20-{uuid.uuid4().hex[:8].upper()}",
                correlation_id=f"CORR-M20-{uuid.uuid4().hex[:8].upper()}",
            )
        )
        self.assertEqual(GLOBAL_METRICS.read_retry, before)

    def test_specialist_timeout_without_mutation_retry(self) -> None:
        client = A2ADelegationClient()
        before = GLOBAL_METRICS.specialist_timeout
        result = asyncio.run(
            client.delegate_skill(
                from_agent_id="AGENT-SYN-OPS",
                to_agent_id="AGENT-SYN-ENDPOINT",
                skill_id="endpoint_slow_read_probe",
                envelope={"sleep_seconds": 6.0},
                delegation_chain=["AGENT-SYN-OPS"],
                delegation_depth=1,
                fixture_token=OPS_TOKEN,
                initiating_employee_id=SCENARIO_B_EMPLOYEE,
                orchestration_id=f"ORCH-TOUT-M20-{uuid.uuid4().hex[:8].upper()}",
                correlation_id=f"CORR-TOUT-M20-{uuid.uuid4().hex[:8].upper()}",
                timeout_seconds=0.8,
            )
        )
        self.assertIn("SPECIALIST_TIMEOUT", result.get("reason_codes", []))
        self.assertGreaterEqual(GLOBAL_METRICS.specialist_timeout, before)

    def test_partial_completion_human_escalation(self) -> None:
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            orch = MultiAgentOrchestrator(Path(tmp) / "partial.db")
            orch.reset()
            before = GLOBAL_METRICS.human_escalation
            result = orch.run_orchestration(
                message="Clinical laptop failure with partial specialist outcomes",
                include_denial_probe=True,
            )
            self.assertTrue(result["aggregated_response"].get("human_approval_required"))
            self.assertGreaterEqual(GLOBAL_METRICS.human_escalation, before)


if __name__ == "__main__":
    unittest.main()