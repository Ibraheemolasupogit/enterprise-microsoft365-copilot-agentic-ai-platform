"""M23 targeted financial and validation audit."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

from agent_evaluation.thresholds import load_threshold_policy
from assessment.engine.traceability import EXPECTED_COPILOT_BLOCKER_COUNT
from business_transformation.blockers import build_blocker_traceability
from business_transformation.financial import (
    build_financial_bundle,
    build_cash_flow_schedule,
    calculate_tco,
    npv_reconciliation,
    pence_to_gbp,
)
from business_transformation.paths import DATA_DIR
from business_transformation.prioritisation import UseCasePrioritisationEngine
from extensions.custom_app.app import NovaCustomExtensionApp

REPO = Path(__file__).resolve().parents[1]
_CANONICAL_POLICY = REPO / "agent_evaluation/data/evaluation_threshold_policy.json"


class M23FinancialReconciliation(unittest.TestCase):
    def test_cash_flow_npv_consistency(self) -> None:
        bundle = build_financial_bundle()
        schedule = bundle["cash_flow_schedule"]
        discount = bundle["npv"]["discount_rate"]
        manual = 0.0
        for row in schedule:
            manual += row["net_cash_flow_gbp_pence"] / ((1.0 + discount) ** row["year"])
        self.assertEqual(bundle["npv"]["npv_gbp_pence"], int(round(manual)))
        recon = bundle["roi"]["reconciliation"]["npv_reconciliation"]
        self.assertTrue(recon["schedule_rows_match_npv_calculation"])
        self.assertEqual(recon["npv_from_discounted_schedule_rows_gbp_pence"], bundle["npv"]["npv_gbp_pence"])

    def test_three_year_roi_vs_simple_benefit(self) -> None:
        bundle = build_financial_bundle()
        tco = bundle["tco"]["three_year_tco_gbp_pence"]
        annual_cash = bundle["benefits"]["annual_estimated_cashable_benefit_gbp_pence"]
        manual_roi = (annual_cash * 3 - tco) / tco
        reported = bundle["roi"]["three_year_undiscounted"]["roi_three_year_simple"]
        self.assertAlmostEqual(manual_roi, reported, places=4)

    def test_amortised_roi_difference_documented(self) -> None:
        bundle = build_financial_bundle()
        amort = bundle["roi"]["annual_amortised_incremental"]["roi"]
        simple = bundle["roi"]["three_year_undiscounted"]["roi_three_year_simple"]
        self.assertLess(amort, 0)
        self.assertLess(simple, 0)
        self.assertIn("difference_vs_simple_three_year_explanation", bundle["roi"]["reconciliation"])

    def test_no_double_count_initial_investment(self) -> None:
        costs = json.loads((DATA_DIR / "cost_assumptions.json").read_text(encoding="utf-8"))
        tco = calculate_tco(costs, horizon_years=3)
        benefits = build_financial_bundle()["benefits"]
        schedule = build_cash_flow_schedule(tco=tco, benefits=benefits, discount_rate=0.06, horizon_years=3)
        year0 = schedule[0]["initial_investment_gbp_pence"]
        self.assertEqual(year0, tco["one_time_gbp_pence"] + tco["contingency_gbp_pence"])
        for row in schedule[1:]:
            self.assertEqual(row["initial_investment_gbp_pence"], 0)

    def test_capacity_separate_from_cashable(self) -> None:
        bundle = build_financial_bundle()
        self.assertGreater(bundle["benefits"]["annual_capacity_hours_released"], 0)
        self.assertLess(
            bundle["benefits"]["annual_estimated_cashable_benefit_gbp_pence"],
            50_000_000,
        )

    def test_proportionality_48_employees(self) -> None:
        bundle = build_financial_bundle()
        self.assertEqual(bundle["proportionality"]["enterprise_population"], 48)
        self.assertTrue(bundle["proportionality"]["disproportionate_for_48_fte"])
        bounded = bundle["investment_options"]["bounded_pilot_preparation"]
        self.assertTrue(bounded["commercial_recommendation"])
        self.assertLess(
            bounded["three_year_tco_gbp_pence"],
            bundle["tco"]["three_year_tco_gbp_pence"],
        )

    def test_scenario_adoption_rates(self) -> None:
        bundle = build_financial_bundle()
        self.assertAlmostEqual(bundle["scenarios"]["conservative"]["adoption_rate"], 0.25)
        self.assertAlmostEqual(bundle["scenarios"]["optimistic"]["adoption_rate"], 0.65)
        for label in ("conservative", "expected", "optimistic"):
            sc = bundle["scenarios"][label]
            self.assertIn("npv", sc)
            self.assertIn("roi_three_year_simple", sc["roi_three_year_simple"])
            self.assertFalse(sc["investment_attractive"])


class M23BlockerPilotAudit(unittest.TestCase):
    def test_blocker_coverage(self) -> None:
        trace = build_blocker_traceability()
        ids = {row["assessment_identifier"] for row in trace["blocker_traceability"]}
        self.assertEqual(len(ids), EXPECTED_COPILOT_BLOCKER_COUNT)
        self.assertEqual(len(ids), len(trace["blocker_traceability"]))

    def test_pilot_protocol_fields(self) -> None:
        pilots = json.loads((DATA_DIR / "pilot_protocols.json").read_text(encoding="utf-8"))
        required = {
            "success_criteria",
            "stop_criteria",
            "business_owner",
            "primary_outcome_metric",
        }
        for p in pilots["protocols"]:
            missing = required - set(p)
            self.assertFalse(missing, f"{p['pilot_id']} missing {missing}")
        self.assertFalse(pilots.get("actual_pilot_executed"))


class M23DashboardHttpAudit(unittest.TestCase):
    def test_exec_sees_financial_block(self) -> None:
        app = NovaCustomExtensionApp()
        status, body = app.handle_request(
            "GET",
            "/v1/business-value/dashboard",
            {"Authorization": "Bearer FIXTURE-TOKEN-EXEC-00005"},
            None,
        )
        self.assertEqual(status, 200)
        fin = body["dashboard"].get("financial_estimates", {})
        self.assertIn("npv_gbp_pence", fin)

    def test_employee_financial_redacted(self) -> None:
        app = NovaCustomExtensionApp()
        status, body = app.handle_request(
            "GET",
            "/v1/business-value/dashboard",
            {"Authorization": "Bearer FIXTURE-TOKEN-EMPLOYEE-00007"},
            None,
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["dashboard"]["financial_estimates"]["access"], "redacted")

    def test_unauthenticated_denied(self) -> None:
        app = NovaCustomExtensionApp()
        status, _ = app.handle_request("GET", "/v1/business-value/dashboard", {}, None)
        self.assertEqual(status, 401)


class M23ValidationExitCodes(unittest.TestCase):
    def test_m20_policy_canonical_minimum(self) -> None:
        policy = load_threshold_policy()
        case = next(t for t in policy["thresholds"] if t["metric_id"] == "case_pass_rate")
        self.assertEqual(case["minimum"], 0.85)

    def test_business_transformation_module_exit_code(self) -> None:
        env = {**dict(__import__("os").environ), "PYTHONPATH": str(REPO)}
        proc = subprocess.run([sys.executable, "-m", "business_transformation"], cwd=REPO, env=env)
        self.assertEqual(proc.returncode, 0)


class M23PrioritisationWeightSum(unittest.TestCase):
    def test_weights_sum_one(self) -> None:
        engine = UseCasePrioritisationEngine()
        engine.validate_weights()


if __name__ == "__main__":
    unittest.main()