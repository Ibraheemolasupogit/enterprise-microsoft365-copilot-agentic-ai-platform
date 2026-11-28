"""M20 analytical temporal enforcement."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from extensions.fabric.analytical_engine import AllowlistedAnalyticalEngine, AnalyticalQueryResult
from extensions.fabric.data_agent import AnalyticalQuestion, GovernedFabricDataAgent
from extensions.fabric.evidence_temporal import classify_freshness
from extensions.fabric.temporal_enforcement import apply_temporal_contract
from tests.m20_test_hygiene import reset_after_m20_tests


class M20AnalyticalFreshnessTests(unittest.TestCase):
    def tearDown(self) -> None:
        reset_after_m20_tests()

    def test_fresh_evidence_accepted(self) -> None:
        engine = AllowlistedAnalyticalEngine()
        result = engine.execute("Q-SLA-AT-RISK")
        payload = getattr(result, "_temporal_payload", {})
        self.assertEqual(payload.get("temporal", {}).get("staleness_state"), "fresh")
        self.assertTrue(payload.get("presented_as_current"))

    def test_stale_evidence_not_current(self) -> None:
        stale_obs = datetime(2020, 1, 1, tzinfo=timezone.utc)
        base = AnalyticalQueryResult("Q-TEST", True, metrics=[{"metric_id": "X", "value": 1, "unit": "count"}])
        enforced = apply_temporal_contract(base, observation_time=stale_obs, freshness_seconds=60)
        self.assertEqual(enforced["temporal"]["staleness_state"], "stale")
        self.assertFalse(enforced.get("presented_as_current"))
        self.assertIn("STALE_EVIDENCE_NOT_CURRENT", enforced.get("reason_codes", []))

    def test_historical_reporting_labelled(self) -> None:
        old = datetime(2025, 6, 1, tzinfo=timezone.utc)
        base = AnalyticalQueryResult("Q-HIST", True)
        payload = apply_temporal_contract(base, observation_time=old, historical=True)
        self.assertEqual(payload["temporal"]["operational_vs_historical"], "historical")

    def test_missing_observation_timestamp(self) -> None:
        state = classify_freshness(
            evaluation_time=datetime.now(timezone.utc),
            snapshot_time=None,
            freshness_requirement_seconds=3600,
        )
        self.assertEqual(state, "missing")

    def test_null_metric_preserved(self) -> None:
        missing_db = Path(__file__).resolve().parents[1] / "agent_evaluation/runtime/_freshness_missing_dynamics.db"
        engine = AllowlistedAnalyticalEngine(dynamics_db=missing_db)
        result = engine.execute("Q-SLA-AT-RISK")
        self.assertIn("dynamics_store_not_initialised", result.missing_data)
        self.assertIsNone(result.metrics[0]["value"])
        payload = getattr(result, "_temporal_payload", {})
        self.assertIn("dynamics_store_not_initialised", payload.get("temporal", {}).get("missing_data", []))

    def test_restricted_analytical_denied(self) -> None:
        agent = GovernedFabricDataAgent()
        answer = agent.answer(
            AnalyticalQuestion(question_key="budget_commitments"),
            analytical_role_id="ROLE-EMPLOYEE",
        )
        self.assertIn("ANALYTICAL_ACCESS_DENIED", answer.reason_codes)


if __name__ == "__main__":
    unittest.main()